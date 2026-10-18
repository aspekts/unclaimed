"""Mandatory PE/correctness cases (docs/prd/backend.md) through the real orchestration.

Recorded synthetic fixtures only. Amounts are model estimates, not award oracles; the
assertions are about gates, sequencing, interactions and honesty, plus exact replay.

Every case runs against both the synthetic stand-in pack and the Glasgow 2026/27 draft
pack (ADR 0010 acceptance: a pack must keep these cases passing).
"""

from __future__ import annotations

import copy
import json

import pytest

from decision import assessment, portfolio, profiles
from decision.assessment import Dependencies, assess, plan_requests
from decision.envelope import ApiError
from decision.invariants import assessment_errors
from decision.rules import glasgow, standin
from integration.policyengine import AdapterError, CalculationResult, FailureKind, make_provider
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.variables import ENTITY_GROUPS
from integration.sources.standins import SyntheticBandBills, SyntheticOffers

PACKS = {standin.VERSION: standin.load, glasgow.VERSION: glasgow.load}
_pack = standin.load  # replaced per test by the `rule_pack` fixture


@pytest.fixture(params=sorted(PACKS))
def rule_pack(request, monkeypatch):
    """Run a case on every pack, including cases assessed through decision.wiring."""
    monkeypatch.setitem(globals(), "_pack", PACKS[request.param])
    monkeypatch.setenv("UNCLAIMED_RULE_PACK", request.param)
    return PACKS[request.param]()


# Applied to every case whose outcome goes through a rule pack; replays of recorded
# fixtures run once.
per_pack = pytest.mark.usefixtures("rule_pack")


class Recording:
    """Wraps a provider and keeps the requests it was asked to calculate."""

    def __init__(self, inner):
        self.inner, self.snapshot, self.name, self.requests = inner, inner.snapshot, "rec", []

    def calculate(self, request):
        self.requests.append(request)
        return self.inner.calculate(request)

    def health(self):
        return self.inner.health()


class NullOutputs(Recording):
    """status ok with a null requested output: must still be an adapter error."""

    def calculate(self, request):
        self.requests.append(request)
        groups = {n: ENTITY_GROUPS[self.snapshot.variables[n]["entity"]] for n in request.outputs}
        raw = {n: dict.fromkeys(request.situation[g], None) for n, g in groups.items()}
        return self.snapshot.check_outputs(request, raw)


class ZeroOutputs(Recording):
    """A model run that succeeds with every requested output zero, for any household."""

    def calculate(self, request):
        self.requests.append(request)
        groups = {n: ENTITY_GROUPS[self.snapshot.variables[n]["entity"]] for n in request.outputs}
        raw = {n: dict.fromkeys(request.situation[g], 0.0) for n, g in groups.items()}
        return CalculationResult(
            outputs=self.snapshot.check_outputs(request, raw),
            period=request.period,
            provider=self.name,
            model_version=self.snapshot.model_version,
            metadata_sha256=self.snapshot.sha256,
            warnings=("Synthetic zero outputs, not a calculation.",),
        )


def deps(provider=None):
    provider = provider or Recording(make_provider("fixture"))
    return Dependencies(provider, _pack(), SyntheticBandBills(), SyntheticOffers())


def run(name, edit=None, provider=None):
    request = profiles.request(name, mode="live")
    if edit:
        edit(request["facts"])
    d = deps(provider)
    body = assess(request, d)
    assert assessment_errors(body) == []
    return body, d.provider


def plan(body):
    return [a["entitlement_id"] for a in body["data"]["actions"]]


def households(request):
    return request.situation["households"].values()


def benunits(request):
    return request.situation["benunits"]


# Jamie


def test_cases_run_on_the_selected_pack(rule_pack):
    from decision import wiring

    body, _ = run("jamie")
    assert body["data"]["rule_pack_version"] == rule_pack.version
    assert wiring.dependencies(make_provider("off")).rules.version == rule_pack.version


def test_jamie_regression_replays_exact_model_outputs():
    fixture = json.loads((DATA_DIR / "fixtures" / "jamie-2026.json").read_text())
    assert fixture["outputs"]["universal_credit"]["family"] == 10240.796875
    assert fixture["outputs"]["child_benefit"]["family"] == 1406.5999755859375
    assert fixture["outputs"]["scottish_child_payment"]["child"] == 1466.4000244140625
    assert fixture["outputs"]["council_tax_reduction"]["home"] == 0.0
    assert fixture["model_version"] == "2.135.3"


