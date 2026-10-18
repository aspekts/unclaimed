"""Assessment orchestration: gates -> liability -> one batched PE run -> portfolio -> response.

Order follows docs/decision-engine.md#evaluation-pipeline:

1. Student UC/CTR gates and the council-tax liability route are decided before PE runs.
   A confirmed exclusion sends is_uc_eligible=false and switches CTR take-up off with no
   CTR output requested (PE 2.135.3 has no CTR eligibility input). Claim flags never
   override a gate.
2. Exemption or the single person discount is applied first; only the residual liability
   is sent to PE as `council_tax`, so CTR is calculated on what is actually payable.
3. Every combination of PE-relevant actions, in each "world" (unknown facts resolved
   against or for the household), is one scenario household in a batched request. Scenarios
   are batched only with others that set the same inputs, so at most two requests are sent.
   The batches share one time budget (integration.policyengine.deadline): a model that
   overruns it fails like any other adapter error.
4. `decision.portfolio` values every feasible subset of at most three actions jointly from
   those scenarios and selects the plan. Amounts are converted to first-year values with
   the rule pack's waiting times (ADR 0009); expected values stay null.

A gate that is unknown because its rule is not in effect on the assessment date (ADR 0010)
is not an open question: no answer resolves it, so it is never resolved for the household,
even in the high bound. Its action is listed as unknown with no amount, and so is any
action whose every prerequisite is in that state. An unanswered gate keeps ADR 0009's
treatment. Each entitlement has at most one reconciliation; a zero by rule (an exclusion or
an exemption) wins over an unresolved amount.

Nothing here logs or stores household facts.
"""

from __future__ import annotations

import copy
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date
from functools import cache, partial
from itertools import combinations
from typing import Any

from decision import contract, evidence, trade_offs
from decision.envelope import ApiError, Code, envelope, error
from decision.household import AWARDED, PENDING, Household
from decision.portfolio import Alternative, Candidate, Scenario, Selection, Valuation, select
from decision.rules.types import EntitlementRule, Evaluation, LiabilityRoute, OwnRuleValue, RulePack
from integration.manifest import Source, public_source
from integration.policyengine import AdapterError, CalculationProvider, CalculationRequest
from integration.policyengine.deadline import Budget, call_within
from integration.policyengine.household import (
    PersonInput,
    ScenarioInput,
    ScenarioOutcome,
    batch_groups,
    batch_outcomes,
    batch_request,
)
from integration.policyengine.providers import load_manifest
from integration.sources.types import BandBillSnapshot, OfferCatalogue, SourceError

UC = "universal-credit"
SCP = "scottish-child-payment"
CTR = "council-tax-reduction"
RELIEF = "council-tax-relief"
BROADBAND = "broadband-social-tariff"
BUS = "young-persons-free-bus"
CORE = (UC, SCP, CTR, RELIEF, BROADBAND, BUS)
PE_IDS = frozenset({UC, SCP, CTR})
SCENARIO_INPUT_IDS = PE_IDS | {RELIEF}  # actions that change the PE household
# Model outputs that failed the independent validation check (docs/validation/
# ctr-independent-check.md): requested for the reconciliation record, never used as money.
UNVALIDATED_OUTPUTS = frozenset({CTR})
UNVALIDATED_CTR_REASON = (
    "An independent check against the Council Tax Reduction (Scotland) Regulations 2021 found "
    "the model omits the child applicable amount and earnings disregards and counts Child "
    "Benefit as income, so its CTR is withheld. Check with Glasgow City Council."
)
PERIOD = "2026"
WEEKS = 52
EVIDENCE = {"certain": 3, "likely": 2, "possible": 1}
WAIT_INDEX = {"high": 0, "base": 1, "low": 2}  # shortest, typical, longest
ADVERSE, FAVOURABLE = "adverse", "favourable"
# Question decision impacts, highest first: the order questions are asked in (ADR 0013).
IMPACT_ORDER = ("changes_plan", "changes_amount", "completes_evidence")

RANKING_ASSUMPTIONS = (
    "No calibrated award probabilities exist, so expected values are null and the base "
    "scenario orders the plan provisionally.",
    "First-year amounts use the model's 2026 annual rates as a proxy for the next 12 months, "
    "less the waiting time before the first payment or bill change.",
    "The lower bound resolves unknown facts against you and uses the longest waits; the "
    "upper bound resolves them in your favour and uses the shortest.",
)
UNVALUED_NOTE = (
    "No amount is given because a rule this depends on cannot be applied on the assessment date."
)
# A zero by rule settles an amount; an unresolved row only says it is open.
RECONCILIATION_PRECEDENCE = {"unresolved": 0, "overridden": 1}
EFFORT_NOTE = (
    "Effort estimates only break exact value ties; doubling or halving them does not change "
    "the value ordering."
)


@dataclass(frozen=True)
class Dependencies:
    provider: CalculationProvider
    rules: RulePack
    band_bills: BandBillSnapshot
    offers: OfferCatalogue
    budget: Budget = field(default_factory=Budget.from_env)


@cache
def pe_source() -> Source:
    return public_source(load_manifest()["source"])


@cache
def _template() -> dict[str, Any]:
    example = contract.response_example("/v1/assessments", "post", 200, "jamie_design_only")
    return copy.deepcopy(example["data"])


