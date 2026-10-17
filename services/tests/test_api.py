"""HTTP behaviour: envelope, declared statuses, validation, redaction and honest mocks."""

from __future__ import annotations

import json

import pytest

from decision import contract, mocks
from decision.app import create_app
from integration.policyengine import make_provider
from tests.conftest import assert_contract

ASSESS = "/v1/assessments"
QUESTIONS = "/v1/questions/next"


def post(client, path, body, **headers):
    return client.post(
        path, content=json.dumps(body), headers={"content-type": "application/json", **headers}
    )


def details(response):
    return {(d["path"], d["message"]) for d in response.json()["errors"][0]["details"]}


# Successful routes


def test_offline_jamie_returns_the_synthetic_design_example(client, jamie_request):
    body = assert_contract(post(client, ASSESS, jamie_request), ASSESS)
    expected = contract.response_example(ASSESS, "post", 200, "jamie_design_only")
    assert body["data"] == expected["data"]
    assert body["degraded"] is True and body["errors"] == []
    assert body["engine_version"] == "0.1.0"


def test_live_mode_never_invents_money_for_arbitrary_facts(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["people"][0]["employment_income_annual_pence"] = 2_345_600
    data = assert_contract(post(client, ASSESS, jamie_request), ASSESS)["data"]
    assert data["headline"] == {"lower_pence": None, "upper_pence": None, "value_basis": "unknown"}
    assert data["actions"] == [] and data["reconciliations"] == []
    assert len(data["omitted_entitlement_ids"]) == 6
    assert data["council_tax_liability"]["baseline_annual_pence"] == 140000
    assert data["council_tax_liability"]["ctr_annual_pence"] is None


def test_live_mode_keeps_an_unknown_bill_unknown(client, jamie_request):
    jamie_request["mode"] = "live"
    del jamie_request["facts"]["council_tax_annual_pence"]
    data = assert_contract(post(client, ASSESS, jamie_request), ASSESS)["data"]
    assert data["council_tax_liability"]["baseline_annual_pence"] is None


def test_offline_mode_rejects_a_non_bundled_profile(client, jamie_request):
    jamie_request["facts"]["rent_annual_pence"] = 720001
    response = post(client, ASSESS, jamie_request)
    assert_contract(response, ASSESS)
    assert response.status_code == 422
    assert details(response) == {("/facts", "is not a bundled offline profile")}


def test_next_question_then_complete(client, jamie_request):
    del jamie_request["consent_hosted_calculation"]
    body = assert_contract(post(client, QUESTIONS, jamie_request), QUESTIONS)
    assert body["data"]["complete"] is False
    question_id = body["data"]["question"]["id"]

    jamie_request["skipped_question_ids"] = [question_id]
    body = assert_contract(post(client, QUESTIONS, jamie_request), QUESTIONS)
    assert body["data"] == {"complete": True, "question": None}


def test_catalogue_rule_and_health(client):
    assert assert_contract(client.get("/v1/entitlements"), "/v1/entitlements")["degraded"]
    rule_id = contract.response_example("/v1/rules/{id}", "get", 200)["data"]["id"]
    assert (
        assert_contract(client.get(f"/v1/rules/{rule_id}"), "/v1/rules/{id}")["data"]["id"]
        == rule_id
    )
    health = assert_contract(client.get("/v1/sources/health"), "/v1/sources/health")
    assert health["data"]["sources"] == [
        {"source_id": "policyengine", "status": "unknown", "checked_at": None, "version": "2.135.3"}
    ]
    assert health["degraded"] is True


def test_health_reports_a_disabled_provider_as_unavailable():
    from fastapi.testclient import TestClient

    with TestClient(create_app(make_provider("off"))) as client:
        body = assert_contract(client.get("/v1/sources/health"), "/v1/sources/health")
    assert body["data"]["sources"][0]["status"] == "unavailable"


# Transport errors


def test_wrong_media_type_is_415(client, jamie_request):
    response = client.post(
        ASSESS, content=json.dumps(jamie_request), headers={"content-type": "text/plain"}
    )
    assert_contract(response, ASSESS)
    assert response.status_code == 415


def test_charset_parameter_is_accepted(client, jamie_request):
    response = post(
        client, ASSESS, jamie_request, **{"content-type": "application/json; charset=utf-8"}
    )
    assert response.status_code == 200


@pytest.mark.parametrize("chunked", [False, True])
def test_body_over_64_kib_is_413(client, chunked):
    payload = b'{"pad":"' + b"x" * (64 * 1024) + b'"}'
    content = iter([payload]) if chunked else payload
    response = client.post(ASSESS, content=content, headers={"content-type": "application/json"})
    assert_contract(response, ASSESS)
    assert response.status_code == 413


@pytest.mark.parametrize(
    "raw",
    [b"{not json", b'{"mode":"live","mode":"offline_demo"}', b'{"x": NaN}', b"\xff\xfe"],
    ids=["syntax", "duplicate-key", "nan", "not-utf8"],
)
def test_malformed_json_is_400(client, raw):
    response = client.post(ASSESS, content=raw, headers={"content-type": "application/json"})
    assert_contract(response, ASSESS)
    assert response.status_code == 400


def test_get_routes_reject_query_parameters(client):
    for path, template in [
        ("/v1/entitlements?age=24", "/v1/entitlements"),
        ("/v1/sources/health?x=1", "/v1/sources/health"),
        ("/v1/rules/student-council-tax?rent=1", "/v1/rules/{id}"),
    ]:
        response = client.get(path)
        assert_contract(response, template)
        assert response.status_code == 400


def test_rule_id_pattern_and_absence(client):
    bad = client.get("/v1/rules/Not_Valid")
    assert_contract(bad, "/v1/rules/{id}")
    assert bad.status_code == 400
    missing = client.get("/v1/rules/no-such-rule")
    assert_contract(missing, "/v1/rules/{id}")
    assert missing.status_code == 404


def test_unknown_route_still_uses_envelope_and_no_store(client):
    response = client.get("/v1/nothing")
    assert response.status_code == 404
    assert response.headers["cache-control"] == "no-store"
    assert contract.schema_errors("ErrorEnvelope", response.json()) == []


def test_unexpected_failure_is_a_redacted_500(client, monkeypatch):
    def explode():
        raise RuntimeError("secret provider text jamie 1400000")

    monkeypatch.setattr(mocks, "entitlements", explode)
    response = client.get("/v1/entitlements")
    assert_contract(response, "/v1/entitlements")
    assert response.status_code == 500
    assert "secret" not in response.text and "1400000" not in response.text


# Schema and cross-field validation (422)


def assert_422(client, body, expected, path=ASSESS):
    response = post(client, path, body)
    assert_contract(response, path)
    assert response.status_code == 422
    assert expected <= details(response), details(response)
    return response


def test_schema_errors_are_redacted(client, jamie_request):
    jamie_request["facts"]["people"][0]["age"] = 987
    jamie_request["facts"]["people"][1]["nickname"] = "zebra-household-value"
    response = assert_422(
        client,
        jamie_request,
        {
            ("/facts/people/0/age", "is above the maximum"),
            ("/facts/people/1", "contains a property that is not allowed"),
        },
    )
    assert (
        "987" not in response.text
        and "zebra" not in response.text
        and "nickname" not in response.text
    )


def test_missing_required_property_names_the_field(client, jamie_request):
    del jamie_request["facts"]["council"]
    assert_422(client, jamie_request, {("/facts/council", "is required")})


def test_household_needs_exactly_one_self_and_unique_ids(client, jamie_request):
    people = jamie_request["facts"]["people"]
    people[1]["relationship_to_applicant"] = "self"
    people[1]["id"] = "jamie"
    assert_422(
        client,
        jamie_request,
        {
            ("/facts/people/1/id", "duplicates another person"),
            ("/facts/people/1/age", "is inconsistent with relationship"),
            ("/facts/people", "must contain exactly one self"),
        },
    )


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"question_id": "made-up-question", "value": True}, "is not a known question"),
        ({"question_id": "council-tax-liable", "value": "yes"}, "has the wrong type or range"),
        (
            {"question_id": "student-funding-annual-pence", "value": 12.5},
            "has the wrong type or range",
        ),
        ({"question_id": "caring-hours-weekly", "value": 169}, "has the wrong type or range"),
        ({"question_id": "council-tax-band", "value": "Z"}, "has the wrong type or range"),
        (
            {"question_id": "student-course-start", "value": "2026-02-30"},
            "has the wrong type or range",
        ),
        (
            {"question_id": "qualifying-benefit-id", "value": "lottery"},
            "has the wrong type or range",
        ),
    ],
)
def test_typed_answer_registry(client, jamie_request, answer, message):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [answer]
    path = "/facts/answers/0" if message == "is not a known question" else "/facts/answers/0/value"
    assert_422(client, jamie_request, {(path, message)})