@per_pack
def test_jamie_answers_which_three_first():
    body, provider = run("jamie")
    data = body["data"]
    assert plan(body) == ["universal-credit", "scottish-child-payment", "council-tax-relief"]
    uc, scp, relief = data["actions"]
    assert scp["prerequisite_ids"] == ["universal-credit"] and scp["eligibility"] == "conditional"
    assert relief["exclusive_group"] == "council-tax-liability-route"
    # One batched model call per assessment; 2026 annual UC rate less a five-week wait.
    assert len(provider.requests) == 1
    assert uc["base_scenario_first_year_value_pence"] == 1_024_080 * 47 // 52
    liability = data["council_tax_liability"]
    assert liability == {
        "baseline_annual_pence": 140_000,
        "route": "single_person_discount",
        "residual_before_ctr_annual_pence": 105_000,
        "ctr_annual_pence": None,  # withheld: the model's CTR failed the independent check
    }
    (ctr,) = [r for r in data["reconciliations"] if r["entitlement_id"] == "council-tax-reduction"]
    assert ctr["status"] == "unresolved" and ctr["adjusted_annual_pence"] is None
    headline = data["headline"]
    assert headline["value_basis"] == "first_year_portfolio"
    assert headline["lower_pence"] <= headline["upper_pence"]
    assert all(a["expected_first_year_value_pence"] is None for a in data["actions"])
    assert data["ranking"]["calibrated"] is False


@per_pack
def test_take_up_flags_follow_gates_and_glasgow_is_explicit():
    _, provider = run("jamie")
    (request,) = provider.requests
    for home in households(request):
        assert home["region"] == {"2026": "SCOTLAND"}
        assert home["local_authority"] == {"2026": "GLASGOW_CITY"}
        assert home["brma"] == {"2026": "GREATER_GLASGOW"}  # model default is LOTHIAN
    assert not any("is_uc_eligible" in unit for unit in benunits(request).values())
    assert {unit["would_claim_uc"]["2026"] for unit in benunits(request).values()} == {True, False}


# Students


@per_pack
def test_all_student_flat_needs_no_model_and_gets_no_spurious_award():
    body, provider = run("alex-all-student-flat")
    data = body["data"]
    assert provider.requests == []  # UC and CTR gated out before calculation
    assert plan(body) == ["council-tax-relief", "young-persons-free-bus"]
    assert data["council_tax_liability"] == {
        "baseline_annual_pence": 140_000,
        "route": "exempt",
        "residual_before_ctr_annual_pence": 0,
        "ctr_annual_pence": 0,
    }
    relief = data["actions"][0]
    assert relief["value"]["upper_pence"] == 140_000  # whole bill, no additive SPD on top
    reconciled = {r["entitlement_id"]: r for r in data["reconciliations"]}
    assert reconciled["universal-credit"]["adjusted_annual_pence"] == 0
    assert reconciled["council-tax-reduction"]["adjusted_annual_pence"] == 0
    assert all(r["status"] == "overridden" for r in reconciled.values())


def test_alex_raw_diagnostics_show_why_input_gates_are_needed():
    raw = json.loads((DATA_DIR / "fixtures" / "alex-raw-2026.json").read_text())["outputs"]
    gate = json.loads((DATA_DIR / "fixtures" / "alex-uc-gate-only-2026.json").read_text())[
        "outputs"
    ]
    assert raw["universal_credit"]["alex_unit"] == pytest.approx(6162.96, abs=0.01)
    assert gate["universal_credit"]["alex_unit"] == 0
    assert gate["council_tax_reduction"]["flat"] == pytest.approx(986.76, abs=0.01)


@per_pack
def test_excluded_student_with_a_bill_never_requests_ctr():
    # Alex alone in a non-exempt home (a non-student flatmate): UC and CTR both excluded.
    def edit(facts):
        facts["people"][1]["full_time_student"] = False
        facts["people"][1]["age"] = 30

    request = profiles.request("alex-all-student-flat", mode="live")
    edit(request["facts"])
    assert plan_requests(request, deps()) == []  # nothing left for PE to calculate
    body, _ = run("alex-all-student-flat", edit)
    assert "council-tax-reduction" not in plan(body)
    assert "universal-credit" not in plan(body)


@per_pack
def test_student_lone_parent_passes_exception_gates():
    body, provider = run("morgan-student-lone-parent")
    (request,) = provider.requests
    assert not any("is_uc_eligible" in unit for unit in benunits(request).values())
    assert "council_tax_reduction" not in request.outputs  # exempt: zero liability
    assert set(plan(body)) == {"universal-credit", "scottish-child-payment", "council-tax-relief"}
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "exempt" and liability["ctr_annual_pence"] == 0


