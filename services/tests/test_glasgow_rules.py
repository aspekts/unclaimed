"""Glasgow 2026/27 draft pack: review gate plus boundary and unknown-path tests per group.

A rule may leave `unverified_check_before_build` only with two distinct dated sign-offs
(docs/rule-review-glasgow-2026-27.md). The predicate tests pin the provisions the review
checked: SSI 2021/249 reg 20, the UC student exceptions, Scottish Child Payment, free bus
travel and the council tax exemption/discount ordering.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

from decision.answers import CTR_OTHER_EXCEPTIONS, NO_CTR_EXCEPTION, REGISTRY
from decision.household import Household
from decision.rules import glasgow
from decision.rules.loader import RULES_DIR

DAY = date(2026, 10, 17)
UNVERIFIED = "unverified_check_before_build"


def person(pid, age, relationship="self", student=None):
    return {
        "id": pid,
        "age": age,
        "relationship_to_applicant": relationship,
        "full_time_student": student,
    }


def household(people, answers=(), **extra):
    facts = {
        "council": "glasgow-city",
        "people": people,
        "answers": [{"question_id": q, "value": v} for q, v in dict(answers).items()],
        **extra,
    }
    return Household(facts)


@pytest.fixture(scope="module")
def pack():
    return glasgow.load().on(DAY)


def raw_pack():
    path = RULES_DIR / "glasgow-2026-27-draft" / "pack.json"
    return json.loads(path.read_text(encoding="utf-8"))


# Review gate


def test_every_rule_records_its_evidence_and_review_slot():
    for rule in raw_pack()["rules"]:
        assert rule["review"]["drafted"] and rule["review"]["evidence"], rule["id"]


def test_verification_flips_only_after_two_distinct_dated_sign_offs():
    document = raw_pack()
    for rule in document["rules"]:
        if rule["verification"] == UNVERIFIED:
            continue
        sign_offs = rule["review"]["sign_offs"]
        assert len({s["reviewer"] for s in sign_offs}) >= 2, rule["id"]
        assert all(date.fromisoformat(s["date"]) for s in sign_offs), rule["id"]


def test_entitlements_flip_with_every_rule_and_sources_with_a_signed_off_rule():
    # Sign-offs live on rules. An entitlement is verified only through all of its rules; a
    # source needs at least one verified rule citing it, so a rule held back by an open item
    # does not unverify sources it shares with signed-off rules (Kay's PR #42 review). The
    # reverse holds by test_no_rule_is_verified_before_sign_off.
    document = raw_pack()
    verified = {r["id"] for r in document["rules"] if r["verification"] != UNVERIFIED}
    for entitlement in document["entitlements"]:
        if entitlement["verification"] != UNVERIFIED:
            assert set(entitlement["rule_ids"]) <= verified, entitlement["id"]
    for source in document["sources"]:
        if source["verification"] == UNVERIFIED:
            continue
        citing = {r["id"] for r in document["rules"] if source["id"] in r["source_ids"]}
        assert citing & verified, source["id"]


# Open items at sign-off (#34-#36) keep their sources, rules and entitlements unverified, so
# any response that rests on them is degraded rather than presented as fully verified.
OPEN_ITEMS = {
    "#34": ("mygov-council-tax-discounts", "council-tax-liability-route"),
    "#35": ("mygov-scottish-child-payment", "scp-eligible-child"),
    "#36": ("transport-scotland-ypfbt", "ypfbt-age-range"),
}


@pytest.mark.parametrize("issue", OPEN_ITEMS)
def test_a_signed_off_rule_with_an_open_item_stays_unverified(issue):
    source_id, rule_id = OPEN_ITEMS[issue]
    document = raw_pack()
    (source,) = [s for s in document["sources"] if s["id"] == source_id]
    (rule,) = [r for r in document["rules"] if r["id"] == rule_id]
    assert source["verification"] == rule["verification"] == UNVERIFIED
    assert len({s["reviewer"] for s in rule["review"]["sign_offs"]}) == 2
    assert any(issue in e for e in rule["review"]["evidence"])
    for entitlement in document["entitlements"]:
        if rule_id in entitlement["rule_ids"]:
            assert entitlement["verification"] == UNVERIFIED, entitlement["id"]


def test_sources_were_checked_on_the_sign_off_date():
    sign_off = max(s["date"] for r in raw_pack()["rules"] for s in r["review"]["sign_offs"])
    for source in raw_pack()["sources"]:
        assert source["last_checked_at"].startswith(sign_off), source["id"]


def test_scottish_child_payment_tells_users_it_may_be_understated():
    (scp,) = [e for e in raw_pack()["entitlements"] if e["id"] == "scottish-child-payment"]
    assert any("may be understated" in a for a in scp["assumptions"])


def test_no_rule_is_verified_before_sign_off():
    # Guards against a drive-by flip: a verified rule must also have its sources verified.
    document = raw_pack()
    verified_sources = {s["id"] for s in document["sources"] if s["verification"] != UNVERIFIED}
    for rule in document["rules"]:
        if rule["verification"] != UNVERIFIED:
            assert set(rule["source_ids"]) <= verified_sources, rule["id"]


# Student gates: UC and CTR


def gates(pack, people, answers=(), **extra):
    return pack.student_gates(household(people, answers, **extra))


CTR_EXCEPTIONS = ("student-dependent-child", "student-disability-exception")
OTHER_CTR = "student-ctr-other-exception"
CTR_NO = dict.fromkeys(CTR_EXCEPTIONS, False) | {OTHER_CTR: NO_CTR_EXCEPTION}


def test_uc_excludes_a_sole_student_without_exceptions(pack):
    answers = {
        "student-dependent-child": False,
        "student-disability-exception": False,
        "other-student-uc-exception": False,
    }
    assert gates(pack, [person("a", 20, student=True)], answers).uc.status == "fail"


def test_uc_unanswered_exceptions_are_unknown_and_name_the_questions(pack):
    uc = gates(pack, [person("a", 20, student=True)]).uc
    assert uc.status == "unknown"
    assert set(uc.missing) == {
        "student-dependent-child",
        "student-disability-exception",
        "other-student-uc-exception",
    }


def test_uc_unknown_student_status_never_excludes(pack):
    assert gates(pack, [person("a", 20, student=None)]).uc.status == "unknown"


def test_uc_non_student_partner_keeps_the_claim_open(pack):
    people = [person("a", 20, student=True), person("b", 22, "partner", student=False)]
    assert gates(pack, people).uc.status == "pass"


@pytest.mark.parametrize("question", ["student-dependent-child", "student-disability-exception"])
def test_uc_and_ctr_exceptions_pass_both_gates(pack, question):
    result = gates(pack, [person("a", 20, student=True)], {question: True})
    assert (result.uc.status, result.ctr.status) == ("pass", "pass")


def test_ctr_passes_for_a_universal_credit_award_where_uc_gate_does_not(pack):
    # Reg 20(3)(a): a student with a UC award is not excluded from CTR.
    awards = [{"entitlement_id": "universal-credit", "status": "awarded", "person_id": None}]
    result = gates(
        pack,
        [person("a", 20, student=True)],
        CTR_NO | {"other-student-uc-exception": False},
        benefit_awards=awards,
    )
    assert result.ctr.status == "pass"
    assert result.uc.status == "fail"


@pytest.mark.parametrize("age, expected", [(3, "pass"), (15, "pass"), (16, "fail"), (30, "fail")])
def test_ctr_lone_parent_needs_a_child_under_16(pack, age, expected):
    # Reg 2: a lone parent is responsible for a child or young person; an adult son is neither,
    # and a 16 to 19 year old is a young person only in non-advanced education (not asked).
    people = [person("a", 24, student=True), person("c", age, "child")]
    assert gates(pack, people, CTR_NO).ctr.status == expected


def test_ctr_pending_universal_credit_is_not_an_award(pack):
    awards = [{"entitlement_id": "universal-credit", "status": "pending", "person_id": None}]
    result = gates(pack, [person("a", 20, student=True)], CTR_NO, benefit_awards=awards)
    assert result.ctr.status == "fail"


def test_ctr_couple_of_students_without_exception_is_excluded(pack):
    people = [person("a", 24, student=True), person("b", 25, "partner", student=True)]
    assert gates(pack, people, CTR_NO).ctr.status == "fail"


# The optional reg 20(3)(c)-(j) question: any listed exception excepts, "None of these"
# excludes, unanswered is unknown. Gate outcomes are pinned here; the assessment and API
# consequences are in test_ctr_other_exception.py.


@pytest.mark.parametrize("choice", CTR_OTHER_EXCEPTIONS[:-1])
def test_ctr_other_exception_any_listed_choice_passes_ctr_only_and_counts_student_income(
    pack, choice
):
    answers = CTR_NO | {OTHER_CTR: choice, "other-student-uc-exception": False}
    result = gates(pack, [person("a", 20, student=True)], answers)
    assert (result.ctr.status, result.uc.status) == ("pass", "fail")
    assert result.student_income_unmodelled is True


def test_ctr_other_exception_none_of_these_excludes(pack):
    ctr = gates(pack, [person("a", 20, student=True)], CTR_NO).ctr
    assert ctr.status == "fail"


def test_ctr_other_exception_choices_match_the_answer_registry():
    (question,) = [q for q in raw_pack()["questions"] if q["id"] == OTHER_CTR]
    assert tuple(question["choices"]) == CTR_OTHER_EXCEPTIONS == REGISTRY[OTHER_CTR].choices
    assert CTR_OTHER_EXCEPTIONS[-1] == NO_CTR_EXCEPTION


@pytest.mark.parametrize("value", [None, "omitted"], ids=["null", "skipped"])
def test_ctr_other_exception_unanswered_is_unknown_not_excluded(pack, value):
    answers = dict.fromkeys(CTR_EXCEPTIONS, False)
    if value is None:
        answers[OTHER_CTR] = None
    ctr = gates(pack, [person("a", 20, student=True)], answers).ctr
    assert ctr.status == "unknown"
    assert ctr.missing == (OTHER_CTR,)


@pytest.mark.parametrize("question", CTR_EXCEPTIONS)
def test_ctr_other_exception_is_not_missing_once_another_exception_applies(pack, question):
    ctr = gates(pack, [person("a", 20, student=True)], {question: True}).ctr
    assert ctr.status == "pass" and ctr.missing == ()


def test_student_income_blocks_certainty_for_an_excepted_student(pack):
    result = gates(pack, [person("a", 20, student=True)], {"student-dependent-child": True})
    assert result.student_income_unmodelled is True


@pytest.mark.parametrize(
    "people, awards",
    [
        ([person("a", 24, student=True), person("c", 3, "child")], []),
        (
            [person("a", 20, student=True)],
            [{"entitlement_id": "universal-credit", "status": "awarded", "person_id": None}],
        ),
    ],
    ids=["lone-parent", "uc-award"],
)
def test_student_income_blocks_certainty_on_the_ctr_only_exceptions(pack, people, awards):
    # A lone parent or UC award passes the CTR gate, so the unmodelled funding must still count.
    result = gates(pack, people, benefit_awards=awards)
    assert result.ctr.status == "pass"
    assert result.student_income_unmodelled is True


def test_student_income_confirmed_nil_clears_the_block(pack):
    answers = {"student-dependent-child": True, "student-funding-annual-pence": 0}
    assert gates(pack, [person("a", 20, student=True)], answers).student_income_unmodelled is False


# Council tax route: exemption before discount


def route(pack, people, answers=(), **extra):
    return pack.liability_route(household(people, answers, **extra))


def test_all_student_adults_are_exempt(pack):
    people = [person("a", 20, student=True), person("b", 21, "other", student=True)]
    result = route(pack, people)
    assert (result.adverse, result.favourable, result.evaluation.status) == (
        "exempt",
        "exempt",
        "pass",
    )


def test_one_non_student_adult_gets_the_quarter_discount(pack):
    people = [person("a", 30, student=False), person("b", 21, "other", student=True)]
    result = route(pack, people)
    assert result.adverse == "single_person_discount"
    assert str(result.discounts["single_person_discount"]) == "1/4"


def test_two_counted_adults_get_nothing(pack):
    people = [person("a", 30, student=False), person("b", 31, "partner", student=False)]
    assert route(pack, people).adverse == "none"


def test_unknown_flatmate_status_spans_the_routes_and_asks(pack):
    people = [person("a", 30, student=False), person("b", 21, "other", student=None)]
    result = route(pack, people)
    assert (result.adverse, result.favourable) == ("none", "single_person_discount")
    assert result.evaluation.status == "unknown"
    assert "all-occupants-full-time-students" in result.evaluation.missing


def test_zero_counted_adults_without_student_evidence_is_not_assumed_exempt(pack):
    people = [person("a", 30, student=False)]
    result = route(pack, people, {"non-disregarded-adult-count": 0})
    assert result.evaluation.status == "unknown"
    assert (result.adverse, result.favourable) == ("none", "exempt")


def test_a_not_liable_household_has_no_route(pack):
    result = route(pack, [person("a", 30)], council_tax={"liable": False})
    assert (result.adverse, result.favourable) == ("none", "none")


# Scottish Child Payment: under-16 boundary


@pytest.mark.parametrize("age, expected", [(0, "pass"), (15, "pass"), (16, "fail")])
def test_scp_child_age_boundary(pack, age, expected):
    people = [person("a", 30), person("c", age, "child")]
    assert pack.scp_child(household(people)).status == expected


def test_scp_without_children_fails(pack):
    assert pack.scp_child(household([person("a", 30)])).status == "fail"


def test_scp_prerequisite_is_universal_credit_only_until_other_awards_are_core(pack):
    assert pack.entitlements()["scottish-child-payment"].prerequisite_ids == ("universal-credit",)


# Young Persons' Free Bus Travel: 5 to 21 inclusive


@pytest.mark.parametrize("age, expected", [(4, "fail"), (5, "pass"), (21, "pass"), (22, "fail")])
def test_bus_age_boundaries(pack, age, expected):
    people = [person("a", 40), person("y", age, "other")]
    assert pack.bus_travel(household(people)).evaluation.status == expected


def test_bus_unknown_spend_is_listed_without_a_value(pack):
    people = [person("y", 18)]
    result = pack.bus_travel(household(people))
    assert result.evaluation.status == "pass"
    assert result.annual_value_pence is None


def test_bus_known_spend_is_valued_and_existing_cards_are_excluded(pack):
    people = [person("y", 18), person("z", 19, "other")]
    bus = [
        {"person_id": "y", "card_status": "none", "eligible_spend_annual_pence": 30_000},
        {"person_id": "z", "card_status": "active", "eligible_spend_annual_pence": 50_000},
    ]
    assert pack.bus_travel(household(people, bus_travel=bus)).annual_value_pence == 30_000


def test_bus_outside_its_dates_is_unknown(pack):
    late = glasgow.load().on(date(2027, 4, 1))
    result = late.bus_travel(household([person("y", 18)]))
    assert result.evaluation.status == "unknown"
