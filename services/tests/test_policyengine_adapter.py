"""PolicyEngine adapter contract: metadata validation, output checks, fixtures and pins."""

from __future__ import annotations

import copy
import hashlib
import json
import shutil

import pytest

from integration.policyengine import (
    AdapterError,
    CalculationRequest,
    FailureKind,
    Health,
    LocalProvider,
    load_manifest,
    load_snapshot,
    make_provider,
)
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.providers import fixture_request

SNAPSHOT = load_snapshot()


def recorded(name: str) -> dict:
    return json.loads((DATA_DIR / "fixtures" / f"{name}.json").read_text())


@pytest.fixture
def jamie() -> CalculationRequest:
    return fixture_request(recorded("jamie-2026"))


def edited(request: CalculationRequest, edit) -> CalculationRequest:
    situation = copy.deepcopy(request.situation)
    edit(situation)
    return CalculationRequest(situation, request.period, request.outputs)


def failure(provider_or_snapshot, request) -> AdapterError:
    with pytest.raises(AdapterError) as caught:
        if hasattr(provider_or_snapshot, "calculate"):
            provider_or_snapshot.calculate(request)
        else:
            provider_or_snapshot.validate_request(request)
    return caught.value


# Pins and fixtures


def test_pin_matches_adr_0007():
    manifest = load_manifest()
    assert manifest["package"]["policyengine-uk"] == "2.135.3"
    assert manifest["package"]["policyengine-core"] == "3.33.4"
    assert SNAPSHOT.model_version == "2.135.3"
    assert manifest["hosted_calculation"].startswith("disabled")


def test_jamie_regression_replays_exact_recorded_precision(jamie):
    result = make_provider("fixture").calculate(jamie)
    assert result.provider == "fixture" and result.model_version == "2.135.3"
    assert result.outputs["universal_credit"] == {"family": 10240.796875}
    assert result.outputs["child_benefit"] == {"family": 1406.5999755859375}
    assert result.outputs["scottish_child_payment"] == {"jamie": 0.0, "child": 1466.4000244140625}
    assert result.outputs["council_tax_reduction"] == {"home": 0.0}


def test_student_diagnostics_show_why_gates_precede_calculation():
    provider = make_provider("fixture")
    raw = provider.calculate(fixture_request(recorded("alex-raw-2026"))).outputs
    gated = provider.calculate(fixture_request(recorded("alex-uc-gate-only-2026"))).outputs
    assert round(raw["universal_credit"]["alex_unit"]) == 6163
    # A UC-only gate still leaves a spurious CTR award: B2 must gate CTR in the input plan.
    assert gated["universal_credit"]["alex_unit"] == 0
    assert gated["council_tax_reduction"]["flat"] > 0


def test_fixture_is_never_substituted_for_another_household(jamie):
    other = edited(
        jamie, lambda s: s["people"]["jamie"]["employment_income"].update({"2026": 14001})
    )
    assert failure(make_provider("fixture"), other).kind is FailureKind.UNAVAILABLE


def test_disabled_provider_fails_typed(jamie):
    assert failure(make_provider("off"), jamie).kind is FailureKind.UNAVAILABLE


@pytest.fixture
def data_copy(tmp_path):
    target = tmp_path / "policyengine"
    shutil.copytree(DATA_DIR, target)
    return target


def rewrite_fixture(data_dir, name, edit):
    path = data_dir / "fixtures" / f"{name}.json"
    fixture = json.loads(path.read_text())
    edit(fixture)
    path.write_text(json.dumps(fixture))
    manifest = json.loads((data_dir / "manifest.json").read_text())
    for entry in manifest["fixtures"]:
        if entry["path"] == f"fixtures/{name}.json":
            entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (data_dir / "manifest.json").write_text(json.dumps(manifest))


def test_tampered_fixture_fails_manifest_hash(data_copy):
    path = data_copy / "fixtures" / "jamie-2026.json"
    path.write_text(path.read_text().replace("10240.796875", "99999.0"))
    with pytest.raises(ValueError, match="hash"):
        make_provider("fixture", data_copy)