@per_pack
def test_student_lone_parent_without_funding_answer_keeps_amounts_unresolved():
    def edit(facts):
        facts["answers"] = [{"question_id": "student-dependent-child", "value": True}]

    request = profiles.request("morgan-student-lone-parent", mode="live")
    edit(request["facts"])
    keys = [c.key() for c in plan_requests(request, deps())]
    recorded = [
        c.key() for c in plan_requests(profiles.request("morgan-student-lone-parent"), deps())
    ]
    assert keys == recorded  # same household; only the amount is disputed
    body, _ = run("morgan-student-lone-parent", edit)
    uc = next(a for a in body["data"]["actions"] if a["entitlement_id"] == "universal-credit")
    assert uc["eligibility"] == "conditional"
    assert uc["base_scenario_first_year_value_pence"] is None
    assert uc["value"]["lower_pence"] == 0  # disputed amount kept out of the lower bound


@per_pack
def test_unknown_student_exception_is_asked_not_assumed():
    body, provider = run("alex-exceptions-unanswered")
    # Both worlds are modelled, excluded (adverse) and excepted (favourable), in separate
    # simulations: a gate set on one household would default it to False on its neighbours.
    gated = [
        {("is_uc_eligible" in u) for k, u in benunits(r).items() if k.endswith("_unit")}
        for r in provider.requests
    ]
    assert sorted(gated, key=sorted) == [{False}, {True}]
    uc = next(a for a in body["data"]["actions"] if a["entitlement_id"] == "universal-credit")
    assert uc["eligibility"] == "unknown" and uc["likelihood"] == "possible"
    assert uc["value"]["lower_pence"] == 0 and uc["value"]["upper_pence"] > 0
    assert uc["base_scenario_first_year_value_pence"] is None
    reconciled = {r["entitlement_id"]: r["status"] for r in body["data"]["reconciliations"]}
    assert reconciled["universal-credit"] == "unresolved"
    assert "favour" in body["data"]["ranking"]["sensitivity_note"]


@per_pack
def test_mixed_signatures_never_share_a_situation():
    from integration.policyengine.household import batch_request

    request = profiles.request("alex-exceptions-unanswered", mode="live")
    with pytest.raises(ValueError):
        from decision.assessment import _context, _plan_scenarios, _unique_scenarios

        ctx = _context(request, deps())
        _plan_scenarios(ctx)
        batch_request(_unique_scenarios(ctx), "2026")


# Mixed household and sequencing


@per_pack
def test_mixed_household_discount_then_ctr_on_residual():
    body, provider = run("riley-mixed-household")
    (request,) = provider.requests
    bills = {home["council_tax"]["2026"] for home in households(request)}
    assert bills == {1400.0, 1050.0}  # gross, and residual after the 25% discount
    # The student flatmate is a separate, unassessed benefit unit.
    casey = [u for k, u in benunits(request).items() if k.endswith("_unit_casey")]
    assert casey and all(u["would_claim_uc"]["2026"] is False for u in casey)
    liability = body["data"]["council_tax_liability"]
    assert liability["route"] == "single_person_discount"
    assert liability["residual_before_ctr_annual_pence"] == 105_000
    assert liability["ctr_annual_pence"] is None  # withheld until CTR passes validation
    discount = liability["baseline_annual_pence"] - liability["residual_before_ctr_annual_pence"]
    assert discount == 35_000 <= liability["baseline_annual_pence"]


def test_region_selects_the_scottish_scheme():
    def ctr(name):
        path = DATA_DIR / "fixtures" / f"{name}.json"
        return json.loads(path.read_text())["outputs"]["council_tax_reduction"]["flat"]

    assert ctr("alex-uc-gate-maidstone-2026") == ctr("alex-uc-gate-only-2026")


# Existing awards and claims


@per_pack
def test_awarded_uc_is_never_recommended_again():
    def edit(facts):
        facts["benefit_awards"] = [{"entitlement_id": "universal-credit", "status": "awarded"}]

    request = profiles.request("jamie", mode="live")
    edit(request["facts"])
    body = assess(request, deps(Recording(make_provider("off"))))
    # PE is off: SCP is omitted, but UC is never re-recommended.
    assert "universal-credit" not in plan(body)