# Context: everything decided before any calculation


@dataclass
class _Context:
    household: Household
    rules: RulePack
    on: date
    entitlements: dict[str, EntitlementRule]
    evaluations: dict[str, Evaluation] = field(default_factory=dict)
    own: dict[str, OwnRuleValue] = field(default_factory=dict)
    candidates: dict[str, Candidate] = field(default_factory=dict)
    awarded: set[str] = field(default_factory=set)
    in_baseline: set[str] = field(default_factory=set)  # awarded, pending or already claimed
    settled: set[str] = field(default_factory=set)  # no gate answer can change these
    disputed: set[str] = field(default_factory=set)  # amounts withheld below the upper bound
    disabled: set[str] = field(default_factory=set)  # gating rule not in effect on the day
    # Never valued in any scenario: disabled, an undetermined liability route, or every
    # prerequisite in this set.
    unvalued: set[str] = field(default_factory=set)
    gross_pence: int | None = None
    existing_route: str = "none"
    route: LiabilityRoute | None = None
    uc_gate: Evaluation | None = None
    ctr_gate: Evaluation | None = None
    worlds: tuple[str, ...] = (ADVERSE,)
    sources: dict[str, Source] = field(default_factory=dict)
    assumptions: list[str] = field(default_factory=list)
    reconciliations: list[dict[str, Any]] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    omitted: set[str] = field(default_factory=set)
    # Excluded before selection because an exemption leaves nothing payable.
    nothing_payable: set[str] = field(default_factory=set)
    scenarios: dict[tuple[str, frozenset[str]], ScenarioInput] = field(default_factory=dict)
    outcomes: dict[ScenarioInput, ScenarioOutcome] = field(default_factory=dict)
    model_version: str | None = None
    model_failed: bool = False

    def add_sources(self, sources: Iterable[Source]) -> None:
        for source in sources:
            self.sources.setdefault(source["id"], source)

    def world(self, scenario: Scenario) -> str:
        return self.worlds[-1] if scenario == "high" else self.worlds[0]


def _context(request: dict[str, Any], deps: Dependencies) -> _Context:
    household = Household(request["facts"])
    day = date.fromisoformat(request["assessment_date"])
    rules = deps.rules.on(day)  # rules not in effect on the day yield unknown
    ctx = _Context(
        household=household,
        rules=rules,
        on=day,
        entitlements=dict(rules.entitlements()),
    )
    ctx.add_sources(rules.sources())
    _existing(ctx)
    _baseline_bill(ctx, deps.band_bills)
    gates = rules.student_gates(household)
    ctx.uc_gate, ctx.ctr_gate = gates.uc, gates.ctr
    ctx.route = rules.liability_route(household)
    if gates.student_income_unmodelled:
        ctx.disputed |= {UC, CTR}
    _candidates(ctx, deps.offers)
    # Only open questions get a favourable world: a disabled rule is not resolved for you.
    if any(
        ctx.evaluations[e].status == "unknown" and e not in ctx.unvalued for e in (UC, CTR, RELIEF)
    ):
        ctx.worlds = (ADVERSE, FAVOURABLE)
    return ctx


def _not_in_effect(rules: RulePack, evaluation: Evaluation, day: date) -> bool:
    """An unknown that comes from a rule outside its effective dates (ADR 0010).

    The pack reports a disabled rule only as `unknown`, which predicates also return for
    unanswered facts (sometimes with no `missing` question IDs, e.g. an unknown student
    status), so neither status nor `missing` tells them apart. The rule's public definition
    (`RulePack.public_rule`, the OpenAPI `Rule`) carries its effective dates, so the dates
    decide: an expired or undated rule is disabled for numbers.
    """
    if evaluation.status != "unknown":
        return False
    for rule_id in evaluation.rule_ids:
        rule = rules.public_rule(rule_id) or {}
        start, end = rule.get("effective_from"), rule.get("effective_to")
        if not (start and end and date.fromisoformat(start) <= day <= date.fromisoformat(end)):
            return True
    return False


def _route_undetermined(route: LiabilityRoute) -> bool:
    """An unknown route whose bracket is one point is no bracket: nothing bounds it.

    Predicates bracket an unanswered route as adverse != favourable. A pack that disables
    the route reports unknown with both set to "none", which must not read as "no discount".
    """
    return route.evaluation.status not in ("pass", "fail") and route.adverse == route.favourable


def _existing(ctx: _Context) -> None:
    household = ctx.household
    for entitlement in CORE:
        status = household.award_status(entitlement)
        if status == AWARDED:
            ctx.awarded.add(entitlement)
        # A claimed ID without an award record is in progress: never re-recommended,
        # never treated as awarded.
        if status in {AWARDED, PENDING} or entitlement in household.claimed_ids:
            ctx.in_baseline.add(entitlement)
    council_tax = household.council_tax
    if council_tax.get("current_ctr_annual_pence"):
        ctx.awarded.add(CTR)
        ctx.in_baseline.add(CTR)
    route = council_tax.get("existing_route")
    if route in {"exempt", "single_person_discount"}:
        ctx.existing_route = route
        ctx.in_baseline.add(RELIEF)
        ctx.awarded.add(RELIEF)
    elif route is None and household.council_tax_gross_pence is not None:
        ctx.assumptions.append("Assumes no discount is applied to your council tax bill yet.")


