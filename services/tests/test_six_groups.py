"""Six core groups: intake -> rules/provider -> action and trace output (docs/prd/backend.md).

Every group (UC, SCP, CTR, council-tax relief by exemption or SPD, young persons' free bus
and broadband social tariff) is driven through the public API for an eligible, an
ineligible and an unknown path, against both the synthetic stand-in pack and the Glasgow
2026/27 draft pack. Households reuse recorded PE fixtures or need no model at all; an
unknown path caused by the provider uses the disabled provider.

Every response is also checked for coherence: action rule IDs are the pack's, resolve on
GET /v1/rules/{id} and match the reconciliation rule IDs; source IDs are in the response's
sources; an unknown never carries a confident amount; and financial products (LISA, Help
to Save) never appear. Amounts are model estimates on synthetic households, not oracles.
"""

from __future__ import annotations

import json
import socket
from datetime import date

import pytest
from fastapi.testclient import TestClient

from decision import profiles
from decision.app import create_app
from decision.assessment import Dependencies
from decision.household import Household
from decision.rate_limit import RateLimitConfig, RateLimiter
from decision.rules import glasgow, standin
from decision.rules.loader import NOT_IN_EFFECT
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


@pytest.fixture(params=sorted(PACKS))
def pack(request):
    return PACKS[request.param]()


def _client(pack, provider_kind="fixture"):
    provider = make_provider(provider_kind)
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
    response = api.post(ASSESS, json=request_for(name, edit))
    body = assert_contract(response, ASSESS)
    assert response.status_code == 200
    assert_coherent(api, pack, body)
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
    assert ctr["model_annual_pence"] is None and ctr["rule_ids"] == rule_ids(pack, CTR)
    assert body["data"]["council_tax_liability"]["ctr_annual_pence"] == 0


def test_ctr_unknown_gate_never_becomes_money(api, pack):
    body = assess(api, pack, "alex-exceptions-unanswered")
    assert CTR not in actions(body)
    unresolved = [r for r in reconciliations(body, CTR) if r["status"] == "unresolved"]
    assert [r["rule_ids"] for r in unresolved] == [rule_ids(pack, CTR)]
    assert all(r["model_annual_pence"] is None for r in reconciliations(body, CTR))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Suspected bug: with the CTR student gate unknown in an exempt home, the response "
        "carries two contradictory CTR reconciliations (unresolved/null from the gate and "
        "overridden/0 from the exemption). decision/assessment.py appends both."
    ),
)
def test_ctr_has_one_reconciliation_per_entitlement(api, pack):
    body = assess(api, pack, "alex-exceptions-unanswered")
    ids = [r["entitlement_id"] for r in body["data"]["reconciliations"]]
    assert len(ids) == len(set(ids))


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


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Suspected bug: a council-tax route rule outside its effective dates is disabled as "
        "LiabilityRoute('none', 'none', unknown) in decision/rules/loader.py, so the response "
        "states route 'none' with the full bill as residual (a confident conclusion) and "
        "council-tax relief silently disappears instead of being unknown or omitted."
    ),
)
@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
def test_orchestration_out_of_effect_route_is_unknown_not_none(api, pack, day):
    body = assess_on(api, pack, "jamie", day)
    data = body["data"]
    assert data["council_tax_liability"]["route"] == "unknown"
    assert RELIEF in actions(body) or RELIEF in data["omitted_entitlement_ids"]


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


def error_codes(body):
    return [e["code"] for e in body["errors"]]


@pytest.mark.policyengine
@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
@pytest.mark.parametrize("name", ["jamie", "alex-all-student-flat"])
def test_orchestration_out_of_effect_is_modelled_not_an_adapter_failure(model_api, pack, name, day):
    # Precondition for the xfail below: what is under test is rule dating, not a provider
    # failure that would omit the model groups for an unrelated reason.
    body = assess_on(model_api, pack, name, day)
    assert error_codes(body) == []
    assert body["data"]["model_version"] is not None


@pytest.mark.policyengine
@pytest.mark.xfail(
    strict=True,
    reason=(
        "Suspected bug 3: an expired student gate is treated like an unanswered gate, so the "
        "favourable world is still modelled and upper amounts are shown (Jamie: UC upper "
        "925,610p, SCP upper 126,900p, headline upper 1,052,510p) for actions whose gating "
        "rule is not in effect. ADR 0010: a disabled rule yields unknown, not an amount."
    ),
)
@pytest.mark.parametrize("day", OUT_OF_EFFECT_DAYS)
@pytest.mark.parametrize("name", ["jamie", "alex-all-student-flat"])
def test_orchestration_out_of_effect_gates_yield_no_amounts(model_api, pack, name, day):
    body = assess_on(model_api, pack, name, day)
    data = body["data"]
    assert "ADAPTER_ERROR" not in error_codes(body)
    for action in data["actions"]:
        assert action["eligibility"] == "unknown"
        assert action["value"] == {
            "lower_pence": None,
            "upper_pence": None,
            "value_basis": "unknown",
        }
        assert action["base_scenario_first_year_value_pence"] is None
    assert data["headline"]["upper_pence"] in (0, None)  # nothing counted


@pytest.mark.policyengine
@pytest.mark.xfail(
    strict=True,
    reason=(
        "Suspected bug 1 (model case): with the CTR student gate unknown and a liable home, "
        "decision/assessment.py appends an unresolved CTR reconciliation from the gate and "
        "another from _unvalidated_reconciliations, so CTR has two unresolved rows."
    ),
)
def test_ctr_unknown_gate_with_the_model_has_one_reconciliation(model_api, pack):
    def edit(facts):
        # Alex's exceptions are unanswered; the flatmate works, so the home is liable.
        facts["people"][1] |= {"full_time_student": False, "age": 30}
        facts["answers"] = []

    body = assess(model_api, pack, "alex-all-student-flat", edit)
    assert error_codes(body) == []
    rows = reconciliations(body, CTR)
    assert all(r["status"] == "unresolved" for r in rows)
    assert len(rows) == 1