@per_pack
def test_pending_uc_is_not_reapplied_and_scp_stays_conditional():
    def edit(facts):
        facts["already_claimed_ids"] = ["universal-credit"]

    request = profiles.request("jamie", mode="live")
    edit(request["facts"])
    (calculation,) = plan_requests(request, deps())
    units = [u for k, u in benunits(calculation).items() if k.endswith("_unit")]
    assert all(u["would_claim_uc"]["2026"] for u in units)  # in the baseline, not a new action


# Provider failures


@per_pack
def test_null_model_output_is_an_adapter_error_and_independent_results_survive():
    body, provider = run("jamie", provider=NullOutputs(make_provider("fixture")))
    assert provider.requests
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]
    assert body["degraded"] is True
    assert body["data"]["omitted_entitlement_ids"] == [
        "council-tax-reduction",
        "scottish-child-payment",
        "universal-credit",
    ]
    assert plan(body)[0] == "council-tax-relief"
    assert body["data"]["model_version"] is None


@per_pack
def test_provider_off_with_nothing_independent_is_503():
    def edit(facts):
        facts["council_tax"] = {"existing_route": "single_person_discount"}
        facts["broadband"] = {"service_available": False}

    request = profiles.request("jamie", mode="live")
    edit(request["facts"])
    with pytest.raises(ApiError) as failure:
        assess(request, deps(Recording(make_provider("off"))))
    assert failure.value.status == 503


@per_pack
def test_invalid_mapping_is_rejected_before_dispatch():
    (calculation,) = plan_requests(profiles.request("jamie"), deps())
    bad = copy.deepcopy(calculation.situation)
    next(iter(bad["households"].values()))["region"] = {"2026": "ENGLAND"}
    provider = make_provider("fixture")
    with pytest.raises(AdapterError) as failure:
        provider.calculate(type(calculation)(bad, calculation.period, calculation.outputs))
    assert failure.value.kind is FailureKind.INVALID_REQUEST


@per_pack
def test_hosted_consent_does_not_enable_hosted_calculation():
    request = profiles.request("jamie", mode="live")
    request["consent_hosted_calculation"] = True
    body = assess(request, deps(Recording(make_provider("off"))))
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]


@per_pack
def test_financial_products_never_appear():
    for name in profiles.PROFILES:
        body, _ = run(name)
        assert not {"lifetime-isa", "help-to-save"} & set(plan(body))
        assert body["data"]["financial_information"] == []


@per_pack
def test_council_outside_coverage_assesses_nothing():
    body, provider = run("jamie", lambda facts: facts.update(council="OTHER"))
    data = body["data"]
    assert provider.requests == [] and data["actions"] == []
    assert data["omitted_entitlement_ids"] == sorted(data["omitted_entitlement_ids"])
    assert len(data["omitted_entitlement_ids"]) == 6
    assert data["headline"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}
    assert data["council_tax_liability"]["route"] == "unknown"
    assert body["degraded"] is True


@per_pack
def test_jamie_with_the_official_band_b_charge():
    from decision import wiring

    request = profiles.request("jamie-band-b-2026-27", mode="live")
    body = assess(request, wiring.dependencies(Recording(make_provider("fixture"))))
    assert assessment_errors(body) == [] and body["errors"] == []
    data = body["data"]
    assert plan(body) == ["universal-credit", "scottish-child-payment", "council-tax-relief"]
    assert data["council_tax_liability"] == {
        "baseline_annual_pence": 132_689,  # Scottish Government 2026-27, council tax only
        "route": "single_person_discount",
        "residual_before_ctr_annual_pence": 99_517,
        "ctr_annual_pence": None,
    }
    relief = data["actions"][2]
    assert relief["value"]["upper_pence"] == 132_689 - 99_517
    source_ids = {s["id"] for s in data["sources"]}
    assert "gov-scot-council-tax-by-band-2026-27" in source_ids
    assert body["degraded"] is True  # the band-charge snapshot is still pending review (#12)


@per_pack
def test_unvalidated_ctr_is_never_money():
    """The independent check failed for CTR: no response may carry a model CTR amount."""
    for name in profiles.PROFILES:
        body, _ = run(name)
        assert "council-tax-reduction" not in [
            a["entitlement_id"]
            for a in body["data"]["actions"]
            if a["value"]["lower_pence"] or a["value"]["upper_pence"]
        ]
        for r in body["data"]["reconciliations"]:
            if r["entitlement_id"] == "council-tax-reduction":
                assert r["adjusted_annual_pence"] in (None, 0)  # 0 only from a rule


