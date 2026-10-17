"""Predicates for the synthetic stand-in pack (data/rules/synthetic-b2-standin/pack.json).

The hybrid layout of ADR 0010: every number, question list and date lives in the JSON;
these functions hold only logic, keyed by rule ID. Predicates are deliberately simplified
and the pack is labelled synthetic (its source has badge=synthetic, forcing degraded=true).
Kay's reviewed pack replaces both files behind `decision.rules.types.RulePack`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cache

from decision.household import Household
from decision.rules.loader import LoadedRulePack, RuleData, load_pack
from decision.rules.types import Evaluation, LiabilityRoute, OwnRuleValue, Route
from integration.sources.types import BroadbandOffer

VERSION = "synthetic-b2-standin"
PREDICATES: dict[str, Callable] = {}


def predicate(rule_id: str):
    def register(function):
        PREDICATES[rule_id] = function
        return function

    return register


@cache
def load() -> LoadedRulePack:
    return load_pack(VERSION, PREDICATES)


def _ev(rule: RuleData, status, reason, missing=()) -> Evaluation:
    return Evaluation(status, (rule.id,), reason, tuple(missing))


def _excepted(household: Household, question_ids) -> bool:
    return any(household.answer(q) is True for q in question_ids)


# Student gates


def _student_gate(household: Household, rule: RuleData, label: str) -> Evaluation:
    exceptions = rule.params["exception_question_ids"]
    claimants = household.claimants
    if any(p.full_time_student is False for p in claimants):
        return _ev(rule, "pass", f"A claimant is not a full-time student ({label}).")
    if any(p.full_time_student is None for p in claimants):
        return _ev(rule, "unknown", f"Full-time student status is unknown ({label}).")
    if _excepted(household, exceptions):
        return _ev(rule, "pass", f"A student exception applies ({label}).")
    missing = [q for q in exceptions if not household.answered(q)]
    if missing:
        return _ev(rule, "unknown", f"Student exceptions are not answered ({label}).", missing)
    return _ev(rule, "fail", f"Full-time students without an exception are excluded ({label}).")


@predicate("synthetic-uc-student-gate")
def uc_student_gate(household: Household, rule: RuleData) -> Evaluation:
    return _student_gate(household, rule, "UC")


@predicate("synthetic-ctr-student-gate")
def ctr_student_gate(household: Household, rule: RuleData) -> Evaluation:
    return _student_gate(household, rule, "CTR")


@predicate("synthetic-student-income")
def student_income(household: Household, rule: RuleData) -> Evaluation:
    """Pass unless an excepted student's income is unconfirmed or non-nil (unmodelled)."""
    excepted = any(p.full_time_student for p in household.claimants) and _excepted(
        household, rule.params["exception_question_ids"]
    )
    question = rule.params["funding_question_id"]
    funding = household.answer(question)
    if not excepted or funding == 0:
        return _ev(rule, "pass", "No excepted student has unmodelled income.")
    if funding is None:
        return _ev(rule, "unknown", "Student funding is not confirmed.", [question])
    return _ev(rule, "unknown", "Student funding is not in the model.")


# Council-tax liability


@predicate("synthetic-council-tax-route")
def council_tax_route(household: Household, rule: RuleData) -> LiabilityRoute:
    discounts = rule.discounts()

    def route(counted: int, adults: int) -> Route:
        if counted == 0 and adults > 0:
            return "exempt"
        return "single_person_discount" if counted == 1 else "none"

    def result(adverse, favourable, status, reason, missing=()):
        return LiabilityRoute(adverse, favourable, _ev(rule, status, reason, missing), discounts)

    if household.council_tax.get("liable") is False:
        return result("none", "none", "pass", "The household is not liable.")
    adults = [p for p in household.people if p.age >= rule.params["adult_age"]]
    students = sum(p.full_time_student is True for p in adults)
    unknown = sum(p.full_time_student is None for p in adults)
    if household.answer("all-occupants-full-time-students") is True:
        students, unknown = len(adults), 0
    counted = household.answer("non-disregarded-adult-count")
    if counted is not None:
        confirmed = route(counted, len(adults))
        return result(confirmed, confirmed, "pass", "Counted adults were confirmed.")
    known_counted = len(adults) - students - unknown
    adverse = route(known_counted + unknown, len(adults))
    favourable = route(known_counted, len(adults))
    if adverse == favourable:
        return result(adverse, favourable, "pass", _ROUTE_REASONS[adverse])
    missing = rule.params["missing_question_ids"]
    return result(
        adverse, favourable, "unknown", "Some adults' student status is unknown.", missing
    )