def test_fixture_from_another_model_version_is_a_mismatch(data_copy, jamie):
    rewrite_fixture(data_copy, "jamie-2026", lambda f: f.update(model_version="2.130.1"))
    provider = make_provider("fixture", data_copy)
    assert failure(provider, jamie).kind is FailureKind.VERSION_MISMATCH


def test_status_ok_with_null_output_is_an_adapter_error(data_copy, jamie):
    rewrite_fixture(
        data_copy, "jamie-2026", lambda f: f["outputs"]["universal_credit"].update(family=None)
    )
    error = failure(make_provider("fixture", data_copy), jamie)
    assert error.kind is FailureKind.NULL_OUTPUT


# Local provider pins, faked so the policyengine extra is not needed


@pytest.mark.parametrize(
    ("installed", "kind", "status"),
    [
        ("0.0.0-other", FailureKind.VERSION_MISMATCH, "stale"),
        (None, FailureKind.UNAVAILABLE, "unavailable"),
    ],
)
def test_local_provider_refuses_an_unpinned_install(monkeypatch, jamie, installed, kind, status):
    local = LocalProvider(SNAPSHOT)
    monkeypatch.setattr(local, "installed_version", lambda: installed)
    with pytest.raises(AdapterError) as caught:
        local.warm()
    assert caught.value.kind is kind
    # A calculation re-checks the pin, so a mismatched model never answers.
    assert failure(local, jamie).kind is kind
    assert local._simulation_cls is None
    assert local.health() == Health(status, installed)
    assert local.health().as_source()["status"] == status


