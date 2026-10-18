"""Six core groups: intake -> rules/provider -> action and trace output (docs/prd/backend.md).

Every group (UC, SCP, CTR, council-tax relief by exemption or SPD, young persons' free bus
and broadband social tariff) is driven through the public API for an eligible, an
ineligible and an unknown path, against both the synthetic stand-in pack and the Glasgow
2026/27 pack. Households reuse recorded PE fixtures or need no model at all; an
unknown path caused by the provider uses the disabled provider.

Every response is also checked for coherence: action rule IDs are the pack's, resolve on
GET /v1/rules/{id} and match the reconciliation rule IDs; source IDs are in the response's
sources; an unknown never carries a confident amount; and financial products (LISA, Help
to Save) never appear. Amounts are model estimates on synthetic households, not oracles.
"""

from __future__ import annotations

import hashlib
import json
import socket
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from decision import profiles
from decision.app import create_app
from decision.assessment import UNVALIDATED_CTR_REASON, Dependencies, _context
from decision.household import Household
from decision.invariants import assessment_errors
from decision.rate_limit import RateLimitConfig, RateLimiter
from decision.rules import glasgow, standin
from decision.rules.loader import NOT_IN_EFFECT, RULES_DIR, load_pack
from integration.policyengine import make_provider
from integration.sources.snapshots import SnapshotBandBills, SnapshotOffers
from integration.sources.standins import SyntheticCouncilResolver
from tests.conftest import assert_contract

ASSESS = "/v1/assessments"
QUESTIONS = "/v1/questions/next"
PACKS = {standin.VERSION: standin.load, glasgow.VERSION: glasgow.load}
FINANCIAL_PRODUCTS = ("lifetime-isa", "help-to-save")

UC = "universal-credit"
SCP = "scottish-child-payment"
CTR = "council-tax-reduction"
RELIEF = "council-tax-relief"
BUS = "young-persons-free-bus"
BROADBAND = "broadband-social-tariff"
CORE = {UC, SCP, CTR, RELIEF, BUS, BROADBAND}
PE_GROUPS = {UC, SCP, CTR}


@pytest.fixture(params=sorted(PACKS))
def pack(request):
    return PACKS[request.param]()