def _baseline_bill(ctx: _Context, band_bills: BandBillSnapshot) -> None:
    """Use the explicit gross bill first, otherwise the dated band snapshot (ADR 0014)."""
    household = ctx.household
    supplied = household.council_tax_gross_pence
    if supplied is not None:
        ctx.gross_pence = supplied
        return
    band = household.answer("council-tax-band")
    bill = None
    if band is not None and household.council == "GLASGOW_CITY":
        try:
            bill = band_bills.lookup(household.council, band, ctx.on)
        except SourceError:
            ctx.errors.append(error(Code.SOURCE_UNAVAILABLE))
    if bill is not None:
        ctx.add_sources([bill.source])
        ctx.gross_pence = bill.council_tax_pence
    else:
        ctx.gross_pence = supplied
    if ctx.gross_pence is None:
        ctx.assumptions.append("Your council tax bill is unknown, so bill savings are not valued.")


def _candidates(ctx: _Context, offers: OfferCatalogue) -> None:
    household, rules = ctx.household, ctx.rules
    route = ctx.route
    ctx.evaluations = {
        UC: ctx.uc_gate,
        CTR: ctx.ctr_gate,
        SCP: rules.scp_child(household),
        RELIEF: route.evaluation,
    }
    try:
        available = offers.offers(ctx.on)
    except SourceError:
        ctx.errors.append(error(Code.SOURCE_UNAVAILABLE))
        available = ()
    ctx.own = {BUS: rules.bus_travel(household), BROADBAND: rules.broadband(household, available)}
    for entitlement, value in ctx.own.items():
        ctx.evaluations[entitlement] = value.evaluation
        if value.annual_value_pence is not None:
            ctx.add_sources(o.source for o in available if o.source["id"] in value.source_ids)
    _unvalued(ctx)
    excluded: set[str] = set()
    for entitlement in CORE:
        if ctx.evaluations[entitlement].status == "fail" and entitlement not in ctx.awarded:
            excluded.add(entitlement)
    _gate_reconciliations(ctx, excluded)
    determined = not _route_undetermined(route)
    if determined and route.adverse == route.favourable == "none":
        excluded.add(RELIEF)  # no discount route exists for this household
    exempt = (determined and route.adverse == route.favourable == "exempt") or (
        ctx.existing_route == "exempt"
    )
    if exempt or household.not_liable:
        # Liability is zero whatever an open CTR gate says, so this replaces its unresolved
        # row. A gate exclusion already records the same zero and is kept.
        if CTR not in excluded:
            _reconcile(
                ctx,
                _reconciliation(
                    CTR,
                    None,
                    0,
                    "overridden",
                    "Liability is zero after the exemption, so no reduction applies."
                    if exempt
                    else "The household is not liable for council tax, so no reduction applies.",
                    route.evaluation.rule_ids,
                ),
            )
        excluded.add(CTR)
        ctx.nothing_payable.add(CTR)
    for entitlement in CORE:
        if entitlement in excluded or entitlement in ctx.in_baseline:
            continue
        rule = ctx.entitlements[entitlement]
        ctx.candidates[entitlement] = Candidate(
            id=entitlement,
            prerequisite_ids=rule.prerequisite_ids,
            exclusive_group=rule.exclusive_group,
            evidence=EVIDENCE[_likelihood(ctx, entitlement)],
            effort_lower=rule.effort_minutes[0],
        )
    if household.council != "GLASGOW_CITY":
        ctx.omitted |= set(CORE)
        ctx.candidates.clear()
        ctx.assumptions.append("Only Glasgow City is covered, so no entitlements were assessed.")
    # No gate answer can change an excluded, awarded or unassessed entitlement, so its gate's
    # questions are not asked for it. The gate itself is kept as evaluated. A claimed or
    # pending award is not settled: an open gate still brackets its modelled amount.
    ctx.settled = excluded | ctx.awarded
    if household.council != "GLASGOW_CITY":
        ctx.settled |= set(CORE)


def _gate_reconciliations(ctx: _Context, excluded: set[str]) -> None:
    for entitlement, gate, how in (
        (UC, ctx.uc_gate, "UC was excluded before calculation (is_uc_eligible=false)."),
        (
            CTR,
            ctx.ctr_gate,
            "CTR was not requested from the model; the exclusion is enforced in the input plan.",
        ),
    ):
        if entitlement in excluded:
            _reconcile(
                ctx,
                _reconciliation(
                    entitlement, None, 0, "overridden", f"{gate.reason} {how}", gate.rule_ids
                ),
            )
        elif gate.status == "unknown":
            if entitlement in ctx.disabled:
                reason = f"{gate.reason} No amount is given while the rule is not in effect."
            else:
                reason = f"{gate.reason} The amount stays unresolved until the gate is answered."
            _reconcile(
                ctx, _reconciliation(entitlement, None, None, "unresolved", reason, gate.rule_ids)
            )


