"""Real decision-data adapters: committed official snapshots and the postcodes.io resolver."""

from __future__ import annotations

import json
import shutil
from datetime import date

import httpx
import pytest

from decision.household import Household
from decision.rules import glasgow
from integration.sources.postcodes_io import GLASGOW_CITY_GSS, PostcodesIoResolver
from integration.sources.snapshots import SOURCES_DIR, SnapshotBandBills, SnapshotOffers
from integration.sources.types import SourceError

DAY = date(2026, 10, 17)


# Band bills (Scottish Government, Council Tax by band 2026-27)


def test_glasgow_band_charges_match_the_official_workbook():
    bills = SnapshotBandBills()
    assert bills.lookup("GLASGOW_CITY", "D", DAY).council_tax_pence == 170_600  # £1,706.00
    band_b = bills.lookup("GLASGOW_CITY", "B", DAY)
    assert band_b.council_tax_pence == 132_689  # 280/360 of Band D, council tax only
    assert band_b.water_pence is None and band_b.sewerage_pence is None
    assert band_b.source["licence"] == "OGL-UK-3.0"


def test_no_guessed_bill_outside_the_period_or_council():
    bills = SnapshotBandBills()
    assert bills.lookup("GLASGOW_CITY", "B", date(2027, 4, 1)) is None
    assert bills.lookup("OTHER", "B", DAY) is None
    assert bills.lookup("GLASGOW_CITY", "Z", DAY) is None


def test_tampered_snapshot_is_refused(tmp_path):
    shutil.copytree(SOURCES_DIR, tmp_path / "sources")
    path = tmp_path / "sources" / "band-bills" / "glasgow-2026-27.json"
    document = json.loads(path.read_text())
    document["council_tax_pence"]["B"] = 1
    path.write_text(json.dumps(document))
    with pytest.raises(SourceError):
        SnapshotBandBills(tmp_path / "sources")


# Ofcom social tariffs


def test_ofcom_snapshot_holds_scottish_home_broadband_only():
    offers = SnapshotOffers().offers(DAY)
    assert len(offers) == 17
    assert all(o.qualifying_entitlement_ids == ("universal-credit",) for o in offers)
    assert not any("5G" in o.id for o in offers)
    by_id = {o.id: o for o in offers}
    assert by_id["ofcom-ee-basics"].monthly_pence == 1_200
    assert by_id["ofcom-bt-home-essentials-no-income"].restricted is True


def test_default_offer_is_cheapest_widely_available_and_unrestricted():
    pack = glasgow.load().on(DAY)
    facts = {
        "council": "GLASGOW_CITY",
        "people": [{"id": "jamie", "age": 24, "relationship_to_applicant": "self"}],
        "broadband": {"current_monthly_pence": 3_000, "exit_cost_pence": 0},
    }
    value = pack.broadband(Household(facts), SnapshotOffers().offers(DAY))
    assert value.annual_value_pence == (3_000 - 1_200) * 12  # EE Basics, £12 a month
    assert value.source_ids == ("ofcom-social-tariffs",)


# postcodes.io


def resolver(*responses):
    calls = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        status, body = calls.pop(0)
        return httpx.Response(status, json=body)

    return PostcodesIoResolver(
        httpx.Client(transport=httpx.MockTransport(handler), base_url="https://x")
    )


def found(code, country="Scotland"):
    return 200, {"status": 200, "result": {"country": country, "codes": {"admin_district": code}}}


def test_glasgow_is_identified_by_gss_code():
    assert resolver(found(GLASGOW_CITY_GSS)).resolve("G12 8QQ").council == "GLASGOW_CITY"
    assert resolver(found("S12000036")).resolve("EH1 1YZ").council == "OTHER"
    assert resolver((404, {"status": 404})).resolve("ZZ1 1ZZ").council == "UNKNOWN"


def test_one_transient_retry_then_failure():
    assert resolver((503, {}), found(GLASGOW_CITY_GSS)).resolve("G12 8QQ").council == "GLASGOW_CITY"
    with pytest.raises(SourceError):
        resolver((503, {}), (503, {})).resolve("G12 8QQ")
    with pytest.raises(SourceError):
        resolver((200, {"unexpected": True})).resolve("G12 8QQ")


def test_health_never_retains_the_postcode():
    lookup = resolver(found(GLASGOW_CITY_GSS))
    lookup.resolve("G12 8QQ")
    health = lookup.health()
    assert health["status"] == "available"
    assert "G12" not in json.dumps(health) and "G12" not in json.dumps(vars(lookup), default=str)


# Source verification (issue #12)


def test_stale_offers_have_no_price_so_no_saving():
    offers = SnapshotOffers().offers(date(2027, 1, 1))  # past provider-checks valid_until
    assert len(offers) == 17
    assert all(o.monthly_pence is None for o in offers)
    pack = glasgow.load().on(date(2027, 1, 1))
    facts = {
        "council": "GLASGOW_CITY",
        "people": [{"id": "jamie", "age": 24, "relationship_to_applicant": "self"}],
        "broadband": {"current_monthly_pence": 3_000, "exit_cost_pence": 0},
    }
    value = pack.broadband(Household(facts), offers)
    assert value.annual_value_pence is None


def test_offer_contradicted_by_its_provider_page_is_unpriced():
    by_id = {o.id: o for o in SnapshotOffers().offers(DAY)}
    assert by_id["ofcom-hyperoptic-fair-fibre-fast"].monthly_pence is None
    assert by_id["ofcom-hyperoptic-fair-fibre-superfast"].monthly_pence == 1_300


def test_every_offer_has_a_provider_check():
    checks = json.loads((SOURCES_DIR / "offers" / "provider-checks.json").read_text())
    offers = json.loads((SOURCES_DIR / "offers" / "ofcom-social-tariffs.json").read_text())
    assert set(checks["offers"]) == {o["id"] for o in offers["offers"]}
    # Only "discrepancy" unprices an offer, so a mistyped status would silently keep a price.
    statuses = {"confirmed", "not_confirmed", "not_machine_checkable", "discrepancy"}
    assert {c["status"] for c in checks["offers"].values()} <= statuses


def test_ofcom_licence_is_not_claimed_as_ogl():
    source = SnapshotOffers().source
    assert "OGL" not in source["licence"].replace("not OGL", "")


def test_provenance_record_covers_each_source_and_matches_the_manifest():
    root = json.loads((SOURCES_DIR / "source-provenance.json").read_text())
    manifest = json.loads((SOURCES_DIR / "manifest.json").read_text())["files"]
    assert {s["source_id"] for s in root["sources"]} == {
        "gov-scot-council-tax-by-band-2026-27",
        "ofcom-social-tariffs",
        "glasgow-city-council-routes",
    }
    for source in root["sources"]:
        assert source["url"] and source["licence"] and source["owner"]
        # Kay owns the record; Marcus signed it off as second reviewer (ADR 0010).
        assert source["owner"] == "naykakashima" and source["reviewer"] == "aspekts"
        assert source["verification_status"] == "reviewed" and source["reviewed_on"]
        if source["file"]:
            assert manifest[source["file"]] == source["sha256"]
        if source.get("provider_checks_file"):
            assert manifest[source["provider_checks_file"]] == source["provider_checks_sha256"]