def _client(pack, provider_kind="fixture", provider=None):
    provider = provider or make_provider(provider_kind)
    deps = Dependencies(provider, pack, SnapshotBandBills(), SnapshotOffers())
    app = create_app(
        provider,
        deps=deps,
        resolver=SyntheticCouncilResolver(),  # no live network in CI
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def api(pack):
    with _client(pack) as c:
        yield c


@pytest.fixture
def api_without_model(pack):
    with _client(pack, "off") as c:
        yield c


def request_for(name, edit=None):
    request = profiles.request(name, mode="live")
    if edit:
        edit(request["facts"])
    return request


def assess(api, pack, name, edit=None):
    request = request_for(name, edit)
    response = api.post(ASSESS, json=request)
    body = assert_contract(response, ASSESS)
    assert response.status_code == 200
    assert_coherent(api, pack, body)
    deps = Dependencies(make_provider("fixture"), pack, SnapshotBandBills(), SnapshotOffers())
    candidates = set(_context(request, deps).candidates)
    assert assessment_errors(body, candidates) == []
    return body


def next_question(api, name, edit=None):
    request = request_for(name, edit)
    del request["consent_hosted_calculation"]
    data = assert_contract(api.post(QUESTIONS, json=request), QUESTIONS)["data"]
    return None if data["complete"] else data["question"]["id"]


def household_for(name, edit=None):
    return Household(request_for(name, edit)["facts"])


def rules_for(pack, name):
    """The pack as the assessment sees it: a dated view on the request's assessment date."""
    return pack.on(date.fromisoformat(request_for(name)["assessment_date"]))


def actions(body):
    return {a["entitlement_id"]: a for a in body["data"]["actions"]}


def reconciliations(body, entitlement):
    return [r for r in body["data"]["reconciliations"] if r["entitlement_id"] == entitlement]


def error_codes(body):
    return [e["code"] for e in body["errors"]]


def rule_ids(pack, entitlement):
    return list(pack.entitlements()[entitlement].rule_ids)


def assert_coherent(api, pack, body):
    data = body["data"]
    entitlements = pack.entitlements()
    source_ids = {s["id"] for s in data["sources"]}
    assert data["rule_pack_version"] == pack.version
    assert source_ids == {s["id"] for s in body["provenance"]}
    for action in data["actions"]:
        entitlement = action["entitlement_id"]
        assert entitlement in CORE
        assert action["rule_ids"] == list(entitlements[entitlement].rule_ids)
        assert set(action["source_ids"]) <= source_ids
        assert set(entitlements[entitlement].source_ids) <= set(action["source_ids"])
        assert set(action["prerequisite_ids"]) <= set(entitlements[entitlement].prerequisite_ids)
        for rule_id in action["rule_ids"]:
            rule = assert_contract(api.get(f"/v1/rules/{rule_id}"), "/v1/rules/{id}")
            assert rule["data"]["id"] == rule_id
        value = action["value"]
        if value["value_basis"] == "unknown":
            assert value["lower_pence"] is None and value["upper_pence"] is None
            assert action["base_scenario_first_year_value_pence"] is None
        if action["eligibility"] == "unknown":
            # Unknown is never a confident amount: nothing in the lower or base scenario.
            assert action["likelihood"] == "possible"
            assert value["lower_pence"] in (0, None)
            assert action["base_scenario_first_year_value_pence"] is None
        assert action["expected_first_year_value_pence"] is None
    pack_rules = {r for e in entitlements.values() for r in e.rule_ids}
    # At most one reconciliation per entitlement: never contradictory rows.
    reconciled = [r["entitlement_id"] for r in data["reconciliations"]]
    assert len(reconciled) == len(set(reconciled))
    for reconciliation in data["reconciliations"]:
        assert set(reconciliation["rule_ids"]) <= pack_rules
        if reconciliation["status"] == "unresolved":
            assert reconciliation["adjusted_annual_pence"] is None
    omitted = set(data["omitted_entitlement_ids"])
    assert not omitted & set(actions(body))
    headline = data["headline"]
    if headline["value_basis"] != "unknown":
        assert headline["lower_pence"] <= headline["upper_pence"]
    # Financial products are information only, never actions or headline value.
    assert data["financial_information"] == []
    text = json.dumps(body)
    assert not any(product in text for product in FINANCIAL_PRODUCTS)


def assert_valued(action):
    value = action["value"]
    base = action["base_scenario_first_year_value_pence"]
    assert value["value_basis"] != "unknown"
    assert 0 < value["lower_pence"] <= base <= value["upper_pence"]


# Universal Credit


def test_uc_eligible_is_a_model_estimate_with_its_gate_rule(api, pack):
    uc = actions(assess(api, pack, "jamie"))[UC]
    assert uc["rank"] == 1 and uc["eligibility"] == "eligible"
    assert_valued(uc)
    assert "policyengine" in uc["source_ids"]
    assert "Model estimate at 2026 rates, not an award decision." in uc["assumptions"]


def test_uc_ineligible_student_is_overridden_before_calculation(api, pack):
    body = assess(api, pack, "alex-all-student-flat")
    assert UC not in actions(body) and UC not in body["data"]["omitted_entitlement_ids"]
    (uc,) = reconciliations(body, UC)
    assert uc["status"] == "overridden" and uc["adjusted_annual_pence"] == 0
    assert uc["model_annual_pence"] is None  # never sent to the model
    assert uc["rule_ids"] == rule_ids(pack, UC)


def test_uc_unknown_gate_is_asked_and_never_counted_as_certain(api, pack):
    name = "alex-exceptions-unanswered"
    body = assess(api, pack, name)
    uc = actions(body)[UC]
    assert uc["eligibility"] == "unknown"
    assert uc["value"]["lower_pence"] == 0 and uc["value"]["upper_pence"] > 0
    (reconciliation,) = reconciliations(body, UC)
    assert reconciliation["status"] == "unresolved"
    assert reconciliation["rule_ids"] == rule_ids(pack, UC)
    gate = rules_for(pack, name).student_gates(household_for(name)).uc
    assert gate.status == "unknown"
    assert gate.reason in uc["assumptions"]  # the pack's own wording, surfaced as the trace
    assert next_question(api, name) in gate.missing


# Scottish Child Payment


def test_scp_eligible_is_conditional_on_uc_earlier_in_the_plan(api, pack):
    plan = assess(api, pack, "jamie")["data"]["actions"]
    scp = next(a for a in plan if a["entitlement_id"] == SCP)
    assert scp["eligibility"] == "conditional"
    assert scp["prerequisite_ids"] == [UC]
    assert [a["entitlement_id"] for a in plan].index(UC) < scp["rank"] - 1
    assert_valued(scp)
    assert "Counted only if Universal Credit is awarded first." in scp["assumptions"]


def test_scp_ineligible_without_a_qualifying_child(api, pack):
    body = assess(api, pack, "riley-mixed-household")
    assert SCP not in actions(body)
    assert SCP not in body["data"]["omitted_entitlement_ids"]  # decided, not unknown
    assert reconciliations(body, SCP) == []


def test_model_groups_are_omitted_when_the_model_is_unavailable(api_without_model, pack):
    # Neither pack has a rule-level unknown for SCP (child ages are always known), so its
    # only unknown path is the provider's: UC, SCP and CTR are omitted, never estimated.
    body = assess(api_without_model, pack, "jamie")
    data = body["data"]
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]
    assert body["degraded"] is True and data["model_version"] is None
    assert {UC, SCP, CTR} <= set(data["omitted_entitlement_ids"])
    # Only the independent own-rule result survives, with its own amount.
    assert list(actions(body)) == [RELIEF]
    assert data["headline"] == actions(body)[RELIEF]["value"] | {
        "value_basis": "first_year_portfolio"
    }