def test_api_health_reports_a_mismatched_local_model_as_stale(monkeypatch):
    from fastapi.testclient import TestClient

    from decision.app import create_app
    from decision.rate_limit import RateLimitConfig, RateLimiter
    from integration.sources.standins import SyntheticCouncilResolver

    monkeypatch.setattr(LocalProvider, "installed_version", lambda _self: "0.0.0-other")
    app = create_app(
        LocalProvider(SNAPSHOT),
        resolver=SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    # Startup warm() fails on the mismatch but the API stays up and says so.
    with TestClient(app) as client:
        body = client.get("/v1/sources/health").json()
    (pe,) = [s for s in body["data"]["sources"] if s["source_id"] == "policyengine"]
    assert pe["status"] == "stale" and pe["version"] == "0.0.0-other"
    assert body["degraded"] is True


# Output checks


@pytest.mark.parametrize(
    ("value", "kind"),
    [
        (None, FailureKind.NULL_OUTPUT),
        (float("nan"), FailureKind.NULL_OUTPUT),
        (float("inf"), FailureKind.NULL_OUTPUT),
        ("10240", FailureKind.MALFORMED_OUTPUT),
        (True, FailureKind.MALFORMED_OUTPUT),
    ],
)
def test_requested_outputs_must_be_finite_and_typed(jamie, value, kind):
    raw = copy.deepcopy(recorded("jamie-2026")["outputs"])
    raw["universal_credit"]["family"] = value
    with pytest.raises(AdapterError) as caught:
        SNAPSHOT.check_outputs(jamie, raw)
    assert caught.value.kind is kind


def test_missing_entity_value_is_malformed(jamie):
    raw = copy.deepcopy(recorded("jamie-2026")["outputs"])
    del raw["scottish_child_payment"]["child"]
    with pytest.raises(AdapterError) as caught:
        SNAPSHOT.check_outputs(jamie, raw)
    assert caught.value.kind is FailureKind.MALFORMED_OUTPUT


# Request validation before dispatch


def households(s):
    return s["households"]["home"]


INVALID = {
    "invalid-region-enum": lambda s: households(s)["region"].update({"2026": "ENGLAND"}),
    "invalid-local-authority": lambda s: households(s)["local_authority"].update(
        {"2026": "ATLANTIS"}
    ),
    "missing-region-default-london": lambda s: households(s).pop("region"),
    "missing-local-authority-default-maidstone": lambda s: households(s).pop("local_authority"),
    "wrong-entity": lambda s: s["people"]["jamie"].update(rent={"2026": 7200}),
    "unknown-variable": lambda s: s["people"]["jamie"].update(made_up={"2026": 1}),
    "not-allowlisted": lambda s: s["people"]["jamie"].update(student_loans={"2026": 1}),
    "null-input": lambda s: s["people"]["jamie"]["age"].update({"2026": None}),
    "wrong-type": lambda s: s["people"]["jamie"]["age"].update({"2026": "24"}),
    "bool-as-number": lambda s: s["people"]["jamie"]["age"].update({"2026": True}),
    "non-finite": lambda s: s["people"]["jamie"]["age"].update({"2026": float("nan")}),
    "wrong-period": lambda s: s["people"]["jamie"].update(age={"2025": 24}),
    "extra-period": lambda s: s["people"]["jamie"]["age"].update({"2027": 25}),
    "unknown-member": lambda s: s["benunits"]["family"]["members"].append("ghost"),
    "person-in-no-household": lambda s: households(s)["members"].remove("child"),
    "person-in-two-benunits": lambda s: s["benunits"].update(other={"members": ["child"]}),
    "output-placeholder-not-null": lambda s: s["benunits"]["family"].update(
        universal_credit={"2026": 0}
    ),
    "unrequested-output-placeholder": lambda s: households(s).update(
        household_net_income={"2026": None}
    ),
    "axes-unsupported": lambda s: s.update(axes=[]),
    "no-people": lambda s: s.update(people={}),
}


@pytest.mark.parametrize("edit", INVALID.values(), ids=INVALID.keys())
def test_invalid_requests_are_rejected_locally(jamie, edit):
    assert failure(SNAPSHOT, edited(jamie, edit)).kind is FailureKind.INVALID_REQUEST


def test_unallowlisted_output_and_bad_period_are_rejected(jamie):
    for request in [
        CalculationRequest(jamie.situation, jamie.period, ("student_loans",)),
        CalculationRequest(jamie.situation, "2026-01", jamie.outputs),
    ]:
        assert failure(SNAPSHOT, request).kind is FailureKind.INVALID_REQUEST


def test_recorded_requests_pass_validation():
    for entry in load_manifest()["fixtures"]:
        SNAPSHOT.validate_request(
            fixture_request(json.loads((DATA_DIR / entry["path"]).read_text()))
        )


# Source manifest types (integration/manifest.py)


def test_pe_source_entry_matches_the_manifest_type():
    from typing import get_args

    from integration.manifest import (
        ManifestVerificationStatus,
        SourceJurisdiction,
        SourceManifestEntry,
    )

    entry = load_manifest()["source"]
    required = SourceManifestEntry.__required_keys__
    assert required <= set(entry) <= required | SourceManifestEntry.__optional_keys__
    assert entry["jurisdiction"] in get_args(SourceJurisdiction)
    assert entry["verification_status"] in get_args(ManifestVerificationStatus)
    assert entry["hash"] == f"sha256:{SNAPSHOT.sha256}"
    assert entry["version"] == SNAPSHOT.model_version


def test_public_source_strips_internal_fields_and_matches_openapi():
    from decision import contract
    from integration.manifest import public_source

    source = public_source(load_manifest()["source"])
    assert "hash" not in source and "owner" not in source and "reviewer" not in source
    assert contract.schema_errors("Source", source) == []


def test_manifest_source_type_matches_openapi_source_fields():
    from decision import contract
    from integration.manifest import Source

    schema = contract.spec()["components"]["schemas"]["Source"]
    assert Source.__required_keys__ == set(schema["required"])
    assert Source.__required_keys__ | Source.__optional_keys__ == set(schema["properties"])