@per_pack
def test_jamie_known_broadband_trade_off_has_a_concrete_difference():
    def edit(facts):
        facts["broadband"] = {"current_monthly_pence": 3_000, "exit_cost_pence": 0}

    body, provider = run("jamie", edit)
    data = body["data"]
    trade_off = next(
        t for t in data["trade_offs"] if t["entitlement_id"] == "broadband-social-tariff"
    )
    assert trade_off["reason"] == "prerequisite_slot"
    assert trade_off["versus_entitlement_ids"] == ["council-tax-relief"]
    difference = trade_off["base_difference_first_year_pence"]
    assert difference > 0
    names = {e: r.name for e, r in _pack().entitlements().items()}
    assert trade_off["explanation"] == (
        f"{names['broadband-social-tariff']} needs a prerequisite action first. Fitting both "
        f"would displace {names['council-tax-relief']}. The selected plan is estimated to be "
        f"worth £{difference // 100:,}.{difference % 100:02d} more in the first year."
    )
    assert len(provider.requests) == 1
    assert data["ranking"]["feasible_portfolio_count"] > 1


@per_pack
def test_all_student_alex_explains_zero_ctr_without_duplicating_an_omission():
    body, _ = run("alex-all-student-flat")
    data = body["data"]
    trade_off = next(
        t for t in data["trade_offs"] if t["entitlement_id"] == "council-tax-reduction"
    )
    assert trade_off["reason"] == "adds_nothing"
    assert "exemption" in trade_off["explanation"]
    assert trade_off["entitlement_id"] not in data["omitted_entitlement_ids"]
    # SPD and exemption are routes of the same relief action, never additive actions.
    assert data["council_tax_liability"]["route"] == "exempt"
    assert plan(body).count("council-tax-relief") == 1


@per_pack
@pytest.mark.parametrize(
    ("name", "edit"),
    [
        # Jamie lives alone (single person discount route) but is already exempt.
        (
            "jamie",
            lambda f: f.update(
                council_tax={**f.get("council_tax", {}), "existing_route": "exempt"}
            ),
        ),
        # The route is exempt but the CTR student gate is open, not failed.
        ("alex-exceptions-unanswered", None),
    ],
)
def test_zero_liability_ctr_is_explained_beyond_all_student_alex(name, edit):
    body, _ = run(name, edit, ZeroOutputs(make_provider("fixture")))
    data = body["data"]
    (trade_off,) = (t for t in data["trade_offs"] if t["entitlement_id"] == "council-tax-reduction")
    assert trade_off["reason"] == "adds_nothing"
    assert trade_off["explanation"] == (
        f"{_pack().entitlements()['council-tax-reduction'].name} adds no estimated saving "
        "because the exemption leaves no council tax payable."
    )
    assert "council-tax-reduction" not in data["omitted_entitlement_ids"] + plan(body)
    assert data["council_tax_liability"]["ctr_annual_pence"] == 0


@per_pack
def test_trade_offs_are_ordered_with_unknown_differences_last():
    def edit(facts):
        facts["broadband"] = {"current_monthly_pence": 3_000, "exit_cost_pence": 0}

    body, _ = run("jamie", edit)
    rows = body["data"]["trade_offs"]
    assert [t["entitlement_id"] for t in rows] == [
        "broadband-social-tariff",
        "council-tax-reduction",
    ]
    assert rows[0]["base_difference_first_year_pence"] is not None
    assert rows[1]["base_difference_first_year_pence"] is None
    assert body == run("jamie", edit)[0]


@per_pack
@pytest.mark.parametrize("name", sorted(profiles.PROFILES))
def test_portfolio_valuations_stay_within_the_bound_for_the_current_pack(name, monkeypatch):
    counts = []

    def counted_select(candidates, satisfied, value, max_actions=portfolio.MAX_ACTIONS):
        candidates = list(candidates)
        calls = set()

        def counted(actions, scenario):
            calls.add((actions, scenario))
            return value(actions, scenario)

        selection = portfolio.select(candidates, satisfied, counted, max_actions)
        counts.append((len(calls), portfolio.valuation_bound(len(candidates), max_actions)))
        return selection

    monkeypatch.setattr(assessment, "select", counted_select)
    run(name)
    assert counts and all(calls <= bound for calls, bound in counts)
    # Six actions and three slots: at most 162 in-memory valuations per selection.
    assert all(bound <= portfolio.valuation_bound(6) for _, bound in counts)
