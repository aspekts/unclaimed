"""Decision-impact ordering uses the existing pre-calculation gates, never a PE run."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import replace
from unittest.mock import Mock

import pytest

from decision import contract, profiles
from decision.assessment import (
    IMPACT_ORDER,
    Dependencies,
    assess,
    missing_questions,
    question_impacts,
)
from decision.questions import IMPACT_NOTES, next_question
from decision.rules import glasgow, standin
from decision.rules.loader import RULES_DIR, load_pack
from decision.rules.types import Evaluation, LiabilityRoute
from integration.policyengine import make_provider
from integration.sources.standins import SyntheticBandBills, SyntheticOffers
from tests.conftest import assert_contract

ROUTE_ROLE = "council_tax_route"
ROUTE_QUESTIONS = ("all-occupants-full-time-students", "non-disregarded-adult-count")


def _deps(pack):
    return Dependencies(Mock(), pack, SyntheticBandBills(), SyntheticOffers())


def route_rule(document):
    return next(r for r in document["rules"] if r["role"] == ROUTE_ROLE)


def edited_pack(module, tmp_path, edit, predicates=None):
    """A fixture copy of `module`'s committed pack with `edit` applied, loaded publicly."""
    document = json.loads((RULES_DIR / module.VERSION / "pack.json").read_text())
    edit(document)
    raw = (json.dumps(document, indent=2) + "\n").encode()
    (tmp_path / module.VERSION).mkdir()
    (tmp_path / module.VERSION / "pack.json").write_bytes(raw)
    entry = {"version": module.VERSION, "path": f"{module.VERSION}/pack.json"}
    entry["sha256"] = hashlib.sha256(raw).hexdigest()
    manifest = {"schema": "unclaimed.rule-manifest/1", "packs": [entry]}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return load_pack(module.VERSION, predicates or module.PREDICATES, tmp_path)


@pytest.fixture(params=[glasgow, standin], ids=["glasgow", "standin"])
def pack(request):
    return request.param


@pytest.fixture
def deps(pack):
    return _deps(pack.load())


def test_impact_order_is_explicit_and_covers_every_note():
    assert IMPACT_ORDER == ("changes_plan", "changes_amount", "completes_evidence")
    assert set(IMPACT_NOTES) == set(IMPACT_ORDER)
    question = contract.spec()["components"]["schemas"]["Question"]["properties"]
    assert question["decision_impact"]["enum"] == list(IMPACT_ORDER)


def test_amount_only_question(deps):
    request = profiles.request("jamie", mode="live")
    impacts = question_impacts(request, deps)
    assert impacts["broadband-current-monthly-pence"] == "changes_amount"
    assert impacts["broadband-exit-cost-pence"] == "changes_amount"
    assert set(impacts) == missing_questions(request, deps)
    deps.provider.calculate.assert_not_called()


def test_alex_student_exception_changes_plan(deps):
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["answers"] = []
    assert question_impacts(request, deps)["student-dependent-child"] == "changes_plan"
    question = next_question(request, deps)["data"]["question"]
    assert question["id"] == "student-dependent-child"
    assert question["decision_impact"] == "changes_plan"
    assert question["impact_note"] == IMPACT_NOTES["changes_plan"]
    deps.provider.calculate.assert_not_called()


STUDENT_EXCEPTIONS = (
    "student-dependent-child",
    "student-disability-exception",
    "other-student-uc-exception",
    "student-ctr-other-exception",  # Glasgow pack only
)
UC_AWARD = {"entitlement_id": "universal-credit", "status": "awarded"}


def _student(uc_awarded=False, ctr_awarded=False, flatmate=True):
    request = profiles.request("alex-exceptions-unanswered", mode="live")
    facts = request["facts"]
    if flatmate:  # a working adult keeps the home liable, so CTR stays a candidate
        facts["people"].append(
            {
                "id": "pat",
                "age": 30,
                "full_time_student": False,
                "relationship_to_applicant": "other",
            }
        )
    if uc_awarded:
        facts["benefit_awards"] = [dict(UC_AWARD)]
    if ctr_awarded:
        facts["council_tax"] = {"liable": True, "current_ctr_annual_pence": 10_000}
    return request