def _unvalued(ctx: _Context) -> None:
    """Actions that get no amount in any scenario, however unknown facts resolve."""
    ctx.disabled = {
        e
        for e, evaluation in ctx.evaluations.items()
        if _not_in_effect(ctx.rules, evaluation, ctx.on)
    }
    ctx.unvalued = set(ctx.disabled)
    if _route_undetermined(ctx.route):
        # CTR reduces the residual bill, which is unknown when the route is.
        ctx.unvalued |= {RELIEF, CTR}
    grew = True
    while grew:  # prerequisites are "any one of", so all of them must be unvalued
        grew = False
        for entitlement, rule in ctx.entitlements.items():
            prerequisites = set(rule.prerequisite_ids)
            if (
                entitlement not in ctx.unvalued
                and prerequisites
                and prerequisites <= ctx.unvalued
                and not prerequisites & ctx.awarded
            ):
                ctx.unvalued.add(entitlement)
                grew = True


def _reconcile(ctx: _Context, row: dict[str, Any]) -> None:
    """Keep at most one reconciliation per entitlement.

    A zero by rule (overridden) replaces an unresolved row: the amount is settled. Rows of
    the same status merge their reasons and rule IDs, keeping the first model figure.
    """
    existing = next(
        (r for r in ctx.reconciliations if r["entitlement_id"] == row["entitlement_id"]), None
    )
    if existing is None:
        ctx.reconciliations.append(row)
        return
    rank = RECONCILIATION_PRECEDENCE
    if rank[row["status"]] > rank[existing["status"]]:
        existing.update(row)
    elif rank[row["status"]] == rank[existing["status"]]:
        if existing["model_annual_pence"] is None:
            existing["model_annual_pence"] = row["model_annual_pence"]
        if row["reason"] not in existing["reason"]:
            existing["reason"] = f"{existing['reason']} {row['reason']}"
        existing["rule_ids"] = list(dict.fromkeys(existing["rule_ids"] + row["rule_ids"]))


def _reconciliation(entitlement, model, adjusted, status, reason, rule_ids) -> dict[str, Any]:
    return {
        "entitlement_id": entitlement,
        "model_annual_pence": model,
        "adjusted_annual_pence": adjusted,
        "status": status,
        "reason": reason,
        "rule_ids": list(rule_ids),
    }


# Scenario households for PE


def _scenario(ctx: _Context, world: str, actions: frozenset[str]) -> ScenarioInput:
    household = ctx.household
    favourable = world == FAVOURABLE
    on = ctx.in_baseline | actions

    def allowed(entitlement: str, gate: Evaluation) -> bool:
        if entitlement in ctx.awarded:
            return True
        if entitlement in ctx.disabled:
            return False  # not modelled in any world: no amount is shown for it
        return gate.status == "pass" or (gate.status == "unknown" and favourable)

    uc_ok, ctr_ok = allowed(UC, ctx.uc_gate), allowed(CTR, ctx.ctr_gate)
    residual = _residual(ctx, world, actions)
    return ScenarioInput(
        people=tuple(
            PersonInput(p.id, p.age, p.employment_income_pence, p.relationship != "other")
            for p in household.people
        ),
        rent_annual_pence=household.rent_annual_pence,
        savings_pence=household.capital_pence,
        council_tax_band=household.answer("council-tax-band"),
        council_tax_pence=residual,
        claim_uc=uc_ok and UC in on,
        uc_excluded=not uc_ok and UC not in ctx.disabled,  # not claimed, not ruled out
        claim_scp=SCP in on and SCP not in ctx.omitted,
        claim_ctr=ctr_ok and CTR in on and bool(residual),
    )


def _route_for(ctx: _Context, world: str, actions: frozenset[str]) -> str:
    if RELIEF not in actions or RELIEF in ctx.unvalued:
        return ctx.existing_route
    return ctx.route.favourable if world == FAVOURABLE else ctx.route.adverse


def _residual(ctx: _Context, world: str, actions: frozenset[str]) -> int | None:
    if ctx.gross_pence is None:
        return None
    discount = ctx.route.discount(_route_for(ctx, world, actions))
    return ctx.gross_pence - ctx.gross_pence * discount.numerator // discount.denominator


def _plan_scenarios(ctx: _Context) -> None:
    relevant = sorted(SCENARIO_INPUT_IDS & set(ctx.candidates))
    for world in ctx.worlds:
        for size in range(len(relevant) + 1):
            for combo in combinations(relevant, size):
                actions = frozenset(combo)
                ctx.scenarios[(world, actions)] = _scenario(ctx, world, actions)


def _needs_model(ctx: _Context) -> bool:
    valued = PE_IDS & set(ctx.candidates) - ctx.unvalued
    return bool(valued or (PE_IDS & ctx.in_baseline))


def _unique_scenarios(ctx: _Context) -> list[ScenarioInput]:
    return list(dict.fromkeys(ctx.scenarios.values()))


def _batches(ctx: _Context) -> list[tuple[list[ScenarioInput], CalculationRequest]]:
    """One request per input signature: at most two (gated and ungated UC)."""
    return [(group, batch_request(group, PERIOD)) for group in batch_groups(_unique_scenarios(ctx))]


def plan_requests(request: dict[str, Any], deps: Dependencies) -> list[CalculationRequest]:
    """The batched PE requests an assessment would send (fixture recording uses them)."""
    ctx = _context(request, deps)
    _plan_scenarios(ctx)
    if not ctx.candidates or not _needs_model(ctx):
        return []
    return [calculation for _, calculation in _batches(ctx)]


