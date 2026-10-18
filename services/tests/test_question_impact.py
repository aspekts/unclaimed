"""Decision-impact ordering uses the existing pre-calculation gates, never a PE run."""

from __future__ import annotations

import copy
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
from integration.policyengine import make_provider
from integration.sources.standins import SyntheticBandBills, SyntheticOffers
from tests.conftest import assert_contract


@pytest.fixture(params=[glasgow.load, standin.load])
def deps(request):
    return Dependencies(Mock(), request.param(), SyntheticBandBills(), SyntheticOffers())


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


def test_gate_only_settles_evidence_when_action_already_in_baseline(deps):
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["answers"] = []
    request["facts"]["already_claimed_ids"] = ["universal-credit"]
    # CTR is excluded by the known exemption; UC is already in progress.
    assert question_impacts(request, deps)["student-dependent-child"] == "completes_evidence"


def test_student_funding_and_bill_refine_amounts(deps):
    request = profiles.request("morgan-student-lone-parent", mode="live")
    request["facts"]["answers"] = request["facts"]["answers"][:1]
    assert question_impacts(request, deps)["student-funding-annual-pence"] == "changes_amount"
    request = profiles.request("jamie", mode="live")
    request["facts"].pop("council_tax_annual_pence", None)
    assert question_impacts(request, deps)["council-tax-band"] == "changes_amount"


def test_jamie_later_route_question_precedes_amount_and_flips_plan(deps):
    # A second adult with unknown student status makes SPD versus no relief an open route.
    request = profiles.request("jamie", mode="live")
    request["facts"]["people"].append(
        {"id": "flatmate", "age": 25, "relationship_to_applicant": "other"}
    )
    pack = copy.copy(deps.rules)
    amount = "broadband-current-monthly-pence"
    gate = "non-disregarded-adult-count"
    pack._questions = tuple(sorted(pack.questions(), key=lambda q: (q.id != amount, q.id != gate)))
    deps = replace(deps, rules=pack)
    assert [q.id for q in pack.questions()].index(amount) < [q.id for q in pack.questions()].index(
        gate
    )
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


def test_equal_impacts_keep_pack_order_and_skip_semantics(deps):
    request = profiles.request("alex-all-student-flat", mode="live")
    request["facts"]["answers"] = []
    impacts = question_impacts(request, deps)
    gates = [q.id for q in deps.rules.questions() if impacts.get(q.id) == "changes_plan"]
    assert next_question(request, deps)["data"]["question"]["id"] == gates[0]
    request["skipped_question_ids"] = [gates[0]]
    assert next_question(request, deps)["data"]["question"]["id"] == gates[1]
    request["skipped_question_ids"] = list(impacts)
    assert next_question(request, deps)["data"] == {"complete": True, "question": None}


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