# Council Tax Reduction (model output withheld until independently validated)


def test_ctr_eligible_model_amount_is_withheld_not_money(api, pack):
    body = assess(api, pack, "riley-mixed-household")
    assert CTR not in actions(body)
    (ctr,) = reconciliations(body, CTR)
    assert ctr["model_annual_pence"] > 0  # the model would award CTR on the residual
    assert ctr["status"] == "unresolved" and ctr["adjusted_annual_pence"] is None
    assert ctr["rule_ids"] == rule_ids(pack, CTR)
    assert body["data"]["council_tax_liability"]["ctr_annual_pence"] is None


def test_ctr_ineligible_student_is_zero_by_rule(api, pack):
    body = assess(api, pack, "alex-all-student-flat")
    (ctr,) = reconciliations(body, CTR)
    assert ctr["status"] == "overridden" and ctr["adjusted_annual_pence"] == 0
    assert ctr["model_annual_pence"] is None
    # Replay drops the CTR exception once the Glasgow home is exempt; zero then comes
    # from liability rather than a stale student-exclusion answer.
    expected = (
        ["council-tax-liability-route"]
        if pack.version == "glasgow-2026-27"
        else rule_ids(pack, CTR)
    )
    assert ctr["rule_ids"] == expected
    assert body["data"]["council_tax_liability"]["ctr_annual_pence"] == 0


def test_ctr_unknown_gate_in_an_exempt_home_is_zero_by_the_exemption(api, pack):
    # The CTR gate is open, but the home is exempt: liability is zero whatever the gate
    # says, so the exemption's zero is the one reconciliation, not an unresolved amount.
    name = "alex-exceptions-unanswered"
    body = assess(api, pack, name)
    assert rules_for(pack, name).student_gates(household_for(name)).ctr.status == "unknown"
    assert CTR not in actions(body)
    (ctr,) = reconciliations(body, CTR)
    assert ctr["status"] == "overridden" and ctr["adjusted_annual_pence"] == 0
    assert ctr["model_annual_pence"] is None
    assert ctr["rule_ids"] == rule_ids(pack, RELIEF)  # the liability route decided it
    assert body["data"]["council_tax_liability"]["ctr_annual_pence"] == 0


# Council-tax relief: exemption or single person discount


def test_relief_eligible_single_person_discount(api, pack):
    body = assess(api, pack, "jamie")
    relief = actions(body)[RELIEF]
    assert relief["eligibility"] == "eligible"
    assert relief["exclusive_group"] == "council-tax-liability-route"
    assert_valued(relief)
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "single_person_discount"
    discount = liability["baseline_annual_pence"] - liability["residual_before_ctr_annual_pence"]
    assert relief["value"]["upper_pence"] == discount == liability["baseline_annual_pence"] // 4


def test_relief_eligible_exemption_is_the_whole_bill(api, pack):
    body = assess(api, pack, "alex-all-student-flat")
    relief = actions(body)[RELIEF]
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "exempt" and liability["residual_before_ctr_annual_pence"] == 0
    assert relief["value"]["upper_pence"] == liability["baseline_annual_pence"]


def test_relief_ineligible_when_not_liable(api, pack):
    body = assess(
        api, pack, "alex-all-student-flat", lambda f: f.update(council_tax={"liable": False})
    )
    assert RELIEF not in actions(body)
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "none"
    assert liability["residual_before_ctr_annual_pence"] == liability["baseline_annual_pence"]


def test_relief_unknown_when_a_flatmates_student_status_is_unknown(api, pack):
    def edit(facts):
        facts["people"][1]["full_time_student"] = None

    name = "alex-all-student-flat"
    body = assess(api, pack, name, edit)
    relief = actions(body)[RELIEF]
    liability = body["data"]["council_tax_liability"]
    assert relief["eligibility"] == "unknown"
    # Adverse world: the single person discount; favourable: the exemption. Neither is sure.
    assert relief["value"]["lower_pence"] == 0
    assert relief["value"]["upper_pence"] == liability["baseline_annual_pence"]
    assert liability["route"] == "unknown"
    route = rules_for(pack, name).liability_route(household_for(name, edit)).evaluation
    assert route.status == "unknown"
    assert route.reason in relief["assumptions"]  # the pack's own wording, surfaced
    assert next_question(api, name, edit) in route.missing