def _calculate(ctx: _Context, deps: Dependencies, started: float) -> None:
    _plan_scenarios(ctx)
    if not ctx.candidates or not _needs_model(ctx):
        return
    outcomes: dict[ScenarioInput, ScenarioOutcome] = {}
    deadline = deps.budget.calculation_deadline(started)
    try:
        for group, calculation in _batches(ctx):
            result = call_within(partial(deps.provider.calculate, calculation), deadline)
            outcomes |= zip(group, batch_outcomes(calculation, result, len(group)), strict=True)
    except AdapterError:
        # Redacted: the kind and issues stay internal. Independent results survive.
        ctx.errors.append(error(Code.ADAPTER_ERROR))
        ctx.model_failed = True
        ctx.omitted |= PE_IDS
        for entitlement in PE_IDS:
            ctx.candidates.pop(entitlement, None)
        ctx.scenarios = {
            (w, a - PE_IDS): replace(s, claim_uc=False, claim_scp=False, claim_ctr=False)
            for (w, a), s in ctx.scenarios.items()
        }
        return
    ctx.model_version = result.model_version
    ctx.add_sources([pe_source()])
    ctx.outcomes = outcomes
    _award_reconciliations(ctx)
    _unvalidated_reconciliations(ctx)


_NO_OUTCOME = ScenarioOutcome(0, 0, 0, None)


def _outcome(ctx: _Context, world: str, actions: frozenset[str]) -> ScenarioOutcome:
    return ctx.outcomes.get(ctx.scenarios[(world, actions)], _NO_OUTCOME)


def _unvalidated_reconciliations(ctx: _Context) -> None:
    """Show the withheld model CTR beside the reason, never as an adjusted amount."""
    if CTR not in UNVALIDATED_OUTPUTS or CTR not in ctx.candidates:
        return
    key = (ADVERSE, frozenset({CTR}))
    scenario = ctx.scenarios.get(key)
    # A scenario that does not claim CTR (an open gate is resolved against you) has no
    # model figure to show.
    model = ctx.outcomes.get(scenario) if scenario and scenario.claim_ctr else None
    _reconcile(
        ctx,
        _reconciliation(
            CTR,
            None if model is None else model.council_tax_reduction_pence,
            None,
            "unresolved",
            UNVALIDATED_CTR_REASON,
            ctx.entitlements[CTR].rule_ids,
        ),
    )


def _award_reconciliations(ctx: _Context) -> None:
    """A reported award amount that differs from the model is shown, never averaged."""
    baseline = _outcome(ctx, ADVERSE, frozenset())
    reported = {
        UC: [a.get("current_annual_pence") for a in ctx.household.awards_for(UC)],
        SCP: [a.get("current_annual_pence") for a in ctx.household.awards_for(SCP)],
    }
    model = {UC: baseline.universal_credit_pence, SCP: baseline.scottish_child_payment_pence}
    for entitlement, amounts in reported.items():
        known = entitlement in ctx.awarded and amounts and None not in amounts
        if known and sum(amounts) != model[entitlement]:
            _reconcile(
                ctx,
                _reconciliation(
                    entitlement,
                    model[entitlement],
                    None,
                    "unresolved",
                    "Your reported award differs from the model estimate; neither is changed.",
                    ctx.entitlements[entitlement].rule_ids,
                ),
            )


# Valuation


def _wait(ctx: _Context, entitlement: str, actions: frozenset[str], scenario: Scenario) -> int:
    rule = ctx.entitlements[entitlement]
    upstream = [_wait(ctx, p, actions, scenario) for p in rule.prerequisite_ids if p in actions]
    return rule.waiting_weeks[WAIT_INDEX[scenario]] + max(upstream, default=0)


def _first_year(pence: int, weeks: int) -> int:
    return pence * max(0, WEEKS - weeks) // WEEKS


def _contributions(ctx: _Context, actions: frozenset[str], scenario: Scenario):
    world = ctx.world(scenario)
    scenario_ids = actions & SCENARIO_INPUT_IDS
    now, before = _outcome(ctx, world, scenario_ids), _outcome(ctx, world, frozenset())
    unknown: set[str] = set()
    parts: dict[str, int] = {}

    def timed(entitlement: str, delta: int) -> int:
        return (
            _first_year(delta, _wait(ctx, entitlement, actions, scenario))
            if entitlement in actions
            else delta
        )

    parts[UC] = timed(UC, now.universal_credit_pence - before.universal_credit_pence)
    parts[SCP] = timed(SCP, now.scottish_child_payment_pence - before.scottish_child_payment_pence)
    residual = ctx.scenarios[(world, scenario_ids)].council_tax_pence
    residual_before = ctx.scenarios[(world, frozenset())].council_tax_pence
    if residual is None:
        unknown |= actions & {RELIEF, CTR}
    else:
        ctr, ctr_before = (
            now.council_tax_reduction_pence or 0,
            before.council_tax_reduction_pence or 0,
        )
        if CTR in UNVALIDATED_OUTPUTS:
            ctr = ctr_before = 0  # the reduction stays unvalued, never a model figure
            unknown |= actions & {CTR}
        relief = timed(RELIEF, residual_before - residual)
        reduction = timed(CTR, ctr - ctr_before)
        # Combined relief never exceeds what was payable before this plan.
        payable = residual_before - ctr_before
        bill = min(relief + reduction, payable)
        parts[RELIEF], parts[CTR] = relief, bill - relief
    for entitlement in (BUS, BROADBAND):
        if entitlement in actions:
            value = ctx.own[entitlement]
            if value.annual_value_pence is None:
                unknown.add(entitlement)
            else:
                annual = _first_year(
                    value.annual_value_pence, _wait(ctx, entitlement, actions, scenario)
                )
                parts[entitlement] = annual - value.one_off_cost_pence
    for entitlement in actions:
        if entitlement in ctx.unvalued:
            # Not even the high bound: a missing legal basis is not resolved for you.
            unknown.add(entitlement)
            parts[entitlement] = 0
            continue
        gate = ctx.evaluations[entitlement]
        if world == ADVERSE and gate.status == "unknown":
            unknown.add(entitlement)
        if entitlement in ctx.disputed and scenario != "high":
            unknown.add(entitlement)
            parts[entitlement] = 0
    if RELIEF in actions and _route_for(ctx, world, actions) == ctx.existing_route:
        unknown.add(RELIEF)
    return parts, unknown


