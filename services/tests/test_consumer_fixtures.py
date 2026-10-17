"""Shared frontend fixtures in data/fixtures must match the contract and its invariants."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from decision import contract, mocks
from decision.invariants import assessment_errors

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"
SCHEMAS = {
    "jamie-request.json": "AssessmentRequest",
    "jamie-response-full.json": "AssessmentEnvelope",
    "jamie-response-degraded.json": "AssessmentEnvelope",
    "jamie-response-empty.json": "ErrorEnvelope",
}


def load(name: str):
    return json.loads((FIXTURES / name).read_text())


def test_every_fixture_has_a_declared_schema():
    assert sorted(p.name for p in FIXTURES.glob("*.json")) == sorted(SCHEMAS)


@pytest.mark.parametrize(("name", "schema"), SCHEMAS.items())
def test_fixture_matches_contract(name, schema):
    body = load(name)
    assert contract.schema_errors(schema, body) == []
    if schema == "AssessmentEnvelope":
        assert assessment_errors(body) == []


def test_request_fixture_is_the_bundled_offline_profile():
    assert load("jamie-request.json") == contract.request_example("/v1/assessments", "post")
    assert load("jamie-request.json")["facts"] in mocks.bundled_profiles()


def test_failure_fixtures_are_the_contract_examples():
    assessments = ("/v1/assessments", "post")
    assert load("jamie-response-degraded.json") == contract.response_example(
        *assessments, 200, "null_provider_output"
    )
    assert load("jamie-response-empty.json") == contract.response_example(*assessments, 503)


def test_full_fixture_is_labelled_synthetic():
    body = load("jamie-response-full.json")
    assert body["degraded"] is True
    assert {s["badge"] for s in body["data"]["sources"]} == {"synthetic"}
    assert body["data"]["ranking"]["calibrated"] is False


def test_mock_assessments_satisfy_invariants(jamie_request):
    live = copy.deepcopy(jamie_request) | {"mode": "live"}
    for request in (jamie_request, live):
        assert assessment_errors(mocks.assess(request)) == []


@pytest.mark.parametrize(
    ("edit", "path"),
    [
        (lambda b: b.update(degraded=False), "/degraded"),
        (
            lambda b: b["data"]["actions"][0]["source_ids"].append("ghost"),
            "/data/actions/0/source_ids/1",
        ),
        (
            lambda b: b["data"]["actions"][0].update(expected_first_year_value_pence=1),
            "/data/actions/0/expected_first_year_value_pence",
        ),
        (lambda b: b["data"]["actions"][1].update(rank=1), "/data/actions"),
        (lambda b: b["data"]["headline"].update(lower_pence=10**8), "/data/headline"),
        (
            lambda b: b["data"]["council_tax_liability"].update(ctr_annual_pence=10**8),
            "/data/council_tax_liability",
        ),
    ],
)
def test_invariant_violations_are_detected(edit, path):
    body = load("jamie-response-full.json")
    edit(body)
    assert path in {d.path for d in assessment_errors(body)}