# Young persons' free bus travel


def _bus_spend(facts):
    facts["bus_travel"] = [
        {"person_id": "alex", "eligible_spend_annual_pence": 30_000},
        {"person_id": "sam", "eligible_spend_annual_pence": 20_000},
    ]


def test_bus_eligible_with_known_spend_is_valued(api, pack):
    body = assess(api, pack, "alex-all-student-flat", _bus_spend)
    bus = actions(body)[BUS]
    assert bus["eligibility"] == "eligible"
    assert_valued(bus)
    assert bus["value"]["upper_pence"] <= 50_000  # displaced spend, less the card wait


def test_bus_ineligible_outside_the_age_range(api, pack):
    # Jamie is 24 and the child is 3: nobody is within the age range.
    assert BUS not in actions(assess(api, pack, "jamie"))


def test_bus_ineligible_when_everyone_has_or_awaits_a_card(api, pack):
    def edit(facts):
        facts["bus_travel"] = [
            {"person_id": "alex", "card_status": "active"},
            {"person_id": "sam", "card_status": "pending"},
        ]

    assert BUS not in actions(assess(api, pack, "alex-all-student-flat", edit))


def test_bus_unknown_spend_is_listed_but_not_counted(api, pack):
    body = assess(api, pack, "alex-all-student-flat")
    bus, relief = actions(body)[BUS], actions(body)[RELIEF]
    assert bus["eligibility"] == "eligible"
    assert bus["value"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}
    # The headline is the valued relief alone.
    headline = body["data"]["headline"]
    assert (headline["lower_pence"], headline["upper_pence"]) == (
        relief["value"]["lower_pence"],
        relief["value"]["upper_pence"],
    )
    assert (
        "Actions with an unknown value are listed but not counted in the total."
        in (body["data"]["ranking"]["assumptions"])
    )


# Broadband social tariff


def _broadband(current_monthly_pence):
    def edit(facts):
        facts["broadband"] = {"current_monthly_pence": current_monthly_pence, "exit_cost_pence": 0}

    return edit


def test_broadband_eligible_saving_is_conditional_on_uc(api, pack):
    body = assess(api, pack, "jamie", _broadband(9_000))
    broadband = actions(body)[BROADBAND]
    assert broadband["eligibility"] == "conditional"  # curated offer, needs a UC award
    assert broadband["prerequisite_ids"] == [UC]
    assert_valued(broadband)
    assert broadband["value"]["upper_pence"] <= 9_000 * 12
    offer_sources = set(broadband["source_ids"]) - set(pack.entitlements()[BROADBAND].source_ids)
    assert offer_sources  # the reviewed offer the saving is priced from


def test_broadband_ineligible_without_service_asks_nothing(api, pack):
    def edit(facts):
        facts["broadband"] = {"service_available": False}

    assert BROADBAND not in actions(assess(api, pack, "jamie", edit))
    assert next_question(api, "jamie", edit) is None


def test_broadband_unknown_amount_is_asked_and_never_displaces_valued_actions(api, pack):
    jamie = assess(api, pack, "jamie")
    assert BROADBAND not in actions(jamie)
    assert next_question(api, "jamie") == "broadband-current-monthly-pence"
    # An answer that makes it worth less than the valued plan leaves the plan alone.
    cheap = assess(api, pack, "jamie", _broadband(1_500))
    assert cheap["data"]["headline"] == jamie["data"]["headline"]
    assert list(actions(cheap)) == list(actions(jamie))


# Sweep: every bundled profile is coherent and free of financial products


@pytest.mark.parametrize("name", sorted(profiles.PROFILES))
def test_every_profile_is_coherent(api, pack, name):
    body = assess(api, pack, name)
    assert {a["entitlement_id"] for a in body["data"]["actions"]} <= CORE


def test_unknown_council_assesses_no_group(api, pack):
    body = assess(api, pack, "jamie", lambda f: f.update(council="OTHER"))
    data = body["data"]
    assert data["actions"] == [] and set(data["omitted_entitlement_ids"]) == CORE
    assert data["headline"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}


# Orchestration-level check: rules outside their effective dates (ADR 0010)
#
# A minimal check that the assessment honours the loader's date disabling end to end.
# Rule data and expired/malformed rule fixtures are Kay's (issue #13); this only moves the
# assessment date outside both packs' 2026/27 effective period.
#
# The fixture provider has no recording for the households these dates produce (the
# disabled gates widen them to two worlds), so the model-valued groups are checked with
# the real local model under the `policyengine` marker below. The fast tests cover only
# what does not depend on the model.

