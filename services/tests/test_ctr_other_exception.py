"""The optional CTR student exception question (SSI 2021/249 reg 20(3)(c)-(j)), Glasgow pack.

`student-ctr-other-exception` is asked only when its answer can change the CTR outcome: a
full-time student whose CTR is still open (Glasgow, liable, not exempt, not already
claimed) with no UC award, not a lone parent and not already excepted by the child or
disability answers. Yes excepts (student income then counts as unmodelled), no excludes,
and a skipped or unanswered question leaves CTR unknown, never excluded.
"""

from __future__ import annotations

import pytest

from decision import profiles
from decision.assessment import Dependencies, _context, missing_questions, plan_requests
from decision.questions import next_question
from decision.rules import glasgow
from integration.policyengine import make_provider
from integration.sources.snapshots import SnapshotBandBills, SnapshotOffers
from tests.conftest import assert_contract

OTHER_CTR = "student-ctr-other-exception"
CTR = "council-tax-reduction"
UC = "universal-credit"
NO_SHARED = {
    "student-dependent-child": False,
    "student-disability-exception": False,
    "other-student-uc-exception": False,
}


def deps():
    return Dependencies(make_provider("off"), glasgow.load(), SnapshotBandBills(), SnapshotOffers())


def request(edit=None, answers=None, skipped=()):
    """Alex in a liable home: the flatmate works, so one adult is counted and CTR is open."""
    body = profiles.request("alex-all-student-flat", mode="live")
    facts = body["facts"]
    facts["people"][1] |= {"full_time_student": False, "age": 30}
    facts["answers"] = [
        {"question_id": q, "value": v}
        for q, v in (NO_SHARED if answers is None else answers).items()
    ]
    if edit:
        edit(facts)
    body["skipped_question_ids"] = list(skipped)
    return body


def asked(body):
    data = next_question(body, deps())["data"]
    return None if data["complete"] else data["question"]["id"]


def ctr_gate(body):
    return _context(body, deps()).evaluations[CTR]


def ctr_row(body):
    (row,) = [r for r in _context(body, deps()).reconciliations if r["entitlement_id"] == CTR]
    return row


# When it is asked


def test_asked_for_an_open_ctr_student_after_the_shared_exceptions():
    body = request()
    assert OTHER_CTR in missing_questions(body, deps())
    assert asked(body) == OTHER_CTR


def test_asked_after_the_child_and_disability_questions_not_before():
    body = request(answers={})
    assert OTHER_CTR in missing_questions(body, deps())
    assert asked(body) == "student-dependent-child"


def _uc_award(facts):
    facts["benefit_awards"] = [
        {"entitlement_id": UC, "status": "awarded", "person_id": None},
    ]


def _lone_parent(facts):
    facts["people"].append({"id": "kid", "age": 3, "relationship_to_applicant": "child"})


def _disability_yes(facts):
    facts["answers"] = [
        a for a in facts["answers"] if a["question_id"] != "student-disability-exception"
    ]
    facts["answers"].append({"question_id": "student-disability-exception", "value": True})


def _not_a_student(facts):
    facts["people"][0]["full_time_student"] = False


def _not_liable(facts):
    facts["council_tax"] = {"liable": False}


def _exempt(facts):
    facts["people"][1] |= {"full_time_student": True, "age": 20}


def _already_claimed(facts):
    facts["already_claimed_ids"] = [CTR]


@pytest.mark.parametrize(
    "edit",
    [
        _uc_award,
        _lone_parent,
        _disability_yes,
        _not_a_student,
        _not_liable,
        _exempt,
        _already_claimed,
    ],
    ids=[
        "uc-award",
        "lone-parent",
        "disability-yes",
        "not-a-student",
        "not-liable",
        "exempt-home",
        "ctr-already-claimed",
    ],
)
def test_never_asked_when_the_answer_cannot_change_ctr(edit):
    body = request(edit)
    assert OTHER_CTR not in missing_questions(body, deps())
    assert asked(body) != OTHER_CTR


def test_a_skipped_question_is_not_asked_again():
    assert asked(request(skipped=[OTHER_CTR])) != OTHER_CTR


# What each answer does


def test_yes_excepts_the_student_and_their_funding_is_then_asked():
    body = request(answers=NO_SHARED | {OTHER_CTR: True})
    assert ctr_gate(body).status == "pass"
    assert CTR in _context(body, deps()).disputed  # student income is unmodelled
    assert asked(body) == "student-funding-annual-pence"


def test_no_excludes_and_ctr_is_never_requested():
    body = request(answers=NO_SHARED | {OTHER_CTR: False})
    assert ctr_gate(body).status == "fail"
    row = ctr_row(body)
    assert (row["status"], row["adjusted_annual_pence"]) == ("overridden", 0)
    assert all("council_tax_reduction" not in r.outputs for r in plan_requests(body, deps()))


@pytest.mark.parametrize("skipped", [[OTHER_CTR], []], ids=["skipped", "unanswered"])
def test_skipped_or_unanswered_leaves_ctr_unknown_not_excluded(skipped):
    body = request(skipped=skipped)
    assert ctr_gate(body).status == "unknown"
    row = ctr_row(body)
    assert (row["status"], row["adjusted_annual_pence"]) == ("unresolved", None)
    assert CTR in _context(body, deps()).candidates  # still listed, never dropped as excluded


def test_not_liable_excludes_ctr_whatever_the_gate_says():
    body = request(_not_liable)
    assert ctr_gate(body).status == "unknown"  # the gate alone is still open
    row = ctr_row(body)
    assert (row["status"], row["adjusted_annual_pence"]) == ("overridden", 0)
    assert "not liable" in row["reason"]
    assert CTR not in _context(body, deps()).candidates


def test_served_as_an_optional_yes_no_question_through_the_api(client):
    body = request()
    del body["consent_hosted_calculation"]
    response = client.post("/v1/questions/next", json=body)
    question = assert_contract(response, "/v1/questions/next")["data"]["question"]
    assert question["id"] == OTHER_CTR
    assert (question["answer_type"], question["choices"], question["can_skip"]) == (
        "boolean",
        [],
        True,
    )