def _exceptions(impacts):
    return {q: i for q, i in impacts.items() if q in STUDENT_EXCEPTIONS}


def test_gate_is_not_asked_when_its_action_is_settled(deps):
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["answers"] = []
    request["facts"]["benefit_awards"] = [dict(UC_AWARD)]
    # CTR is excluded by the known exemption and UC is already awarded (Q1).
    assert _exceptions(question_impacts(request, deps)) == {}


def test_awarded_uc_and_ctr_ask_no_student_exception(deps):
    request = _student(uc_awarded=True, ctr_awarded=True)
    assert _exceptions(question_impacts(request, deps)) == {}
    question = next_question(request, deps)["data"]["question"]
    assert question["id"] == "broadband-current-monthly-pence"
    deps.provider.calculate.assert_not_called()


def test_awarded_ctr_asks_only_the_uc_exceptions(deps):
    impacts = _exceptions(question_impacts(_student(ctr_awarded=True), deps))
    uc_exceptions = set(STUDENT_EXCEPTIONS) - {"student-ctr-other-exception"}
    assert impacts == dict.fromkeys(uc_exceptions, "changes_plan")


def test_claimed_but_not_awarded_gates_only_complete_evidence(deps):
    # A claim in progress is no candidate, but its open gate still brackets the modelled
    # amount (#42), so its exceptions are asked after everything that could change the plan.
    request = _student()
    request["facts"]["already_claimed_ids"] = ["universal-credit", "council-tax-reduction"]
    impacts = _exceptions(question_impacts(request, deps))
    assert impacts and set(impacts.values()) == {"completes_evidence"}
    assert next_question(request, deps)["data"]["question"]["id"] not in impacts


@pytest.mark.parametrize("council", ["OTHER", "UNKNOWN"])
@pytest.mark.parametrize(
    "answers", [[], [("student-dependent-child", True)]], ids=["open", "funding"]
)
def test_uncovered_council_asks_nothing(deps, council, answers):
    # An exception answered yes would otherwise leave student funding open.
    request = _student(flatmate=False)
    request["facts"]["council"] = council
    request["facts"].pop("council_tax_annual_pence")
    request["facts"]["answers"] = [{"question_id": q, "value": v} for q, v in answers]
    assert question_impacts(request, deps) == {}
    assert next_question(request, deps)["data"] == {
        "complete": True,
        "question": None,
        "settled_question_ids": [],
        "stale_question_ids": [q for q, _ in answers],  # nothing is assessed, so none apply
    }
    deps.provider.calculate.assert_not_called()


def test_student_funding_and_bill_refine_amounts(deps):
    request = profiles.request("morgan-student-lone-parent", mode="live")
    request["facts"]["answers"] = request["facts"]["answers"][:1]
    assert question_impacts(request, deps)["student-funding-annual-pence"] == "changes_amount"
    request = profiles.request("jamie", mode="live")
    request["facts"].pop("council_tax_annual_pence", None)
    assert question_impacts(request, deps)["council-tax-band"] == "changes_amount"


def test_jamie_later_route_question_precedes_amount_and_flips_plan(pack, tmp_path):
    # A second adult with unknown student status makes SPD versus no relief an open route.
    request = profiles.request("jamie", mode="live")
    request["facts"]["people"].append(
        {"id": "flatmate", "age": 25, "relationship_to_applicant": "other"}
    )
    amount = "broadband-current-monthly-pence"
    gate = "non-disregarded-adult-count"

    def amount_first(document):
        document["questions"].sort(key=lambda q: (q["id"] != amount, q["id"] != gate))

    deps = _deps(edited_pack(pack, tmp_path, amount_first))
    order = [q.id for q in deps.rules.questions()]
    assert order.index(amount) < order.index(gate)
    question = next_question(request, deps)["data"]["question"]
    assert question["id"] == gate
    assert question["decision_impact"] == "changes_plan"
    deps.provider.calculate.assert_not_called()

    # Independent relief proves a real plan change without an unrecorded PE calculation.
    plans = []
    for count in (1, 2):
        answered = copy.deepcopy(request)
        answered["facts"].setdefault("answers", []).append({"question_id": gate, "value": count})
        result = assess(answered, replace(deps, provider=make_provider("off")))
        plans.append([a["entitlement_id"] for a in result["data"]["actions"]])
    assert "council-tax-relief" in plans[0]
    assert "council-tax-relief" not in plans[1]
    assert plans[0] != plans[1]