OUT_OF_EFFECT_DAYS = ["2026-03-31", "2027-04-01"]
# Every group is unvalued and the plan holds three, so the order is the tie-break's.
OUT_OF_EFFECT_PLAN = [RELIEF, BUS, CTR]
OUT_OF_EFFECT_OMITTED = sorted([BROADBAND, SCP, UC])
OWN_RULE_GROUPS = {RELIEF, BUS, BROADBAND}


def assess_on(api, pack, name, day, edit=None):
    request = request_for(name, edit)
    request["assessment_date"] = day
    response = api.post(ASSESS, json=request)
    body = assert_contract(response, ASSESS)
    assert response.status_code == 200
    assert_coherent(api, pack, body)
    return body


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
@pytest.mark.parametrize("name", ["jamie", "alex-all-student-flat"])
def test_orchestration_out_of_effect_own_rules_yield_no_amounts(api, pack, name, day):
    body = assess_on(api, pack, name, day)
    data = body["data"]
    assert body["degraded"] is True
    own = [a for a in data["actions"] if a["entitlement_id"] in OWN_RULE_GROUPS]
    assert own  # bus travel at least is listed, as unknown
    for action in own:
        assert action["eligibility"] == "unknown"
        assert action["value"] == {
            "lower_pence": None,
            "upper_pence": None,
            "value_basis": "unknown",
        }
        assert NOT_IN_EFFECT in action["assumptions"]
    # The disabled student gates are reported as unresolved, never as an exclusion.
    for entitlement in (UC, CTR):
        (gate,) = [r for r in reconciliations(body, entitlement) if NOT_IN_EFFECT in r["reason"]]
        assert gate["status"] == "unresolved" and gate["adjusted_annual_pence"] is None
    assert data["council_tax_liability"]["ctr_annual_pence"] is None


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
def test_orchestration_out_of_effect_route_is_unknown_not_none(api, pack, day):
    # The loader disables the route as LiabilityRoute("none", "none", unknown); the
    # orchestration must not read that as "no discount" on the full bill.
    body = assess_on(api, pack, "jamie", day)
    data = body["data"]
    liability = data["council_tax_liability"]
    assert liability["route"] == "unknown"
    assert liability["residual_before_ctr_annual_pence"] is None
    assert liability["ctr_annual_pence"] is None
    relief = actions(body)[RELIEF]
    assert relief["eligibility"] == "unknown"
    assert relief["value"]["value_basis"] == "unknown"
    assert NOT_IN_EFFECT in relief["assumptions"]


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
@pytest.mark.parametrize("name", ["jamie", "alex-all-student-flat"])
def test_orchestration_out_of_effect_model_groups_are_listed_or_omitted(api, pack, name, day):
    # Every gating rule is out of effect, so no model amount can be used and none is asked
    # for: UC, SCP and CTR are listed as unknown or, without a slot, disclosed as omitted.
    body = assess_on(api, pack, name, day)
    data = body["data"]
    assert error_codes(body) == [] and data["model_version"] is None
    listed = actions(body)
    for action in listed.values():
        assert action["eligibility"] == "unknown"
        assert action["value"]["value_basis"] == "unknown"
    assert data["headline"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}
    # Every rule is disabled, so no group is decided: three fill the plan's slots and the
    # rest are disclosed as omitted, never dropped.
    assert list(listed) == OUT_OF_EFFECT_PLAN
    assert data["omitted_entitlement_ids"] == OUT_OF_EFFECT_OMITTED


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
def test_recorded_exemption_keeps_its_zero_residual_when_the_route_is_out_of_effect(api, pack, day):
    # The household's existing exemption is a fact, and an exempt bill is zero whatever the
    # route rule says, so the residual and CTR stay known (zero).
    def edit(facts):
        facts["council_tax"] = {**facts.get("council_tax", {}), "existing_route": "exempt"}

    body = assess_on(api, pack, "jamie", day, edit)
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "exempt"
    assert liability["residual_before_ctr_annual_pence"] == 0
    assert liability["ctr_annual_pence"] == 0
    assert RELIEF not in actions(body)  # already in place, never re-recommended


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
def test_recorded_single_person_discount_residual_stays_unknown_out_of_effect(api, pack, day):
    # Unlike an exemption, the discount's size is the route rule's data, which is not in
    # effect, so the residual is not stated.
    def edit(facts):
        facts["council_tax"] = {
            **facts.get("council_tax", {}),
            "existing_route": "single_person_discount",
        }

    body = assess_on(api, pack, "jamie", day, edit)
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "unknown"
    assert liability["residual_before_ctr_annual_pence"] is None