def _value(ctx: _Context):
    def value(actions: frozenset[str], scenario: Scenario) -> Valuation:
        parts, unknown = _contributions(ctx, actions, scenario)
        return Valuation(sum(parts.values()), frozenset(unknown))

    return value


# Response


def _likelihood(ctx: _Context, entitlement: str) -> str:
    label = ctx.entitlements[entitlement].likelihood
    eligibility = _eligibility(ctx, entitlement)
    if eligibility == "unknown":
        return "possible"
    if eligibility == "conditional" and label == "certain":
        return "likely"
    return label


def _eligibility(ctx: _Context, entitlement: str) -> str:
    if ctx.evaluations[entitlement].status == "unknown":
        return "unknown"
    rule = ctx.entitlements[entitlement]
    if rule.prerequisite_ids and not set(rule.prerequisite_ids) & ctx.awarded:
        return "conditional"
    if entitlement in ctx.disputed or rule.method == "curated":
        return "conditional"
    return "eligible"


def _range(lower: int | None, upper: int | None, basis: str) -> dict[str, Any]:
    if lower is None and upper is None:
        return {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}
    return {"lower_pence": lower, "upper_pence": upper, "value_basis": basis}


def _nonnegative(value: int | None) -> int | None:
    return value if value is not None and value >= 0 else None


def _action(ctx: _Context, selection: Selection, entitlement: str, rank: int) -> dict[str, Any]:
    rule = ctx.entitlements[entitlement]
    marginal = selection.marginals[entitlement]
    unknown_in = {s for s, v in selection.totals.items() if entitlement in v.unknown}
    own = ctx.own.get(entitlement)
    assumptions = list(rule.assumptions) + list(own.assumptions if own else ())
    if "high" in unknown_in:
        value = _range(None, None, rule.value_basis)
    else:
        low = 0 if "low" in unknown_in else marginal["low"]
        lower, upper = sorted((low, marginal["high"]))
        if lower < 0:
            assumptions.append(
                "Claiming this can reduce other support; the plan total accounts for it."
            )
        value = _range(_nonnegative(lower), _nonnegative(upper), rule.value_basis)
    base = None if "base" in unknown_in else _nonnegative(marginal["base"])
    earlier = selection.plan[: rank - 1]
    prerequisites = [
        p for p in rule.prerequisite_ids if p in ctx.awarded or p in ctx.in_baseline or p in earlier
    ]
    for prerequisite in prerequisites:
        if prerequisite not in ctx.awarded:
            name = ctx.entitlements[prerequisite].name
            assumptions.append(f"Counted only if {name} is awarded first.")
    if entitlement in ctx.disputed:
        assumptions.append("Student income is not in the model, so the amount is unresolved.")
    if ctx.evaluations[entitlement].status == "unknown":
        assumptions.append(ctx.evaluations[entitlement].reason)
    if entitlement in ctx.unvalued:
        assumptions.append(UNVALUED_NOTE)
    if rule.method == "policyengine":
        assumptions.append("Model estimate at 2026 rates, not an award decision.")
    source_ids = list(rule.source_ids) + list(own.source_ids if own else ())
    if rule.method == "policyengine" or entitlement == CTR:
        source_ids.append(pe_source()["id"])
    return {
        "entitlement_id": entitlement,
        "rank": rank,
        "eligibility": _eligibility(ctx, entitlement),
        "value": value,
        "likelihood": _likelihood(ctx, entitlement),
        "rule_ids": list(rule.rule_ids),
        "source_ids": list(dict.fromkeys(s for s in source_ids if s in ctx.sources)),
        "prerequisite_ids": prerequisites,
        "apply_url": rule.apply_url,
        "expected_first_year_value_pence": None,
        "base_scenario_first_year_value_pence": base,
        "effort_minutes_range": {
            "lower": rule.effort_minutes[0],
            "upper": rule.effort_minutes[1],
            "basis": rule.effort_basis,
        },
        "exclusive_group": rule.exclusive_group,
        "assumptions": list(dict.fromkeys(assumptions)),
        "ongoing_obligations": list(rule.ongoing_obligations),
        "waiting_time_note": rule.waiting_time_note,
        "risks": list(rule.risks),
    }