def test_null_answer_means_unknown_and_is_accepted(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [
        {"question_id": "council-tax-liable", "value": None},
        {"question_id": "student-funding-annual-pence", "value": 120000.0},
    ]
    assert post(client, ASSESS, jamie_request).status_code == 200


def test_duplicate_answers_and_claimed_ids(client, jamie_request):
    jamie_request["mode"] = "live"
    facts = jamie_request["facts"]
    facts["answers"] = [{"question_id": "council-tax-liable", "value": True}] * 2
    facts["already_claimed_ids"] = ["child-benefit", "child-benefit", "free-money"]
    assert_422(
        client,
        jamie_request,
        {
            ("/facts/answers/1", "is a duplicate"),
            ("/facts/already_claimed_ids/1", "is a duplicate"),
            ("/facts/already_claimed_ids/2", "is not a known entitlement"),
        },
    )


def test_contradictory_answers(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [
        {"question_id": "all-occupants-full-time-students", "value": True},
        {"question_id": "non-disregarded-adult-count", "value": 2},
    ]
    assert_422(
        client,
        jamie_request,
        {
            ("/facts/answers/0/value", "contradicts facts.people"),
            ("/facts/answers/1/value", "exceeds the number of adults"),
        },
    )


def test_skipped_question_cannot_also_be_answered(client, jamie_request):
    del jamie_request["consent_hosted_calculation"]
    jamie_request["facts"]["answers"] = [{"question_id": "council-tax-liable", "value": True}]
    jamie_request["skipped_question_ids"] = ["council-tax-liable"]
    assert_422(client, jamie_request, {("/skipped_question_ids/0", "was also answered")}, QUESTIONS)


def test_unsupported_earnings_scenarios_are_rejected_not_ignored(client, jamie_request):
    jamie_request["earnings_scenarios_annual_pence"] = [0, 1_000_000]
    assert_422(
        client, jamie_request, {("/earnings_scenarios_annual_pence", "is not supported yet")}
    )
