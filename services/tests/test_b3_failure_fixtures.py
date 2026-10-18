"""B3 evidence for the decision-data rows: source failures, bad snapshots, source-disable
demo path and GOV.UK freshness on/off parity (issue #13).

Offline only: snapshots are copied to tmp_path and re-hashed, providers are recorded
fixtures and freshness runs over httpx.MockTransport. Rule boundaries, expiry and
reference/cycle refusals already have homes in test_rule_loader.py and test_six_groups.py.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import shutil
import subprocess
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import httpx
import pytest

from decision import profiles
from decision.assessment import Dependencies, assess
from decision.household import Household
from decision.invariants import assessment_errors
from decision.rules import glasgow
from integration.adapters.gov_uk_freshness import (
    fetch_all_gov_uk_freshness,
    freshness_result_to_source,
)
from integration.health import aggregate
from integration.policyengine import make_provider
from integration.sources.snapshots import (
    BAND_BILLS,
    OFFER_CHECKS,
    OFFERS,
    SOURCES_DIR,
    SnapshotBandBills,
    SnapshotOffers,
)
from integration.sources.types import SourceError, SourceFailure

DAY = date(2026, 10, 17)
BAND_B = "jamie-band-b-2026-27"
BROADBAND = "synthetic-broadband-offer"
BAND_SOURCE = "gov-scot-council-tax-by-band-2026-27"
HOUSEHOLD_BILL = 120_000  # the household's own figure, distinct from the band B charge
UC_PAGE = "https://www.gov.uk/universal-credit/eligibility"


# Fixtures


def edited_snapshot(tmp_path: Path, relative: str, edit) -> Path:
    """A copy of the snapshots with `relative` edited and its manifest hash refreshed."""
    document = json.loads((SOURCES_DIR / relative).read_text())
    edit(document)
    return rewritten_snapshot(tmp_path, relative, (json.dumps(document, indent=2) + "\n").encode())


def rewritten_snapshot(tmp_path: Path, relative: str, raw: bytes) -> Path:
    """A copy of the snapshots with `relative` replaced by `raw` and its hash refreshed."""
    data_dir = tmp_path / "sources"
    shutil.copytree(SOURCES_DIR, data_dir)
    (data_dir / relative).write_bytes(raw)
    manifest = json.loads((data_dir / "manifest.json").read_text())
    manifest["files"][relative] = hashlib.sha256(raw).hexdigest()
    (data_dir / "manifest.json").write_text(json.dumps(manifest))
    return data_dir


class DownBandBills:
    def lookup(self, council, band, on):
        raise SourceError(SourceFailure.UNAVAILABLE, ["band bills unreachable"])

    def health(self):
        return {"source_id": "down", "status": "unavailable", "checked_at": None, "version": None}


class DownOffers:
    def offers(self, on):
        raise SourceError(SourceFailure.UNAVAILABLE, ["offers unreachable"])

    def health(self):
        return {"source_id": "down", "status": "unavailable", "checked_at": None, "version": None}


class EmptyOffers(DownOffers):
    def offers(self, on):
        return ()


def run(
    band_bills=None, offers=None, name=BAND_B, day="2026-10-17", provider="fixture", facts=None
):
    request = profiles.request(name, mode="live")
    request["assessment_date"] = day
    request["facts"].update(facts or {})
    deps = Dependencies(
        make_provider(provider),
        glasgow.load(),
        band_bills or SnapshotBandBills(),
        offers or SnapshotOffers(),
    )
    body = assess(request, deps)
    assert assessment_errors(body) == []
    return body


def plan(body):
    return [a["entitlement_id"] for a in body["data"]["actions"]]


def error_codes(body):
    return [e["code"] for e in body["errors"]]


def cited(body):
    return {s["id"] for s in body["data"]["sources"]}


def broadband(facts: dict, offers=None):
    pack = glasgow.load().on(DAY)
    household = Household({**profiles.PROFILES[BAND_B], "broadband": facts})
    return pack.broadband(household, offers if offers is not None else SnapshotOffers().offers(DAY))


# Bad snapshots are refused with a typed failure, never a raw KeyError


@pytest.mark.parametrize(
    ("cls", "relative", "edit"),
    [
        (SnapshotBandBills, BAND_BILLS, lambda d: d.update(schema="unclaimed.band-bills/2")),
        (SnapshotOffers, OFFERS, lambda d: d.update(schema="unclaimed.broadband-offers/2")),
        (SnapshotBandBills, BAND_BILLS, lambda d: d.pop("council_tax_pence")),
        (SnapshotBandBills, BAND_BILLS, lambda d: d.pop("period")),
        (SnapshotBandBills, BAND_BILLS, lambda d: d["period"].update(effective_from="soon")),
        (SnapshotBandBills, BAND_BILLS, lambda d: d["council_tax_pence"].update(B="1326.89")),
        (SnapshotOffers, OFFERS, lambda d: d["offers"][0].pop("monthly_pence")),
        (SnapshotOffers, OFFERS, lambda d: d.pop("offers")),
        (SnapshotOffers, OFFER_CHECKS, lambda d: d.update(schema="unclaimed.offer-checks/2")),
        (SnapshotOffers, OFFER_CHECKS, lambda d: d.update(valid_until="soon")),
        (SnapshotOffers, OFFER_CHECKS, lambda d: d.update(offers=[])),
    ],
    ids=[
        "bands-new-schema",
        "offers-new-schema",
        "bands-no-charges",
        "bands-no-period",
        "bands-bad-date",
        "bands-text-charge",
        "offers-no-price-key",
        "offers-no-offers",
        "checks-new-schema",
        "checks-bad-date",
        "checks-not-a-map",
    ],
)
def test_a_snapshot_the_adapter_cannot_read_is_a_typed_malformed_failure(
    tmp_path, cls, relative, edit
):
    with pytest.raises(SourceError) as caught:
        cls(edited_snapshot(tmp_path, relative, edit))
    assert caught.value.kind is SourceFailure.MALFORMED


@pytest.mark.parametrize("raw", [b"not json", b"[]"], ids=["not-json", "not-an-object"])
def test_a_hash_valid_snapshot_that_is_not_a_json_object_is_malformed(tmp_path, raw):
    with pytest.raises(SourceError) as caught:
        SnapshotBandBills(rewritten_snapshot(tmp_path, BAND_BILLS, raw))
    assert caught.value.kind is SourceFailure.MALFORMED


def test_a_snapshot_missing_from_the_manifest_is_refused(tmp_path):
    data_dir = edited_snapshot(tmp_path, BAND_BILLS, lambda d: None)
    manifest = json.loads((data_dir / "manifest.json").read_text())
    del manifest["files"][BAND_BILLS]
    (data_dir / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(SourceError) as caught:
        SnapshotBandBills(data_dir)
    assert caught.value.kind is SourceFailure.MALFORMED


# Band bills: missing band, expired period


def test_a_band_missing_from_the_snapshot_has_no_bill_and_falls_back_to_the_household_figure(
    tmp_path,
):
    data_dir = edited_snapshot(tmp_path, BAND_BILLS, lambda d: d["council_tax_pence"].pop("B"))
    bills = SnapshotBandBills(data_dir)
    assert bills.lookup("GLASGOW_CITY", "B", DAY) is None
    body = run(band_bills=bills, facts={"council_tax_annual_pence": HOUSEHOLD_BILL})
    assert "SOURCE_UNAVAILABLE" not in error_codes(body)  # absent data, not an outage
    assert body["data"]["council_tax_liability"]["baseline_annual_pence"] == HOUSEHOLD_BILL
    assert BAND_SOURCE not in cited(body)
    assert body["degraded"] is True


@pytest.mark.parametrize(
    ("on", "has_bill"),
    [
        (date(2026, 3, 31), False),
        (date(2026, 4, 1), True),
        (date(2027, 3, 31), True),
        (date(2027, 4, 1), False),
    ],
)
def test_a_bill_exists_only_inside_its_effective_period(on, has_bill):
    bill = SnapshotBandBills().lookup("GLASGOW_CITY", "B", on)
    assert (bill is not None) is has_bill


def test_an_assessment_after_the_period_never_uses_a_stale_band_charge(tmp_path):
    # The snapshot ends the day before; the rule pack is still in effect, so only the band
    # period can keep the charge out.
    data_dir = edited_snapshot(
        tmp_path, BAND_BILLS, lambda d: d["period"].update(effective_to="2026-10-16")
    )
    facts = {"council_tax_annual_pence": HOUSEHOLD_BILL}
    current, stale = run(facts=facts), run(band_bills=SnapshotBandBills(data_dir), facts=facts)
    assert current["data"]["council_tax_liability"]["baseline_annual_pence"] == 132_689
    assert BAND_SOURCE in cited(current)
    assert stale["data"]["council_tax_liability"]["baseline_annual_pence"] == HOUSEHOLD_BILL
    assert BAND_SOURCE not in cited(stale)


# Offers: expired or absent catalogue, missing price, exit fee


def test_no_current_offer_is_unknown_and_never_a_saving():
    value = broadband({"current_monthly_pence": 3_000, "exit_cost_pence": 0}, offers=())
    assert value.evaluation.status == "unknown"
    assert value.annual_value_pence is None


def test_an_offer_with_no_verified_price_states_no_saving():
    offers = tuple(replace(o, monthly_pence=None) for o in SnapshotOffers().offers(DAY))
    value = broadband({"current_monthly_pence": 3_000, "exit_cost_pence": 0}, offers)
    assert value.evaluation.status == "pass"
    assert value.annual_value_pence is None  # unknown, never zero


def test_an_unknown_current_bill_or_exit_fee_is_asked_not_assumed():
    value = broadband({})
    assert value.annual_value_pence is None
    assert set(value.evaluation.missing) == {
        "broadband-current-monthly-pence",
        "broadband-exit-cost-pence",
    }


def test_the_exit_fee_is_carried_as_a_one_off_cost_not_taken_from_the_monthly_saving():
    free = broadband({"current_monthly_pence": 3_000, "exit_cost_pence": 0})
    fee = broadband({"current_monthly_pence": 3_000, "exit_cost_pence": 15_000})
    assert free.annual_value_pence == fee.annual_value_pence == (3_000 - 1_200) * 12
    assert (free.one_off_cost_pence, fee.one_off_cost_pence) == (0, 15_000)


def test_a_current_deal_cheaper_than_the_offer_saves_nothing_rather_than_going_negative():
    value = broadband({"current_monthly_pence": 800, "exit_cost_pence": 0})
    assert value.annual_value_pence == 0


def test_an_unavailable_service_is_a_fail_not_unknown():
    assert broadband({"service_available": False}).evaluation.status == "fail"


# Disable-a-source demo path: independent results survive with degraded=true


def test_baseline_with_every_source_up():
    body = run()
    assert plan(body) == ["universal-credit", "scottish-child-payment", "council-tax-relief"]
    assert error_codes(body) == []


def test_offers_down_reports_the_outage_and_keeps_every_other_result():
    baseline, body = run(), run(offers=DownOffers())
    assert error_codes(body) == ["SOURCE_UNAVAILABLE"]
    assert body["degraded"] is True
    assert plan(body) == plan(baseline)
    assert body["data"]["headline"] == baseline["data"]["headline"]


def test_bands_down_reports_the_outage_and_keeps_the_independent_results():
    # Without the band charge the recorded model run no longer matches, so the model groups
    # are withheld; relief, which needs no model, survives.
    body = run(band_bills=DownBandBills())
    assert "SOURCE_UNAVAILABLE" in error_codes(body)
    assert body["degraded"] is True
    assert "council-tax-relief" in plan(body)
    assert set(body["data"]["omitted_entitlement_ids"]) == {
        "council-tax-reduction",
        "scottish-child-payment",
        "universal-credit",
    }


def test_every_source_down_still_answers_with_what_needs_none():
    body = run(band_bills=DownBandBills(), offers=DownOffers(), provider="off")
    assert {"SOURCE_UNAVAILABLE", "ADAPTER_ERROR"} <= set(error_codes(body))
    assert body["degraded"] is True
    assert plan(body)  # rules that need no source still produce a plan


def test_an_empty_offer_catalogue_is_not_an_outage():
    body = run(offers=EmptyOffers())
    assert "SOURCE_UNAVAILABLE" not in error_codes(body)
    assert body["degraded"] is True


def test_source_failure_text_never_reaches_the_response():
    body = run(band_bills=DownBandBills(), offers=DownOffers())
    text = json.dumps(body)
    assert "unreachable" not in text


# GOV.UK freshness on/off: an assessment is identical whatever freshness says


def freshness_sources(handler):
    async def fetch():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await fetch_all_gov_uk_freshness([UC_PAGE], client)

    return [freshness_result_to_source(r) for r in asyncio.run(fetch())]


FRESH = lambda _r: httpx.Response(200, json={"public_updated_at": "2026-09-01T10:00:00Z"})  # noqa: E731
OUTAGE = lambda _r: httpx.Response(503)  # noqa: E731


def raise_network(request):
    raise httpx.ConnectError("no route", request=request)


@pytest.mark.parametrize("handler", [FRESH, OUTAGE, raise_network], ids=["fresh", "503", "network"])
def test_the_assessment_is_identical_with_freshness_on_off_or_failing(handler):
    off = run()
    sources = freshness_sources(handler)
    assert sources[0]["role"] == "freshness_only"
    on = run()  # freshness never enters the decision path
    assert on == off


@pytest.mark.parametrize("handler", [FRESH, OUTAGE, raise_network], ids=["fresh", "503", "network"])
def test_freshness_never_changes_source_health_degradation(handler):
    decision_health = [
        (
            {"source_id": "pe", "status": "available", "checked_at": None, "version": "1"},
            "calculation_provider",
        ),
        (
            {"source_id": "bands", "status": "available", "checked_at": None, "version": "1"},
            "decision_data",
        ),
    ]
    freshness = [
        (
            {
                "source_id": s["id"],
                "status": "available" if s["badge"] != "stale" else "stale",
                "checked_at": s["last_checked_at"],
                "version": None,
            },
            s["role"],
        )
        for s in freshness_sources(handler)
    ]
    off_sources, off_degraded = aggregate(decision_health)
    on_sources, on_degraded = aggregate([*decision_health, *freshness])
    assert on_degraded is off_degraded is False
    assert on_sources[: len(off_sources)] == off_sources


def test_a_failed_freshness_check_is_marked_stale_but_never_a_decision_source():
    (source,) = freshness_sources(OUTAGE)
    assert source["badge"] == "stale"
    assert source["role"] == "freshness_only"


def test_the_decision_layer_does_not_import_freshness():
    # Freshness is not wired into the API (ADR 0007 Q2), so the on/off parity above holds only
    # while no decision module loads it, directly or through an integration module.
    check = (
        "import sys, decision.app, decision.wiring; "
        "print([m for m in sys.modules if m.endswith('gov_uk_freshness')])"
    )
    root = Path(__file__).resolve().parents[1]
    loaded = subprocess.run(
        [sys.executable, "-c", check], cwd=root, capture_output=True, text=True, check=True
    )
    assert loaded.stdout.strip() == "[]"