def _liability(ctx: _Context, selection: Selection | None) -> dict[str, Any]:
    plan = frozenset(selection.plan) if selection else frozenset()
    world = ctx.worlds[0]
    # A recorded exemption leaves nothing payable whatever the route rule says, so its
    # residual stays known when the route cannot be decided. A recorded single person
    # discount does not: its fraction is the route rule's data.
    recorded_exempt = ctx.existing_route == "exempt"
    undetermined = ctx.route is None or (RELIEF in ctx.unvalued and not recorded_exempt)
    if (
        undetermined
        or ctx.household.council != "GLASGOW_CITY"
        or RELIEF in plan
        and ctx.route.adverse != ctx.route.favourable
    ):
        route = "unknown"
    else:
        route = _route_for(ctx, world, plan)
    # With no route, the full bill is not a confident residual.
    if undetermined:
        residual = None
    elif RELIEF in ctx.unvalued:  # a recorded exemption under an undecidable route
        residual = None if ctx.gross_pence is None else 0
    else:
        residual = _residual(ctx, world, plan & SCENARIO_INPUT_IDS)
    ctr: int | None = None
    if residual is not None:
        if CTR in ctx.omitted:
            ctr = None
        elif residual == 0 or (
            ctx.ctr_gate and ctx.ctr_gate.status == "fail" and CTR not in ctx.awarded
        ):
            ctr = 0
        elif CTR in UNVALIDATED_OUTPUTS:
            ctr = None  # withheld: see UNVALIDATED_CTR_REASON
        elif ctx.outcomes:
            # CTR this plan would leave on the residual bill, if claimed.
            actions = (plan & SCENARIO_INPUT_IDS) | ({CTR} & set(ctx.candidates))
            key = (world, frozenset(actions))
            if key in ctx.scenarios and ctx.scenarios[key].claim_ctr:
                ctr = ctx.outcomes[ctx.scenarios[key]].council_tax_reduction_pence
            elif CTR in ctx.in_baseline:
                ctr = _outcome(ctx, world, plan & SCENARIO_INPUT_IDS).council_tax_reduction_pence
    return {
        "baseline_annual_pence": ctx.gross_pence,
        "route": route,
        "residual_before_ctr_annual_pence": residual,
        "ctr_annual_pence": ctr,
    }


def _sensitivity(ctx: _Context, selection: Selection, value) -> str:
    if len(ctx.worlds) == 1:
        return EFFORT_NOTE

    def favourable(actions: frozenset[str], scenario: Scenario) -> Valuation:
        return value(actions, "high" if scenario == "base" else scenario)

    alternative = select(ctx.candidates.values(), frozenset(ctx.in_baseline), favourable)
    if alternative.plan == selection.plan:
        return f"Answering the open questions would not change this plan. {EFFORT_NOTE}"
    names = ", ".join(ctx.entitlements[e].name for e in alternative.plan)
    return (
        f"If the unanswered eligibility questions resolve in your favour, the plan would be: "
        f"{names}. Answer them to settle the order. {EFFORT_NOTE}"
    )


def assess(request: dict[str, Any], deps: Dependencies) -> dict[str, Any]:
    started = time.monotonic()
    # Local import: questions uses the pre-calculation context to replay relevance.
    from decision.questions import settle

    dialogue = settle(request, deps)
    ctx = _context(dialogue.request, deps)
    if dialogue.stale:
        ctx.assumptions.append(
            "Some follow-up answers no longer apply to your current household facts and "
            "answers, so they were ignored."
        )
    _calculate(ctx, deps, started)
    value = _value(ctx)
    selection = None
    actions: list[dict[str, Any]] = []
    if ctx.candidates:
        selection = select(ctx.candidates.values(), frozenset(ctx.in_baseline), value)
        actions = [_action(ctx, selection, e, i) for i, e in enumerate(selection.plan, start=1)]
        # Disabled rules remain omissions; other losing candidates get a trade-off.
        unlisted = (ctx.unvalued & set(ctx.candidates)) - set(selection.plan)
        if unlisted:
            ctx.omitted |= unlisted
            ctx.assumptions.append(
                "Some entitlements cannot be assessed on the assessment date because a rule "
                "they depend on is not in effect, so they are omitted."
            )
    if ctx.model_failed and not ctx.candidates:
        # No independent result survived the provider failure.
        raise ApiError(503, Code.UNAVAILABLE)
    headline = _headline(ctx, selection)
    assumptions = list(RANKING_ASSUMPTIONS) + ctx.assumptions
    if selection and any(selection.totals["high"].unknown):
        assumptions.append("Actions with an unknown value are listed but not counted in the total.")
    sources = list(ctx.sources.values())
    data = {
        **_template(),
        "headline": headline,
        "actions": actions,
        "trade_offs": _trade_offs(ctx, selection) if selection else [],
        "sources": sources,
        "reconciliations": ctx.reconciliations,
        "earnings_scenarios": [],
        "omitted_entitlement_ids": sorted(ctx.omitted),
        "rule_pack_version": ctx.rules.version,
        "model_version": ctx.model_version,
        "financial_information": [],
        "ranking": {
            "objective": "expected_first_year_incremental_value",
            "calibrated": False,
            "feasible_portfolio_count": selection.feasible_count if selection else 0,
            "assumptions": list(dict.fromkeys(assumptions)),
            "sensitivity_note": _sensitivity(ctx, selection, value) if selection else EFFORT_NOTE,
            "quick_wins_max_minutes": None,
        },
        "council_tax_liability": _liability(ctx, selection),
    }
    degraded = bool(ctx.errors or ctx.omitted) or evidence.degraded(sources)
    return envelope(data, errors=ctx.errors, degraded=degraded, provenance=sources)