def test_undetermined_route_is_unknown_even_on_an_in_effect_date(api, pack, monkeypatch):
    # The guard does not depend on dates: an unknown route whose bracket is a single point
    # (here the loader's disabled shape, injected) is no route at all.
    from decision.rules.types import Evaluation, LiabilityRoute

    def undetermined(self, household):
        evaluation = Evaluation("unknown", tuple(rule_ids(pack, RELIEF)), "Route not decided.")
        return LiabilityRoute("none", "none", evaluation, {})

    monkeypatch.setattr(type(pack), "liability_route", undetermined)
    body = assess(api, pack, "alex-all-student-flat")
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "unknown"
    assert liability["residual_before_ctr_annual_pence"] is None
    relief = actions(body)[RELIEF]
    assert relief["eligibility"] == "unknown" and relief["value"]["value_basis"] == "unknown"
    assert "Route not decided." in relief["assumptions"]


# Out-of-effect detection: dates from the public rule, pinned against the loader
#
# The orchestration cannot tell a disabled rule from an unanswered one by status or by an
# empty `missing` (an unknown student status is unknown with no question IDs), so it reads
# the rule's effective dates from `RulePack.public_rule`. These tests pin that the two
# agree for every rule in both packs, and that open questions keep ADR 0009's treatment.


def _context_on(pack, name, day=None, edit=None):
    from decision.assessment import _context

    request = request_for(name, edit)
    if day:
        request["assessment_date"] = day
    deps = Dependencies(make_provider("fixture"), pack, SnapshotBandBills(), SnapshotOffers())
    return _context(request, deps)


@pytest.mark.parametrize("name", sorted(profiles.PROFILES))
def test_in_effect_unknowns_are_open_questions_not_disabled(pack, name):
    ctx = _context_on(pack, name)
    assert ctx.disabled == set()
    assert all(e.reason != NOT_IN_EFFECT for e in ctx.evaluations.values())


@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
@pytest.mark.parametrize("name", sorted(profiles.PROFILES))
def test_disabled_set_matches_the_loaders_date_disabling(pack, name, day):
    ctx = _context_on(pack, name, day)
    by_loader = {e for e, ev in ctx.evaluations.items() if ev.reason == NOT_IN_EFFECT}
    assert ctx.disabled == by_loader == set(CORE)  # every rule in both packs is 2026/27


def _boundary_days(rule):
    start = date.fromisoformat(rule["effective_from"])
    end = date.fromisoformat(rule["effective_to"])
    one = timedelta(days=1)
    return [start - one, start, start + one, end - one, end, end + one]


@pytest.mark.parametrize("version", sorted(PACKS))
def test_date_detection_matches_the_loader_on_every_boundary(version):
    from decision.assessment import _not_in_effect
    from decision.rules.types import Evaluation

    pack = PACKS[version]()
    rules = pack._rules  # the loader's own RuleData, to compare its in_effect exactly
    assert rules
    for rule_id, data in rules.items():
        public = pack.public_rule(rule_id)
        for day in _boundary_days(public):
            unknown = Evaluation("unknown", (rule_id,), "any reason")
            assert _not_in_effect(pack, unknown, day) is (not data.in_effect(day)), (
                rule_id,
                day,
            )
        start = date.fromisoformat(public["effective_from"])
        end = date.fromisoformat(public["effective_to"])
        unknown = Evaluation("unknown", (rule_id,), "any reason")
        assert not _not_in_effect(pack, unknown, start)
        assert not _not_in_effect(pack, unknown, end)
        assert _not_in_effect(pack, unknown, start - timedelta(days=1))
        assert _not_in_effect(pack, unknown, end + timedelta(days=1))
        # A pass or fail is never treated as disabled, whatever the day.
        for status in ("pass", "fail"):
            known = Evaluation(status, (rule_id,), "any reason")
            assert not _not_in_effect(pack, known, end + timedelta(days=1))


def test_unknown_student_status_with_no_question_is_still_an_open_question(pack):
    # Unknown with an empty `missing`, like a disabled rule, but in effect: ADR 0009
    # applies, so a favourable world is modelled and the gate is not disabled.
    def edit(facts):
        facts["people"][0]["full_time_student"] = None

    ctx = _context_on(pack, "alex-all-student-flat", edit=edit)
    assert ctx.uc_gate.status == "unknown" and ctx.uc_gate.missing == ()
    assert ctx.disabled == set() and UC not in ctx.unvalued
    assert ctx.worlds == ("adverse", "favourable")


# One gating rule out of effect, the rest in effect