_ROUTE_REASONS: dict[str, str] = {
    "exempt": "Every adult is a full-time student, so the home is exempt.",
    "single_person_discount": "One adult is counted, so a discount applies.",
    "none": "Two or more adults are counted, so no discount applies.",
}


# Other own rules


@predicate("synthetic-scp-qualifying-award")
def scp_child(household: Household, rule: RuleData) -> Evaluation:
    if any(child.age <= rule.params["max_child_age"] for child in household.children):
        return _ev(rule, "pass", "A child within the age limit lives in the household.")
    return _ev(rule, "fail", "No child within the age limit lives in the household.")


@predicate("synthetic-bus-age")
def bus_travel(household: Household, rule: RuleData) -> OwnRuleValue:
    low, high = rule.params["min_age"], rule.params["max_age"]
    eligible = [p for p in household.people if low <= p.age <= high]
    if not eligible:
        return OwnRuleValue(_ev(rule, "fail", "Nobody is within the age range."), None)
    new = [
        p
        for p in eligible
        if household.bus_travel(p.id).get("card_status") not in {"active", "pending"}
    ]
    if not new:
        reason = "Everyone eligible already has or awaits a card."
        return OwnRuleValue(_ev(rule, "fail", reason), None)
    spends = [household.bus_travel(p.id).get("eligible_spend_annual_pence") for p in new]
    assumptions = ("Assumes Scottish residency from the selected council.",)
    if household.answer("bus-eligible-spend-annual-pence") is not None:
        assumptions += ("A household bus spend is not split between people.",)
    value = None if None in spends else sum(spends)
    evaluation = _ev(rule, "pass", "Someone within the age range has no card yet.")
    return OwnRuleValue(evaluation, value, 0, rule.source_ids, assumptions)


def _offer(offers: Sequence[BroadbandOffer], chosen: str | None) -> BroadbandOffer:
    """The household's chosen offer, else the cheapest widely available unrestricted one."""
    selected = next((o for o in offers if o.id == chosen), None)
    if selected:
        return selected
    open_offers = [o for o in offers if o.nationwide and not o.restricted] or list(offers)
    priced = [o for o in open_offers if o.monthly_pence is not None] or open_offers
    return min(priced, key=lambda o: (o.monthly_pence or 0, o.id))


@predicate("synthetic-broadband-offer")
def broadband(
    household: Household, rule: RuleData, offers: Sequence[BroadbandOffer]
) -> OwnRuleValue:
    facts = household.broadband
    if facts.get("service_available") is False or facts.get("offer_available") is False:
        return OwnRuleValue(_ev(rule, "fail", "No offer is available at the home."), None)
    if not offers:
        return OwnRuleValue(_ev(rule, "unknown", "No reviewed offer is current."), None)
    offer = _offer(offers, facts.get("offer_id"))
    current = facts.get(
        "current_monthly_pence", household.answer("broadband-current-monthly-pence")
    )
    exit_cost = facts.get("exit_cost_pence", household.answer("broadband-exit-cost-pence"))
    missing = [
        q
        for q, v in (
            ("broadband-current-monthly-pence", current),
            ("broadband-exit-cost-pence", exit_cost),
        )
        if v is None
    ]
    sources = (offer.source["id"],)
    if missing or offer.monthly_pence is None:
        reason = "Current spend, exit cost or offer price is unknown."
        return OwnRuleValue(_ev(rule, "pass", reason, missing), None, 0, sources)
    saving = max(0, current - offer.monthly_pence) * rule.params["months"]
    return OwnRuleValue(
        _ev(rule, "pass", "A reviewed offer costs less than the current deal."),
        saving,
        exit_cost,
        sources,
        ("Saving is displaced spend over the next 12 months, less any exit fee.",),
    )