def _alex_with_unknown_flatmate(answered_exceptions: bool):
    # Sam's unknown student status brackets the route between SPD and the full exemption.
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["people"][1]["full_time_student"] = None
    if not answered_exceptions:
        request["facts"]["answers"] = []
    return request


def test_route_between_two_discounts_only_changes_amount(deps):
    # Alex's answered exceptions already rule out CTR, so SPD or exemption both keep relief
    # in the plan: only its size depends on the answer.
    impacts = question_impacts(_alex_with_unknown_flatmate(answered_exceptions=True), deps)
    assert {impacts[q] for q in ROUTE_QUESTIONS} == {"changes_amount"}


def test_exemption_end_of_route_changes_plan_while_ctr_is_available(deps):
    # With CTR still open, the exemption end would remove it: nothing would be left to reduce.
    impacts = question_impacts(_alex_with_unknown_flatmate(answered_exceptions=False), deps)
    assert {impacts[q] for q in ROUTE_QUESTIONS} == {"changes_plan"}


def test_unbounded_route_in_effect_is_an_open_gate(pack):
    # A route the predicate cannot bracket can end anywhere, including no relief.
    def unbounded(household, rule):
        evaluation = Evaluation("unknown", (rule.id,), "Unbounded.", ROUTE_QUESTIONS)
        return LiabilityRoute("none", "none", evaluation, rule.discounts())

    document = json.loads((RULES_DIR / pack.VERSION / "pack.json").read_text())
    predicates = {**pack.PREDICATES, route_rule(document)["id"]: unbounded}
    deps = _deps(load_pack(pack.VERSION, predicates))
    impacts = question_impacts(profiles.request("jamie", mode="live"), deps)
    assert {impacts[q] for q in ROUTE_QUESTIONS} == {"changes_plan"}


def test_unknown_bill_only_completes_evidence_when_route_disabled_by_dates(pack, tmp_path):
    # Outside its dates the route values neither relief nor CTR, so the band settles nothing.
    def expired_route(document):
        rule = route_rule(document)
        rule["effective_from"], rule["effective_to"] = "2025-04-01", "2026-03-31"

    request = profiles.request("jamie", mode="live")
    request["facts"].pop("council_tax_annual_pence", None)
    deps = _deps(edited_pack(pack, tmp_path, expired_route))
    impacts = question_impacts(request, deps)
    assert impacts["council-tax-band"] == "completes_evidence"
    assert not set(ROUTE_QUESTIONS) & set(impacts)  # a disabled rule asks nothing
    question = next_question(request, deps)["data"]["question"]
    assert question["decision_impact"] != "completes_evidence"  # it waits behind amounts
    deps.provider.calculate.assert_not_called()


def test_equal_impacts_keep_pack_order_and_skip_semantics(deps):
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["answers"] = []
    impacts = question_impacts(request, deps)
    gates = [q.id for q in deps.rules.questions() if impacts.get(q.id) == "changes_plan"]
    assert next_question(request, deps)["data"]["question"]["id"] == gates[0]
    request["skipped_question_ids"] = [gates[0]]
    assert next_question(request, deps)["data"]["question"]["id"] == gates[1]
    request["skipped_question_ids"] = list(impacts)
    data = next_question(request, deps)["data"]
    assert (data["complete"], data["question"], data["stale_question_ids"]) == (True, None, [])
    assert set(data["settled_question_ids"]) == set(impacts)


def test_http_question_impact_envelope(client):
    request = profiles.request("alex-all-student-flat", mode="live")
    request.pop("consent_hosted_calculation")
    request["facts"]["answers"] = []
    response = client.post("/v1/questions/next", json=request)
    assert response.status_code == 200
    body = assert_contract(response, "/v1/questions/next")
    assert set(body) == {
        "data",
        "errors",
        "degraded",
        "provenance",
        "engine_version",
        "snapshot_id",
    }
    assert body["errors"] == []
    assert body["data"]["complete"] is False
    question = body["data"]["question"]
    assert question["decision_impact"] == "changes_plan"
    assert question["impact_note"] == IMPACT_NOTES["changes_plan"]