@pytest.fixture
def expire(pack, tmp_path):
    """The pack with one rule ending before the profiles' assessment date.

    Takes an entitlement ID, or "student-income" for the student_income role.
    """

    def expired(entitlement):
        module = {standin.VERSION: standin, glasgow.VERSION: glasgow}[pack.version]
        document = json.loads((RULES_DIR / pack.version / "pack.json").read_text())
        if entitlement == "student-income":
            (rule_id,) = [r["id"] for r in document["rules"] if r["role"] == "student_income"]
        else:
            (rule_id,) = rule_ids(pack, entitlement)
        next(r for r in document["rules"] if r["id"] == rule_id)["effective_to"] = "2026-09-30"
        raw = (json.dumps(document, indent=2) + "\n").encode()
        (tmp_path / pack.version).mkdir()
        (tmp_path / pack.version / "pack.json").write_bytes(raw)
        entry = {"version": pack.version, "path": f"{pack.version}/pack.json", "label": "test"}
        entry["sha256"] = hashlib.sha256(raw).hexdigest()
        manifest = {"schema": "unclaimed.rule-manifest/1", "packs": [entry]}
        (tmp_path / "manifest.json").write_text(json.dumps(manifest))
        return load_pack(pack.version, module.PREDICATES, tmp_path)

    return expired


def test_expired_scp_rule_is_unknown_while_uc_is_still_valued(api, pack, expire):
    # SCP's rule is disabled; UC's gate is in effect. The model request is unchanged (the
    # recorded fixture still answers it), but SCP gets no amount in any bound. Unknown
    # actions only fill spare slots; the withheld CTR takes the third, so SCP is disclosed
    # as omitted.
    expired = expire(SCP)
    with _client(expired) as expired_api:
        body = assess(expired_api, expired, "jamie")
    baseline = assess(api, pack, "jamie")
    assert error_codes(body) == []
    assert list(actions(body)) == [UC, RELIEF, CTR]
    assert body["data"]["omitted_entitlement_ids"] == [SCP]
    assert actions(body)[UC]["value"] == actions(baseline)[UC]["value"]
    assert_valued(actions(body)[UC])
    # SCP's amount leaves the headline, in the high bound too.
    headline, before = body["data"]["headline"], baseline["data"]["headline"]
    scp_before = actions(baseline)[SCP]["value"]
    assert headline["upper_pence"] == before["upper_pence"] - scp_before["upper_pence"]
    assert headline["lower_pence"] == before["lower_pence"] - scp_before["lower_pence"]


def test_expired_student_income_rule_disputes_uc_and_ctr_but_disables_nothing(api, pack, expire):
    # student_income is not a gate: the pack exposes it only as
    # StudentGates.student_income_unmodelled, true whenever the rule does not pass. Expired,
    # it marks UC and CTR as disputed (ADR 0009: counted in the high bound only) for every
    # household, students or not. The gates stay in effect and nothing is disabled.
    expired = expire("student-income")
    ctx = _context_on(expired, "jamie")
    assert ctx.uc_gate.status == "pass" and ctx.ctr_gate.status == "pass"
    assert ctx.disabled == set() and ctx.unvalued == set()
    assert {UC, CTR} <= ctx.disputed
    with _client(expired) as expired_api:
        body = assess(expired_api, expired, "jamie")
    assert error_codes(body) == []  # the model request is unchanged
    uc = actions(body)[UC]
    assert uc["eligibility"] == "conditional"
    assert uc["value"]["lower_pence"] == 0 and uc["value"]["upper_pence"] > 0
    assert uc["base_scenario_first_year_value_pence"] is None
    assert "Student income is not in the model, so the amount is unresolved." in (uc["assumptions"])


def test_plan_with_no_value_even_at_best_has_an_unknown_headline(pack, expire):
    # Relief is unvalued (route rule expired) and the bus spend is unanswered: every plan
    # action is unknown in the high bound, so the headline is unknown, not a confident 0.
    expired = expire(RELIEF)
    with _client(expired) as expired_api:
        body = assess(expired_api, expired, "alex-all-student-flat")
    data = body["data"]
    assert data["actions"]
    for action in data["actions"]:
        assert action["value"]["value_basis"] == "unknown"
    assert {RELIEF, BUS} <= set(actions(body))
    assert data["headline"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}


# With the real local model (opt-in: uv run --extra policyengine pytest -m policyengine)
#
# These households have no recording, so they run on the pinned local model instead.


@pytest.fixture(scope="module")
def local_provider():
    pytest.importorskip("policyengine_uk")
    from integration.policyengine import LocalProvider, load_snapshot

    local = LocalProvider(load_snapshot())
    local.warm()
    return local