def _trade_offs(ctx: _Context, selection: Selection) -> list[dict[str, Any]]:
    rows = [
        _trade_off(
            entitlement,
            alternative,
            trade_offs.explanation(
                alternative,
                ctx.entitlements[entitlement].name,
                [ctx.entitlements[e].name for e in alternative.versus],
            ),
        )
        for entitlement, alternative in selection.alternatives.items()
        if entitlement not in ctx.omitted
    ]
    # Removed before selection, so never an alternative; still explain the zero bill.
    listed = ctx.in_baseline | ctx.omitted | set(selection.plan) | set(selection.alternatives)
    for entitlement in sorted(ctx.nothing_payable - listed):
        name = ctx.entitlements[entitlement].name
        nothing = Alternative("adds_nothing", (), None, None)
        rows.append(_trade_off(entitlement, nothing, trade_offs.ZERO_LIABILITY.format(name=name)))
    return sorted(rows, key=trade_offs.order)


def _trade_off(entitlement: str, alternative: Alternative, explanation: str) -> dict[str, Any]:
    return {
        "entitlement_id": entitlement,
        "reason": alternative.reason,
        "versus_entitlement_ids": list(alternative.versus),
        "best_plan_with_it": list(alternative.plan) if alternative.plan is not None else None,
        "base_difference_first_year_pence": alternative.difference,
        "explanation": explanation,
    }


def _headline(ctx: _Context, selection: Selection | None) -> dict[str, Any]:
    if selection is None or not selection.plan:
        if ctx.omitted:
            return _range(None, None, "unknown")
        return _range(0, 0, "first_year_portfolio")
    if set(selection.plan) <= selection.totals["high"].unknown:
        return _range(None, None, "unknown")  # nothing in the plan has a value, even at best
    low = selection.totals["low"].pence
    high = selection.totals["high"].pence
    return _range(
        _nonnegative(min(low, high)), _nonnegative(max(low, high)), "first_year_portfolio"
    )


def missing_questions(request: dict[str, Any], deps: Dependencies) -> set[str]:
    """Registry questions whose answers would resolve an open gate or amount. No PE run."""
    return set(question_impacts(request, deps))


def question_impacts(request: dict[str, Any], deps: Dependencies) -> dict[str, str]:
    """Structural impact of open questions, using the pre-calculation context only.

    Unknown candidate gates can remove an action or its dependants, and the liability
    route is one of them (`_route_impact`). Amount-only refinements have no proven plan
    effect without another calculation, so keep the conservative amount label (ADR 0013).
    A settled gate (excluded, awarded or unassessed) is not asked, and an uncovered council
    asks nothing at all: no answer can change what it assesses.
    """
    ctx = _context(request, deps)
    impacts: dict[str, str] = {}
    if ctx.omitted >= set(CORE):
        return impacts  # an uncovered council assesses nothing, so no answer can matter

    def record(question: str, impact: str) -> None:
        impacts[question] = min(impacts.get(question, impact), impact, key=IMPACT_ORDER.index)

    for entitlement in set(ctx.candidates) | {UC, CTR}:
        if entitlement in ctx.settled:
            continue
        evaluation = ctx.evaluations[entitlement]
        impact = "completes_evidence"
        if entitlement in ctx.candidates and entitlement not in ctx.disabled:
            if evaluation.status == "unknown":
                impact = _route_impact(ctx) if entitlement == RELIEF else "changes_plan"
            elif entitlement not in ctx.unvalued and evaluation.status == "pass":
                impact = "changes_amount"
        for question in evaluation.missing:
            record(question, impact)
    if ctx.disputed and not ctx.household.answered("student-funding-annual-pence"):
        active = (ctx.disputed & set(ctx.candidates)) - ctx.unvalued
        record("student-funding-annual-pence", "changes_amount" if active else "completes_evidence")
    if ctx.gross_pence is None and {RELIEF, CTR} & set(ctx.candidates):
        active = ({RELIEF, CTR} & set(ctx.candidates)) - ctx.unvalued
        record("council-tax-band", "changes_amount" if active else "completes_evidence")
    return impacts


def _route_impact(ctx: _Context) -> str:
    """What answering an open liability route can change (ADR 0013).

    "none" at either end of the bracket can remove relief, and "exempt" at either end can
    remove an available CTR (nothing is left to reduce): both change the plan. A bracket
    between two discounts (single person discount or exemption, CTR unavailable) only
    changes the relief amount. An unbounded route can end anywhere, like any open gate.
    """
    ends = {ctx.route.adverse, ctx.route.favourable}
    if _route_undetermined(ctx.route) or "none" in ends:
        return "changes_plan"
    return "changes_plan" if "exempt" in ends and CTR in ctx.candidates else "changes_amount"
