"""Engine-pruned follow-up dialogue (ADR 0014): replay, settled and stale answers.

Every yes/no/skip path through each persona is walked exhaustively, then every earlier
answer on each finished path is changed, as a user editing an answer would. No PE runs.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import Mock

import pytest

from decision import profiles
from decision.answers import CTR_OTHER_EXCEPTIONS, NO_CTR_EXCEPTION, REGISTRY
from decision.assessment import Dependencies
from decision.household import Household
from decision.questions import _select, next_question, settle
from decision.rules import glasgow, standin
from integration.sources.standins import SyntheticBandBills, SyntheticOffers

SKIP = object()
FLATMATE = {
    "id": "pat",
    "age": 30,
    "full_time_student": False,
    "relationship_to_applicant": "other",
}
EXCEPTIONS = (
    "student-dependent-child",
    "student-disability-exception",
    "other-student-uc-exception",
)


def _persona(name: str, edit=None) -> dict[str, Any]:
    request = profiles.request(name, mode="live")
    request.pop("consent_hosted_calculation")
    request["facts"]["answers"] = []
    if edit:
        edit(request["facts"])
    return request


def _flatmate(facts):
    facts["people"].append(copy.deepcopy(FLATMATE))


def _awarded_with_flatmate(facts):
    _flatmate(facts)
    facts["benefit_awards"] = [{"entitlement_id": "universal-credit", "status": "awarded"}]
    facts["council_tax"] = {"liable": True, "current_ctr_annual_pence": 10_000}


def _claimed_with_flatmate(facts):
    _flatmate(facts)
    facts["already_claimed_ids"] = ["universal-credit", "council-tax-reduction"]


def _unknown_flatmate(facts):
    facts["people"].append({"id": "flatmate", "age": 25, "relationship_to_applicant": "other"})


def _sam_unknown(facts):
    facts["people"][1]["full_time_student"] = None
    facts["answers"] = [{"question_id": q, "value": False} for q in EXCEPTIONS]


PERSONAS = {
    **{name: (name, None) for name in profiles.PROFILES},
    "student-with-working-flatmate": ("alex-exceptions-unanswered", _flatmate),
    "student-uc-ctr-awarded": ("alex-exceptions-unanswered", _awarded_with_flatmate),
    "student-uc-ctr-claimed": ("alex-exceptions-unanswered", _claimed_with_flatmate),
    "student-council-other": ("alex-exceptions-unanswered", lambda f: f.update(council="OTHER")),
    "jamie-flatmate-unknown": ("jamie", _unknown_flatmate),
    "jamie-bill-unknown": ("jamie", lambda f: f.pop("council_tax_annual_pence")),
    # The exceptions are answered (other personas walk them), leaving the open route.
    "alex-sam-unknown": ("alex-all-student-flat", _sam_unknown),
}


@pytest.fixture(params=[glasgow, standin], ids=["glasgow", "standin"], scope="module")
def deps(request):
    return Dependencies(Mock(), request.param.load(), SyntheticBandBills(), SyntheticOffers())


def _options(question: dict[str, Any]) -> list[Any]:
    match question["answer_type"]:
        case "boolean":
            values = [True, False]
        case "integer":
            values = [1, 2] if question["unit"] == "count" else [0]
        case "choice":
            values = [question["choices"][0], question["choices"][-1]]
        case kind:
            raise AssertionError(f"no test values for {kind}")
    return values + [SKIP] if question["can_skip"] else values


def _with(request: dict[str, Any], question_id: str, value: Any) -> dict[str, Any]:
    request = copy.deepcopy(request)
    answers = [a for a in request["facts"]["answers"] if a["question_id"] != question_id]
    skipped = [q for q in request.get("skipped_question_ids", []) if q != question_id]
    if value is SKIP:
        skipped.append(question_id)
    else:
        answers.append({"question_id": question_id, "value": value})
    request["facts"]["answers"], request["skipped_question_ids"] = answers, skipped
    return request


def _supplied(request: dict[str, Any]) -> list[str]:
    answered = [a["question_id"] for a in request["facts"]["answers"] if a["value"] is not None]
    return answered + request.get("skipped_question_ids", [])


def _walk(request, deps, path=()):
    """Yield (request, path, data) for every state reachable by answering in order."""
    data = next_question(request, deps)["data"]
    yield request, path, data
    if data["complete"]:
        return
    question = data["question"]
    for value in _options(question):
        yield from _walk(_with(request, question["id"], value), deps, (*path, question["id"]))


def _assert_dialogue(request, deps):
    """The properties every request has, whatever order or staleness its answers have."""
    dialogue = settle(request, deps)
    dialogue_ids = {q.id for q in deps.rules.questions()}
    supplied = [q for q in _supplied(request) if q in dialogue_ids]
    assert sorted(supplied) == sorted(dialogue.settled + dialogue.stale)
    assert not set(dialogue.settled) & set(dialogue.stale)
    assert len(dialogue.settled) <= len(dialogue_ids)
    again = settle(dialogue.request, deps)
    assert (again.settled, again.stale, again.request) == (dialogue.settled, (), dialogue.request)
    # next_question asks this; the walk and named tests pin its settled and stale lists.
    if selected := _select(dialogue.request, deps, set(dialogue.settled)):
        assert selected[0].id not in supplied


def _edit(request, question_id):
    """Change one earlier answer: a skip becomes an answer, an answer a different one."""
    kind = REGISTRY[question_id].kind
    current = next(
        (a["value"] for a in request["facts"]["answers"] if a["question_id"] == question_id),
        SKIP,
    )
    if current is SKIP:
        return _with(request, question_id, True if kind == "boolean" else 2)
    return _with(request, question_id, not current if kind == "boolean" else SKIP)


@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_path_and_every_edit_settles_consistently(deps, persona):
    name, edit = PERSONAS[persona]
    start = _persona(name, edit)
    prefix = list(settle(start, deps).settled)
    leaves = 0
    for request, path, data in _walk(start, deps):
        # Answering in the order asked: nothing is stale and the path is the settled order.
        assert data["settled_question_ids"] == prefix + list(path)
        assert data["stale_question_ids"] == []
        assert len(prefix) + len(path) <= len(deps.rules.questions())
        if not data["complete"]:
            continue
        leaves += 1
        _assert_dialogue(request, deps)
        for question_id in prefix + list(path):  # an edit to any earlier answer
            _assert_dialogue(_edit(request, question_id), deps)
    assert leaves >= 1
    deps.provider.calculate.assert_not_called()


def test_every_dialogue_question_a_rule_reads_can_be_asked(deps, monkeypatch):
    # Replay only reaches questions that appear in some `missing`. A question a rule reads but
    # never asks would always be pruned as stale, even when its answer changes an outcome.
    read: set[str] = set()
    answer, answered = Household.answer, Household.answered

    def spy(method):
        def wrapped(self, question_id):
            read.add(question_id)
            return method(self, question_id)

        return wrapped

    monkeypatch.setattr(Household, "answer", spy(answer))
    monkeypatch.setattr(Household, "answered", spy(answered))
    asked: set[str] = set()
    for name, edit in PERSONAS.values():
        for _, _, data in _walk(_persona(name, edit), deps):
            if data["question"]:
                asked.add(data["question"]["id"])
    dialogue = {q.id for q in deps.rules.questions()}
    assert read & dialogue <= asked
    assert asked == dialogue


# Named regressions


def _request(name, answers, edit=None, skipped=()):
    request = _persona(name, edit)
    request["facts"]["answers"] = [{"question_id": q, "value": v} for q, v in answers]
    request["skipped_question_ids"] = list(skipped)
    return request


def _data(request, deps):
    return next_question(request, deps)["data"]


def test_redundant_true_keeps_the_first_and_prunes_the_second(deps):
    # Either exception alone lifts the UC exclusion. Leave-one-out would mark both stale.
    request = _request(
        "alex-exceptions-unanswered",
        [("student-dependent-child", True), ("student-disability-exception", True)],
    )
    data = _data(request, deps)
    assert data["settled_question_ids"] == ["student-dependent-child"]
    assert data["stale_question_ids"] == ["student-disability-exception"]


def test_changing_an_answer_back_asks_the_pruned_question_again(deps):
    request = _request(
        "alex-exceptions-unanswered",
        [("student-dependent-child", False), ("student-funding-annual-pence", 0)],
    )
    data = _data(request, deps)
    assert data["stale_question_ids"] == ["student-funding-annual-pence"]
    assert data["question"]["id"] == "student-disability-exception"


def test_an_edit_keeps_answers_that_still_apply(deps):
    # N-7: changing an early answer opens a new question but keeps independent later answers.
    broadband = [("broadband-current-monthly-pence", 3_000), ("broadband-exit-cost-pence", 0)]
    request = _request(
        "alex-exceptions-unanswered",
        [("student-dependent-child", False), ("student-funding-annual-pence", 0), *broadband],
    )
    data = _data(request, deps)
    assert data["question"]["id"] == "student-disability-exception"
    assert data["stale_question_ids"] == ["student-funding-annual-pence"]
    assert data["settled_question_ids"] == ["student-dependent-child", *(q for q, _ in broadband)]


def test_all_occupants_students_prunes_the_adult_count(deps):
    answers = [(q, False) for q in EXCEPTIONS] + [
        ("all-occupants-full-time-students", True),
        ("non-disregarded-adult-count", 2),
    ]
    request = _request("alex-all-student-flat", answers, PERSONAS["alex-sam-unknown"][1])
    data = _data(request, deps)
    assert data["stale_question_ids"] == ["non-disregarded-adult-count"]
    assert "all-occupants-full-time-students" in data["settled_question_ids"]


def test_a_typed_bill_prunes_the_band(deps):
    data = _data(_request("jamie", [("council-tax-band", "B")]), deps)
    assert data["stale_question_ids"] == ["council-tax-band"]
    assert data["question"]["id"] == "broadband-current-monthly-pence"


@pytest.mark.parametrize("persona", ["student-uc-ctr-awarded", "student-council-other"])
def test_exceptions_are_stale_when_no_candidate_needs_them(deps, persona):
    name, edit = PERSONAS[persona]
    request = _request(name, [(q, False) for q in EXCEPTIONS[:2]], edit, skipped=EXCEPTIONS[2:])
    data = _data(request, deps)
    assert data["settled_question_ids"] == []
    assert data["stale_question_ids"] == list(EXCEPTIONS)


def test_skipped_question_stays_unknown_and_is_never_reasked(deps):
    request = _request("alex-exceptions-unanswered", [], skipped=["student-dependent-child"])
    data = _data(request, deps)
    assert data["settled_question_ids"] == ["student-dependent-child"]
    assert data["question"]["id"] == "student-disability-exception"


def test_answers_outside_the_dialogue_and_null_answers_are_left_alone(deps):
    request = _request(
        "jamie",
        [("bus-eligible-spend-annual-pence", 10_000), ("student-dependent-child", None)],
    )
    dialogue = settle(request, deps)
    assert (dialogue.settled, dialogue.stale) == ((), ())
    assert dialogue.request["facts"]["answers"] == request["facts"]["answers"]


def test_settle_never_mutates_the_request(deps):
    request = _request("alex-all-student-flat", [(q, True) for q in EXCEPTIONS])
    before = copy.deepcopy(request)
    settle(request, deps)
    next_question(request, deps)
    assert request == before


def test_http_reports_settled_and_stale(client):
    from tests.conftest import assert_contract

    request = _request("jamie", [("council-tax-band", "B")])
    response = client.post("/v1/questions/next", json=request)
    data = assert_contract(response, "/v1/questions/next")["data"]
    assert data["settled_question_ids"] == []
    assert data["stale_question_ids"] == ["council-tax-band"]


# student-ctr-other-exception (Glasgow pack only, plan §3.6)

OTHER_CTR = "student-ctr-other-exception"
NO_SHARED = [(q, False) for q in EXCEPTIONS]


def _liable_alex(edit=None, answers=(), skipped=()):
    """Alex in a liable home: the flatmate works, so one adult is counted and CTR is open."""

    def liable(facts):
        facts["people"][1] |= {"full_time_student": False, "age": 30}
        if edit:
            edit(facts)

    return _request("alex-all-student-flat", [*NO_SHARED, *answers], liable, skipped)


@pytest.fixture
def glasgow_deps():
    return Dependencies(Mock(), glasgow.load(), SyntheticBandBills(), SyntheticOffers())


@pytest.mark.parametrize(
    "value", [CTR_OTHER_EXCEPTIONS[0], NO_CTR_EXCEPTION, SKIP], ids=["exception", "none", "skip"]
)
def test_ctr_exception_settles_while_ctr_is_open(glasgow_deps, value):
    request = _with(_liable_alex(), OTHER_CTR, value)
    data = _data(request, glasgow_deps)
    assert data["settled_question_ids"][-1] == OTHER_CTR
    assert data["stale_question_ids"] == []


def _not_a_student(facts):
    facts["people"][0]["full_time_student"] = False


def _ctr_awarded(facts):
    facts["council_tax"] = {"liable": True, "current_ctr_annual_pence": 10_000}


def _not_liable(facts):
    facts["council_tax"] = {"liable": False}


def _exempt_home(facts):
    facts["people"][1] |= {"full_time_student": True, "age": 20}


def _uc_awarded(facts):
    facts["benefit_awards"] = [{"entitlement_id": "universal-credit", "status": "awarded"}]


def _disability_yes(facts):
    for answer in facts["answers"]:
        if answer["question_id"] == "student-disability-exception":
            answer["value"] = True


@pytest.mark.parametrize(
    "edit",
    [_not_a_student, _ctr_awarded, _not_liable, _exempt_home, _uc_awarded, _disability_yes],
    ids=[
        "not-a-student",
        "ctr-awarded",
        "not-liable",
        "exempt-home",
        "uc-awarded",
        "exception-yes",
    ],
)
@pytest.mark.parametrize("value", [CTR_OTHER_EXCEPTIONS[0], NO_CTR_EXCEPTION, SKIP])
def test_ctr_exception_goes_stale_once_it_cannot_change_ctr(glasgow_deps, edit, value):
    answered = _with(_liable_alex(), OTHER_CTR, value)
    assert OTHER_CTR in _data(answered, glasgow_deps)["settled_question_ids"]
    edited = copy.deepcopy(answered)
    edit(edited["facts"])
    data = _data(edited, glasgow_deps)
    assert OTHER_CTR in data["stale_question_ids"]
    assert OTHER_CTR not in data["settled_question_ids"]
    assert (data["question"] or {}).get("id") != OTHER_CTR


def test_ctr_exception_still_applies_to_a_claimed_ctr(glasgow_deps):
    # #42: a claim in progress keeps its gate, which brackets the modelled amount.
    request = _with(_liable_alex(), OTHER_CTR, NO_CTR_EXCEPTION)
    request["facts"]["already_claimed_ids"] = ["council-tax-reduction"]
    data = _data(request, glasgow_deps)
    assert OTHER_CTR in data["settled_question_ids"]
    assert data["stale_question_ids"] == []