@pytest.fixture
def model_api(pack, local_provider, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise RuntimeError("network disabled in local model tests")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    deps = Dependencies(local_provider, pack, SnapshotBandBills(), SnapshotOffers())
    app = create_app(
        local_provider,
        deps=deps,
        resolver=SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(params=["jamie", "alex-all-student-flat"])
def name(request):
    return request.param


@pytest.fixture(params=OUT_OF_EFFECT_DAYS)
def day(request):
    return request.param


@pytest.fixture
def modelled_body(model_api, pack, name, day):
    """An out-of-effect assessment with the real model available, precondition checked.

    What is under test is rule dating, not a provider failure that would omit the model
    groups for an unrelated reason, so a broken precondition errors here rather than
    passing or failing the test for the wrong reason.
    """
    body = assess_on(model_api, pack, name, day)
    assert error_codes(body) == [], "precondition: no adapter failure"
    return body


@pytest.mark.policyengine
def test_orchestration_out_of_effect_gates_yield_no_amounts(modelled_body):
    data = modelled_body["data"]
    for action in data["actions"]:
        assert action["eligibility"] == "unknown"
        assert action["value"] == {
            "lower_pence": None,
            "upper_pence": None,
            "value_basis": "unknown",
        }
        assert action["base_scenario_first_year_value_pence"] is None
    assert data["headline"]["value_basis"] == "unknown"  # nothing counted
    assert list(actions(modelled_body)) == OUT_OF_EFFECT_PLAN
    assert data["omitted_entitlement_ids"] == OUT_OF_EFFECT_OMITTED


@pytest.mark.policyengine
def test_expired_uc_gate_withholds_uc_and_what_needs_it(pack, expire, local_provider):
    # UC's gate is disabled; SCP and the broadband tariff need a UC award, so none of the
    # three gets an amount. The relief, still in effect, is the only value counted.
    def edit(facts):
        facts["broadband"] = {"current_monthly_pence": 9_000, "exit_cost_pence": 0}

    expired = expire(UC)
    with _client(expired, provider=local_provider) as api:
        body = assess(api, expired, "jamie", edit)
    data = body["data"]
    assert error_codes(body) == []
    listed = actions(body)
    assert list(listed) == [RELIEF, UC, SCP]
    assert data["omitted_entitlement_ids"] == [BROADBAND]
    assert listed[UC]["eligibility"] == "unknown"
    assert listed[SCP]["eligibility"] == "conditional"  # its own rule is in effect
    for entitlement in (UC, SCP):
        assert listed[entitlement]["value"]["value_basis"] == "unknown"
        assert listed[entitlement]["base_scenario_first_year_value_pence"] is None
    (gate,) = reconciliations(body, UC)
    assert gate["status"] == "unresolved" and NOT_IN_EFFECT in gate["reason"]
    assert data["headline"]["upper_pence"] == listed[RELIEF]["value"]["upper_pence"]


@pytest.mark.policyengine
def test_unknown_student_status_is_still_resolved_for_you_in_the_high_bound(model_api, pack):
    # The open-question counterpart (ADR 0009): an in-effect gate that is unknown with no
    # question IDs still values UC in the high bound, and never in the low. The home is not
    # liable and the bus card is held, so unknown-valued actions do not compete for slots.
    def edit(facts):
        facts["people"][0]["full_time_student"] = None
        facts["council_tax"] = {"liable": False}
        facts["bus_travel"] = [{"person_id": "alex", "card_status": "active"}]

    body = assess(model_api, pack, "alex-exceptions-unanswered", edit)
    assert error_codes(body) == []
    uc = actions(body)[UC]
    assert uc["eligibility"] == "unknown"
    assert uc["value"]["lower_pence"] == 0 and uc["value"]["upper_pence"] > 0


@pytest.mark.policyengine
def test_ctr_unknown_gate_with_the_model_has_one_reconciliation(model_api, pack):
    def edit(facts):
        # Alex's exceptions are unanswered; the flatmate works, so the home is liable.
        facts["people"][1] |= {"full_time_student": False, "age": 30}
        facts["answers"] = []

    name = "alex-all-student-flat"
    body = assess(model_api, pack, name, edit)
    assert error_codes(body) == []
    (row,) = reconciliations(body, CTR)
    assert row["status"] == "unresolved" and row["adjusted_annual_pence"] is None
    assert row["model_annual_pence"] is None  # the adverse world never claims CTR
    gate = rules_for(pack, name).student_gates(household_for(name, edit)).ctr
    assert gate.status == "unknown"
    assert gate.reason in row["reason"]  # both reasons survive in the one row
    assert UNVALIDATED_CTR_REASON in row["reason"]
