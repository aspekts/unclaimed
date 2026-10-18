"""Shared frontend fixtures in data/fixtures must match the contract and its invariants."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from decision import contract, profiles
from decision.invariants import action_graph_ids, assessment_errors
from decision.rules import glasgow, standin
from decision.rules.loader import RULES_DIR
from scripts.build_consumer_fixtures import GENERATED, build, render

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"
SCHEMAS = {
    **{name: "NextQuestionEnvelope" for name in build() if name.startswith("questions-")},
    "jamie-request.json": "AssessmentRequest",
    "jamie-response-full.json": "AssessmentEnvelope",
    "jamie-response-degraded.json": "AssessmentEnvelope",
    "jamie-response-empty.json": "ErrorEnvelope",
    "jamie-response-pe-off.json": "AssessmentEnvelope",
    "alex-response.json": "AssessmentEnvelope",
    "jamie-band-b-response.json": "AssessmentEnvelope",
}


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_every_fixture_has_a_declared_schema():
    assert sorted(p.name for p in FIXTURES.glob("*.json")) == sorted(SCHEMAS)


@pytest.mark.parametrize(("name", "schema"), SCHEMAS.items())
def test_fixture_matches_contract(name, schema):
    body = load(name)
    assert contract.schema_errors(schema, body) == []
    if schema == "AssessmentEnvelope":
        assert assessment_errors(body) == []


def test_request_fixture_is_the_bundled_offline_profile():
    assert load("jamie-request.json") == contract.request_example("/v1/assessments", "post")
    assert load("jamie-request.json")["facts"] in profiles.bundled_facts()


def test_failure_fixtures_are_the_contract_examples():
    assessments = ("/v1/assessments", "post")
    assert load("jamie-response-degraded.json") == contract.response_example(
        *assessments, 200, "null_provider_output"
    )
    assert load("jamie-response-empty.json") == contract.response_example(*assessments, 503)


def test_generated_fixtures_match_the_pipeline():
    # Regenerate with: uv run python scripts/build_consumer_fixtures.py
    for name, body in build().items():
        assert (FIXTURES / name).read_text(encoding="utf-8") == render(body), name


def test_full_fixture_is_degraded_only_by_the_open_sign_off_items():
    # Official sources signed off by two reviewers (ADR 0010). The ones behind the items
    # left open at sign-off (#34-#36) stay unverified, so the response is degraded; the
    # model estimate is disclosed by its badge and does not degrade on its own.
    body = load("jamie-response-full.json")
    assert body["degraded"] is True
    assert {s["badge"] for s in body["data"]["sources"]} == {
        "curated_official_rule",
        "model_estimate",
    }
    decision_data = [s for s in body["data"]["sources"] if s["role"] == "decision_data"]
    unverified = {s["id"] for s in decision_data if s["verification"] != "verified"}
    assert unverified == {
        "council-tax-discounts-order-2003",
        "lgfa-1992-section-79",
        "mygov-council-tax-discounts",
        "mygov-scottish-child-payment",
        "transport-scotland-ypfbt",
    }
    assert any(s["verification"] == "verified" for s in decision_data)
    assert body["data"]["ranking"]["calibrated"] is False
    assert len(body["data"]["actions"]) == 3


def test_pe_off_fixture_keeps_independent_results():
    body = load("jamie-response-pe-off.json")
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]
    assert body["data"]["actions"] and body["data"]["omitted_entitlement_ids"]
    assert set(GENERATED) <= set(SCHEMAS)


@pytest.mark.parametrize(
    ("edit", "path"),
    [
        # Degraded only by its unverified decision sources, so clearing the flag is caught.
        (lambda b: b.update(degraded=False), "/degraded"),
        (
            lambda b: b["data"]["actions"][0]["source_ids"].append("ghost"),
            "/data/actions/0/source_ids/3",
        ),
        (
            lambda b: b["data"]["actions"][0].update(expected_first_year_value_pence=1),
            "/data/actions/0/expected_first_year_value_pence",
        ),
        (lambda b: b["data"]["actions"][1].update(rank=1), "/data/actions"),
        (lambda b: b["data"]["headline"].update(lower_pence=10**8), "/data/headline"),
        (
            lambda b: b["data"]["council_tax_liability"].update(ctr_annual_pence=10**8),
            "/data/council_tax_liability",
        ),
    ],
)
def test_invariant_violations_are_detected(edit, path):
    body = load("jamie-response-full.json")
    edit(body)
    assert path in {d.path for d in assessment_errors(body)}


def test_served_estimate_notice_keeps_its_em_dash():
    # The contract is UTF-8; reading it with the platform default mangled this on Windows.
    notice = build()["alex-response.json"]["data"]["estimate_notice"]
    assert "\u2014" in notice


@pytest.mark.parametrize(
    ("field", "value", "suffix"),
    [
        ("entitlement_id", "lifetime-isa", "entitlement_id"),
        ("entitlement_id", "outside-the-graph", "entitlement_id"),
        ("versus_entitlement_ids", ["not-selected"], "versus_entitlement_ids"),
        ("base_difference_first_year_pence", -1, "base_difference_first_year_pence"),
    ],
)
def test_trade_off_invariant_violations_are_detected(field, value, suffix):
    body = load("jamie-response-full.json")
    body["data"]["trade_offs"][0][field] = value
    assert f"/data/trade_offs/0/{suffix}" in {d.path for d in assessment_errors(body)}


@pytest.mark.parametrize("pack", [standin.load, glasgow.load])
def test_action_graph_is_the_rule_pack_entitlements(pack):
    loaded = pack()
    assert action_graph_ids(loaded.version) == set(loaded.entitlements())


def test_an_entitlement_added_to_a_pack_joins_the_action_graph(tmp_path):
    pack = json.loads((RULES_DIR / "glasgow-2026-27" / "pack.json").read_text())
    pack["entitlements"].append({**pack["entitlements"][-1], "id": "new-entitlement"})
    (tmp_path / "pack.json").write_text(json.dumps(pack))
    manifest = {"packs": [{"version": "extended", "path": "pack.json"}]}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert "new-entitlement" in action_graph_ids("extended", tmp_path)


def test_trade_offs_from_an_unlisted_rule_pack_are_detected():
    body = load("jamie-response-full.json")
    body["data"]["rule_pack_version"] = "not-a-pack"
    assert "/data/trade_offs/0/entitlement_id" in {d.path for d in assessment_errors(body)}


def test_partition_invariant_detects_missing_and_duplicate_disclosures():
    body = load("jamie-response-full.json")
    candidate_ids = {a["entitlement_id"] for a in body["data"]["actions"]} | {
        t["entitlement_id"] for t in body["data"]["trade_offs"]
    }
    assert assessment_errors(body, candidate_ids) == []
    row = body["data"]["trade_offs"].pop()
    assert "/data/trade_offs" in {d.path for d in assessment_errors(body, candidate_ids)}
    body["data"]["trade_offs"].append(row)
    body["data"]["omitted_entitlement_ids"].append(row["entitlement_id"])
    assert "/data/trade_offs" in {d.path for d in assessment_errors(body, candidate_ids)}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("versus_entitlement_ids", ["council-tax-relief", "council-tax-relief"]),
        ("best_plan_with_it", ["universal-credit", "universal-credit"]),
        (
            "best_plan_with_it",
            [
                "universal-credit",
                "scottish-child-payment",
                "council-tax-relief",
                "broadband-social-tariff",
            ],
        ),
    ],
)
def test_trade_off_schema_rejects_repeats_and_oversized_plans(field, value):
    body = load("jamie-response-full.json")
    body["data"]["trade_offs"][0][field] = value
    assert contract.schema_errors("AssessmentEnvelope", body)
