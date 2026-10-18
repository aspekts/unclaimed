"""Predicates for the Glasgow City 2026/27 pack (data/rules/glasgow-2026-27/).

Official sources and every number live in the JSON; these functions hold only logic, keyed by
rule ID, and share nothing with the synthetic stand-in. Each docstring cites the provision it
encodes. Every rule was signed off by both reviewers on 2026-10-18
(docs/rule-review-glasgow-2026-27.md); those behind open items #34-#36 stay unverified.
A change to a predicate needs a new two-person review.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from functools import cache

from decision.household import Household
from decision.rules.loader import LoadedRulePack, RuleData, load_pack
from decision.rules.types import Evaluation, LiabilityRoute, OwnRuleValue, Route
from integration.sources.types import BroadbandOffer

VERSION = "glasgow-2026-27"
UC = "universal-credit"
PREDICATES: dict[str, Callable] = {}


def predicate(rule_id: str):
    def register(function):
        PREDICATES[rule_id] = function
        return function

    return register


@cache
def load() -> LoadedRulePack:
    return load_pack(VERSION, PREDICATES)


def _ev(rule: RuleData, status, reason, missing: Iterable[str] = ()) -> Evaluation:
    return Evaluation(status, (rule.id,), reason, tuple(missing))


def _excepted(household: Household, rule: RuleData) -> bool:
    """Any exception answered yes, or a listed exception chosen (not the "none" choice)."""
    none = rule.params.get("no_exception_choice")
    answers = (household.answer(q) for q in rule.params["exception_question_ids"])
    return any(a is True or (isinstance(a, str) and a != none) for a in answers)


def _unanswered(household: Household, question_ids: Iterable[str]) -> list[str]:
    return [q for q in question_ids if not household.answered(q)]


def _student_status(household: Household, rule: RuleData, label: str) -> Evaluation | None:
    """Shared claimant check: a non-student claimant passes, unknown status is unknown.

    Returns None when every claimant is a confirmed full-time student.
    """
    claimants = household.claimants
    if any(p.full_time_student is False for p in claimants):
        return _ev(rule, "pass", f"A claimant is not a full-time student ({label}).")
    if any(p.full_time_student is None for p in claimants):
        return _ev(rule, "unknown", f"Full-time student status is unknown ({label}).")
    return None


def _ctr_award_or_lone_parent(household: Household, rule: RuleData) -> str | None:
    """SSI 2021/249 reg 20(3)(a)-(b): the reason a UC award or lone parenthood excepts a student.

    A lone parent has no partner and is responsible for a child (reg 2). Only an under-16 is
    certainly a child; a 16 to 19 year old counts only in non-advanced education, not asked.
    """
    if household.award_status(UC) == "awarded":
        return "A student with a Universal Credit award is not excluded (CTR)."
    max_age = rule.params["lone_parent_max_child_age"]
    if len(household.claimants) == 1 and any(c.age <= max_age for c in household.children):
        return "A lone parent student is not excluded (CTR)."
    return None


def _exception_outcome(
    household: Household, rule: RuleData, label: str, extra_exception: str | None = None
) -> Evaluation:
    if extra_exception or _excepted(household, rule):
        reason = extra_exception or f"A student exception applies ({label})."
        return _ev(rule, "pass", reason)
    missing = _unanswered(household, rule.params["exception_question_ids"])
    if missing:
        return _ev(rule, "unknown", f"Student exceptions are not answered ({label}).", missing)
    return _ev(rule, "fail", f"Full-time students without an exception are excluded ({label}).")


@predicate("uc-student-exclusion")
def uc_student_gate(household: Household, rule: RuleData) -> Evaluation:
    """UC Regulations 2013 reg 14 and GOV.UK 'Universal Credit and students'.

    Full-time students are excluded unless a partner is not a full-time student, or they are
    responsible for a child, or are disabled (limited capability for work assessed before the
    course, plus PIP, DLA, ADP or similar), or another listed exception applies.
    """
    return _student_status(household, rule, "UC") or _exception_outcome(household, rule, "UC")


@predicate("ctr-student-exclusion")
def ctr_student_gate(household: Household, rule: RuleData) -> Evaluation:
    """Council Tax Reduction (Scotland) Regulations 2021 (SSI 2021/249) reg 20(2)-(3).

    Wider than the UC rule: a full-time student is also not excluded if they have an award of
    Universal Credit, or are a lone parent. The other exceptions are asked as responsibility
    for a child, disability, and one optional choice question for the rest of (3)(c)-(j). Any
    listed choice excepts; that question leaves CTR unknown, never excluded, until answered
    "None of these".
    """
    exception = _ctr_award_or_lone_parent(household, rule)
    return _student_status(household, rule, "CTR") or _exception_outcome(
        household, rule, "CTR", exception
    )


@predicate("student-income-unmodelled")
def student_income(household: Household, rule: RuleData) -> Evaluation:
    """Student funding counts in the means test and the model has no input for it.

    Passes unless a claimant is an excepted full-time student whose funding is not confirmed
    as nil. A UC award, lone parenthood or another CTR exception excepts a student from CTR,
    so each counts too.
    """
    claimants_study = any(p.full_time_student for p in household.claimants)
    excepted = claimants_study and (
        _excepted(household, rule) or _ctr_award_or_lone_parent(household, rule) is not None
    )
    question = rule.params["funding_question_id"]
    funding = household.answer(question)
    if not excepted or funding == 0:
        return _ev(rule, "pass", "No excepted student has unmodelled income.")
    if funding is None:
        return _ev(rule, "unknown", "Student funding is not confirmed.", [question])
    return _ev(rule, "unknown", "Student funding is not in the model.")


@predicate("council-tax-liability-route")
def council_tax_route(household: Household, rule: RuleData) -> LiabilityRoute:
    """Council Tax (Exempt Dwellings) (Scotland) Order 1997; LGFA 1992 s.79 (25% rate).

    Disregards: Council Tax (Discounts) (Scotland) Consolidation and Amendment Order 2003.


    A home occupied only by full-time students is exempt; otherwise one counted adult gets the
    single person discount; otherwise no discount. Exemption is checked before any discount.
    Exemption needs evidence that every adult is a full-time student: zero counted adults for
    any other reason (for example all disregarded) is left unresolved, not assumed exempt.
    """
    discounts = rule.discounts()
    missing = rule.params["missing_question_ids"]

    def result(adverse: Route, favourable: Route, status, reason, unresolved=()):
        evaluation = _ev(rule, status, reason, unresolved)
        return LiabilityRoute(adverse, favourable, evaluation, discounts)

    def by_count(counted: int) -> Route:
        if counted == 0:
            return "exempt"
        return "single_person_discount" if counted == 1 else "none"

    if household.not_liable:
        return result("none", "none", "pass", "The household is not liable.")
    adults = [p for p in household.people if p.age >= rule.params["adult_age"]]
    students = sum(p.full_time_student is True for p in adults)
    unknown = sum(p.full_time_student is None for p in adults)
    if household.answer("all-occupants-full-time-students") is True:
        students, unknown = len(adults), 0
    counted = household.answer("non-disregarded-adult-count")
    if counted is not None:
        if counted == 0 and students < len(adults):
            return result(
                "none",
                "exempt",
                "unknown",
                "No adult is counted but not all are students.",
                missing,
            )
        confirmed = by_count(counted) if adults else "none"
        return result(confirmed, confirmed, "pass", "Counted adults were confirmed.")
    if not adults:
        return result("none", "none", "pass", "No adult lives in the household.")
    known_counted = len(adults) - students - unknown
    adverse, favourable = by_count(known_counted + unknown), by_count(known_counted)
    if adverse == favourable:
        return result(adverse, favourable, "pass", _ROUTE_REASONS[adverse])
    return result(
        adverse, favourable, "unknown", "Some adults' student status is unknown.", missing
    )


_ROUTE_REASONS: dict[str, str] = {
    "exempt": "Every adult is a full-time student, so the home is exempt.",
    "single_person_discount": "One adult is counted, so a discount applies.",
    "none": "Two or more adults are counted, so no discount applies.",
}


@predicate("scp-eligible-child")
def scp_child(household: Household, rule: RuleData) -> Evaluation:
    """Scottish Child Payment: a child under 16 (age 15 or younger) in the household.

    The qualifying award (UC, income-based JSA, or sole-named Pension Credit, Income Support or
    income-related ESA) is not checked here; it is the entitlement's prerequisite.
    """
    if any(child.age <= rule.params["max_child_age"] for child in household.children):
        return _ev(rule, "pass", "A child under 16 lives in the household.")
    return _ev(rule, "fail", "No child under 16 lives in the household.")


@predicate("ypfbt-age-range")
def bus_travel(household: Household, rule: RuleData) -> OwnRuleValue:
    """Young Persons' Free Bus Travel: Scottish residents aged 5 to 21 inclusive (under 22).

    Residency is assumed from the selected council. People who hold or have applied for a
    card are not counted as new.
    """
    low, high = rule.params["min_age"], rule.params["max_age"]
    in_range = [p for p in household.people if low <= p.age <= high]
    if not in_range:
        return OwnRuleValue(_ev(rule, "fail", "Nobody is within the age range."), None)
    without_card = [
        p
        for p in in_range
        if household.bus_travel(p.id).get("card_status") not in {"active", "pending"}
    ]
    if not without_card:
        reason = "Everyone eligible already has or awaits a card."
        return OwnRuleValue(_ev(rule, "fail", reason), None)
    spends = [household.bus_travel(p.id).get("eligible_spend_annual_pence") for p in without_card]
    assumptions = ("Assumes Scottish residency from the selected council.",)
    if household.answer("bus-eligible-spend-annual-pence") is not None:
        assumptions += ("A household bus spend is not split between people.",)
    value = None if None in spends else sum(spends)
    evaluation = _ev(rule, "pass", "Someone within the age range has no card yet.")
    return OwnRuleValue(evaluation, value, 0, rule.source_ids, assumptions)


def _choose_offer(offers: Sequence[BroadbandOffer], chosen: str | None) -> BroadbandOffer:
    """The household's chosen offer, else the cheapest nationwide unrestricted one."""
    selected = next((o for o in offers if o.id == chosen), None)
    if selected:
        return selected
    pool = [o for o in offers if o.nationwide and not o.restricted] or list(offers)
    priced = [o for o in pool if o.monthly_pence is not None] or pool
    return min(priced, key=lambda o: (o.monthly_pence or 0, o.id))


@predicate("broadband-social-tariff-offer")
def broadband(
    household: Household, rule: RuleData, offers: Sequence[BroadbandOffer]
) -> OwnRuleValue:
    """Ofcom social tariffs: saving is current spend less the tariff price over the term."""
    facts = household.broadband
    if facts.get("service_available") is False or facts.get("offer_available") is False:
        return OwnRuleValue(_ev(rule, "fail", "No offer is available at the home."), None)
    if not offers:
        return OwnRuleValue(_ev(rule, "unknown", "No reviewed offer is current."), None)
    offer = _choose_offer(offers, facts.get("offer_id"))
    current = facts.get(
        "current_monthly_pence", household.answer("broadband-current-monthly-pence")
    )
    exit_cost = facts.get("exit_cost_pence", household.answer("broadband-exit-cost-pence"))
    unresolved = [
        question
        for question, value in (
            ("broadband-current-monthly-pence", current),
            ("broadband-exit-cost-pence", exit_cost),
        )
        if value is None
    ]
    sources = (offer.source["id"],)
    if unresolved or offer.monthly_pence is None:
        reason = "Current spend, exit cost or offer price is unknown."
        return OwnRuleValue(_ev(rule, "pass", reason, unresolved), None, 0, sources)
    saving = max(0, current - offer.monthly_pence) * rule.params["months"]
    return OwnRuleValue(
        _ev(rule, "pass", "A reviewed offer costs less than the current deal."),
        saving,
        exit_cost,
        sources,
        ("Saving is displaced spend over the next 12 months, less any exit fee.",),
    )
