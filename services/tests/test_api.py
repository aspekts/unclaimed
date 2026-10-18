"""HTTP behaviour: envelope, declared statuses, validation, redaction and honest mocks."""

from __future__ import annotations

import copy
import json

import pytest
from fastapi.testclient import TestClient

from decision import contract, public_rules
from decision.app import create_app
from integration.policyengine import LocalProvider, load_snapshot, make_provider
from integration.sources.standins import SyntheticCouncilResolver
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


def test_offline_jamie_returns_the_calculated_plan(client, jamie_request):
    body = assert_contract(post(client, ASSESS, jamie_request), ASSESS)
    assert [a["entitlement_id"] for a in body["data"]["actions"]] == [
        "universal-credit",
        "scottish-child-payment",
        "council-tax-relief",
    ]
    # Sources behind the open sign-off items (#34-#36) keep it degraded, with no error.
    assert body["degraded"] is True and body["errors"] == []
    assert body["engine_version"] == "0.1.0"
    assert body["data"]["model_version"] == "2.135.3"


def test_local_deployment_keeps_samples_recorded_and_live_requests_local(
    monkeypatch, jamie_request
):
    local = LocalProvider(load_snapshot())
    recorded = make_provider("fixture")
    calls = []

    def calculate(request):
        calls.append(request)
        return recorded.calculate(request)

    monkeypatch.setattr(local, "warm", lambda: None)
    monkeypatch.setattr(local, "calculate", calculate)
    app = create_app(local, resolver=SyntheticCouncilResolver())
    with TestClient(app) as client:
        sample = assert_contract(post(client, ASSESS, jamie_request), ASSESS)
        assert calls == [], "bundled samples must not depend on local model availability"
        jamie_request["mode"] = "live"
        live = assert_contract(post(client, ASSESS, jamie_request), ASSESS)
    assert len(calls) > 0, "manual assessments must use the selected local model"
    assert live["errors"] == sample["errors"] == []
    assert live["data"]["headline"] == sample["data"]["headline"]


def test_live_mode_never_invents_money_for_arbitrary_facts(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["people"][0]["employment_income_annual_pence"] = 2_345_600
    body = assert_contract(post(client, ASSESS, jamie_request), ASSESS)
    data = body["data"]
    # No recording exists for this household: the model fails as an adapter error, the
    # PE claims are omitted and only independent own-rule results survive.
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]
    assert body["degraded"] is True
    assert data["omitted_entitlement_ids"] == [
        "council-tax-reduction",
        "scottish-child-payment",
        "universal-credit",
    ]
    assert data["model_version"] is None
    assert {a["entitlement_id"] for a in data["actions"]} <= {
        "council-tax-relief",
        "broadband-social-tariff",
        "young-persons-free-bus",
    }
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
    asked = []
    while True:
        body = assert_contract(post(client, QUESTIONS, jamie_request), QUESTIONS)
        if body["data"]["complete"]:
            assert body["data"]["question"] is None
            break
        asked.append(body["data"]["question"]["id"])
        jamie_request["skipped_question_ids"] = list(asked)
    # Jamie's gates are settled; only the broadband amounts remain open.
    assert asked == ["broadband-current-monthly-pence", "broadband-exit-cost-pence"]


def test_catalogue_rule_and_health(client):
    # The catalogue includes the sources behind the open sign-off items (#34-#36).
    entitlements = assert_contract(client.get("/v1/entitlements"), "/v1/entitlements")
    assert entitlements["degraded"] is True
    rule_id = "council-tax-liability-route"
    assert (
        assert_contract(client.get(f"/v1/rules/{rule_id}"), "/v1/rules/{id}")["data"]["id"]
        == rule_id
    )
    health = assert_contract(client.get("/v1/sources/health"), "/v1/sources/health")
    assert health["data"]["sources"][0] == {
        "source_id": "policyengine",
        "status": "unknown",
        "checked_at": None,
        "version": "2.135.3",
    }
    # Committed official snapshots are available; geography is the test's synthetic resolver.
    assert {s["source_id"]: s["status"] for s in health["data"]["sources"][1:]} == {
        "gov-scot-council-tax-by-band-2026-27": "available",
        "ofcom-social-tariffs": "available",
        "synthetic-geography": "unknown",
    }
    assert health["degraded"] is True


def test_health_reports_a_disabled_provider_as_unavailable():
    from fastapi.testclient import TestClient

    with TestClient(create_app(make_provider("off"))) as client:
        body = assert_contract(client.get("/v1/sources/health"), "/v1/sources/health")
    assert body["data"]["sources"][0]["status"] == "unavailable"


@pytest.mark.parametrize(
    ("status", "degraded"),
    [("available", False), ("stale", True), ("unavailable", True), ("unknown", True)],
)
def test_health_degrades_when_a_decision_source_is_not_available(status, degraded):
    from fastapi.testclient import TestClient

    from integration.policyengine import Health

    class Resolver:
        def health(self):
            return {"source_id": "geo", "status": status, "checked_at": None, "version": None}

    # The fixture provider reports `unknown`; mark it available so only the resolver decides.
    provider = make_provider("fixture")
    provider.health = lambda: Health("available", provider.snapshot.model_version)
    with TestClient(create_app(provider, resolver=Resolver())) as client:
        body = assert_contract(client.get("/v1/sources/health"), "/v1/sources/health")
    assert body["degraded"] is degraded
    assert {"source_id": "geo", "status": status, "checked_at": None, "version": None} in body[
        "data"
    ]["sources"]


def test_health_entries_expose_only_public_fields(client):
    sources = client.get("/v1/sources/health").json()["data"]["sources"]
    assert all(set(s) == {"source_id", "status", "checked_at", "version"} for s in sources)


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

    monkeypatch.setattr(public_rules, "entitlements", explode)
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


ISSUE_38_IDS = [
    "student-limited-capability-before-course",
    "scp-income-based-jsa-held",
    "scp-claimant-sole-named-benefit",
]


@pytest.mark.parametrize("question_id", ISSUE_38_IDS)
def test_issue_38_boolean_answers_are_accepted(client, jamie_request, question_id):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [{"question_id": question_id, "value": True}]
    assert post(client, ASSESS, jamie_request).status_code == 200


@pytest.mark.parametrize("question_id", ISSUE_38_IDS)
def test_issue_38_answers_must_be_boolean(client, jamie_request, question_id):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [{"question_id": question_id, "value": "yes"}]
    assert_422(client, jamie_request, {("/facts/answers/0/value", "has the wrong type or range")})


@pytest.mark.parametrize("question_id", ["student-lone-parent", "scp-qualifying-benefit-held"])
def test_unagreed_issue_38_ids_stay_unregistered(client, jamie_request, question_id):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [{"question_id": question_id, "value": True}]
    assert_422(client, jamie_request, {("/facts/answers/0", "is not a known question")})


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


# Request bounds, read from api/openapi.yaml


def schema_property(schema, name):
    return contract.spec()["components"]["schemas"][schema]["properties"][name]


MAX_PEOPLE = schema_property("Facts", "people")["maxItems"]


@pytest.mark.parametrize("size", [MAX_PEOPLE, MAX_PEOPLE + 1], ids=["at-limit", "over-limit"])
def test_household_size_limit(client, jamie_request, size):
    jamie_request["mode"] = "live"
    people = jamie_request["facts"]["people"]
    people += [
        {"id": f"adult_{i}", "age": 30, "relationship_to_applicant": "other"}
        for i in range(size - len(people))
    ]
    response = post(client, ASSESS, jamie_request)
    assert_contract(response, ASSESS)
    if size > MAX_PEOPLE:
        assert response.status_code == 422
        assert details(response) == {("/facts/people", "has too many items")}
    else:
        assert response.status_code == 200


def set_pointer(document, pointer, value):
    """Set a JSON-pointer location, creating missing objects on the way."""
    *parents, leaf = pointer.removeprefix("/").split("/")
    for part in parents:
        if isinstance(document, list):
            document = document[int(part)]
        else:
            document = document.setdefault(part, {})
    document[leaf] = value


# (schema, property, JSON pointer of the value, facts it needs to be otherwise valid)
MONEY = [
    ("Person", "employment_income_annual_pence", "/facts/people/0/", {}),
    ("Facts", "rent_annual_pence", "/facts/", {}),
    ("Facts", "council_tax_annual_pence", "/facts/", {}),
    ("Facts", "capital_pence", "/facts/", {}),
    (
        "BenefitAward",
        "current_annual_pence",
        "/facts/benefit_awards/0/",
        {"benefit_awards": [{"entitlement_id": "child-benefit", "status": "awarded"}]},
    ),
    # The gross bill is at its maximum too, so only the schema bound is under test.
    (
        "CouncilTaxFacts",
        "current_bill_annual_pence",
        "/facts/council_tax/",
        {"council_tax_annual_pence": 100_000_000},
    ),
    (
        "CouncilTaxFacts",
        "current_ctr_annual_pence",
        "/facts/council_tax/",
        {"council_tax_annual_pence": 100_000_000},
    ),
    ("BroadbandFacts", "current_monthly_pence", "/facts/broadband/", {}),
    ("BroadbandFacts", "exit_cost_pence", "/facts/broadband/", {}),
    (
        "BusTravel",
        "eligible_spend_annual_pence",
        "/facts/bus_travel/0/",
        {"bus_travel": [{"person_id": "child"}]},
    ),
]


@pytest.fixture(params=MONEY, ids=[m[1] for m in MONEY])
def money(request, jamie_request):
    """A request whose monetary fact sits `offset` pence above its schema maximum."""
    schema, name, parent, setup = request.param

    def build(offset):
        body = copy.deepcopy(jamie_request)
        body["mode"] = "live"
        body["facts"] |= copy.deepcopy(setup)
        set_pointer(body, parent + name, schema_property(schema, name)["maximum"] + offset)
        return body, parent + name

    return build


def test_monetary_amount_over_the_limit_is_422(client, money):
    body, pointer = money(1)
    assert_422(client, body, {(pointer, "is above the maximum")})


def test_monetary_amount_at_the_limit_is_accepted(client, money):
    body, _ = money(0)
    response = post(client, ASSESS, body)
    assert_contract(response, ASSESS)
    assert response.status_code == 200, details(response)


def test_pence_answer_over_the_registry_limit_is_422(client, jamie_request):
    from decision.answers import REGISTRY

    question = "broadband-current-monthly-pence"
    limit = REGISTRY[question].maximum
    jamie_request["mode"] = "live"
    jamie_request["facts"]["answers"] = [{"question_id": question, "value": limit}]
    assert post(client, ASSESS, jamie_request).status_code == 200
    jamie_request["facts"]["answers"] = [{"question_id": question, "value": limit + 1}]
    assert_422(client, jamie_request, {("/facts/answers/0/value", "has the wrong type or range")})


# Q5 facts (docs/prd/facts-contract.md)


def test_q5_objects_are_accepted(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"] |= {
        "benefit_awards": [
            {
                "entitlement_id": "child-benefit",
                "status": "awarded",
                "current_annual_pence": 140660,
            },
            {"entitlement_id": "scottish-child-payment", "status": "pending", "person_id": "child"},
        ],
        "council_tax": {"liable": True, "existing_route": "none", "current_ctr_annual_pence": None},
        "broadband": {"current_monthly_pence": 3000, "exit_cost_pence": 0, "offer_id": None},
        "bus_travel": [{"person_id": "child", "card_status": "none"}],
    }
    assert post(client, ASSESS, jamie_request).status_code == 200


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        (
            {"benefit_awards": [{"entitlement_id": "scottish-child-payment", "status": "awarded"}]},
            ("/facts/benefit_awards/0/person_id", "is required"),
        ),
        (
            {
                "benefit_awards": [
                    {
                        "entitlement_id": "scottish-child-payment",
                        "status": "awarded",
                        "person_id": "jamie",
                    }
                ]
            },
            ("/facts/benefit_awards/0/person_id", "must reference a child"),
        ),
        (
            {
                "benefit_awards": [
                    {
                        "entitlement_id": "universal-credit",
                        "status": "pending",
                        "current_annual_pence": 5,
                    }
                ]
            },
            ("/facts/benefit_awards/0/current_annual_pence", "requires status awarded"),
        ),
        (
            {"benefit_awards": [{"entitlement_id": "universal-credit", "status": "awarded"}] * 2},
            ("/facts/benefit_awards/1", "is a duplicate"),
        ),
        (
            {
                "benefit_awards": [
                    {
                        "entitlement_id": "universal-credit",
                        "status": "awarded",
                        "effective_from": "2026-10-01",
                        "effective_to": "2026-09-01",
                    }
                ]
            },
            ("/facts/benefit_awards/0/effective_to", "is before the start date"),
        ),
        (
            {
                "already_claimed_ids": ["universal-credit"],
                "benefit_awards": [{"entitlement_id": "universal-credit", "status": "not_awarded"}],
            },
            ("/facts/benefit_awards/0/status", "contradicts already_claimed_ids"),
        ),
        (
            {"council_tax": {"existing_route": "exempt", "current_bill_annual_pence": 100}},
            ("/facts/council_tax/current_bill_annual_pence", "contradicts an exemption"),
        ),
        (
            {"council_tax": {"current_ctr_annual_pence": 140001}},
            ("/facts/council_tax/current_ctr_annual_pence", "exceeds council_tax_annual_pence"),
        ),
        (
            {"bus_travel": [{"person_id": "ghost"}]},
            ("/facts/bus_travel/0/person_id", "does not reference a person"),
        ),
        (
            {
                "broadband": {"current_monthly_pence": 3000},
                "answers": [{"question_id": "broadband-current-monthly-pence", "value": 2000}],
            },
            ("/facts/answers/0/value", "contradicts facts.broadband"),
        ),
        (
            {
                "bus_travel": [{"person_id": "child", "eligible_spend_annual_pence": 1000}],
                "answers": [{"question_id": "bus-eligible-spend-annual-pence", "value": 1000}],
            },
            ("/facts/answers/0/value", "contradicts facts.bus_travel"),
        ),
    ],
)
def test_q5_contradictions_are_422(client, jamie_request, facts, expected):
    jamie_request["mode"] = "live"
    jamie_request["facts"] |= facts
    assert_422(client, jamie_request, {expected})


def test_q5_unknown_key_is_rejected(client, jamie_request):
    jamie_request["mode"] = "live"
    jamie_request["facts"]["broadband"] = {"advertised_price_pence": 1}
    assert_422(
        client, jamie_request, {("/facts/broadband", "contains a property that is not allowed")}
    )


# Q1 council resolution

RESOLVE = "/v1/councils/resolve"


def test_postcode_resolves_without_echo(client):
    response = post(client, RESOLVE, {"postcode": "G12 8QQ"})
    body = assert_contract(response, RESOLVE)
    assert body["data"] == {
        "council": "GLASGOW_CITY",
        "supported": True,
        "manual_selection_required": False,
    }
    assert body["degraded"] is True  # synthetic stand-in
    assert "G12" not in response.text and "8QQ" not in response.text


def test_unmatched_or_other_council_needs_manual_selection(client):
    for postcode in ("AB1 2CD", "EH1 1YZ"):
        data = assert_contract(post(client, RESOLVE, {"postcode": postcode}), RESOLVE)["data"]
        assert data["manual_selection_required"] is True and data["supported"] is False


def test_invalid_postcode_is_a_redacted_422(client):
    response = assert_422(
        client, {"postcode": "not a postcode"}, {("/postcode", "is too long")}, RESOLVE
    )
    assert "not a postcode" not in response.text


def test_resolver_failure_falls_back_to_manual_selection(jamie_request):
    from fastapi.testclient import TestClient

    from integration.sources.types import SourceError, SourceFailure

    class Down:
        def resolve(self, postcode):
            raise SourceError(SourceFailure.UNAVAILABLE)

        def health(self):
            return {
                "source_id": "down",
                "status": "unavailable",
                "checked_at": None,
                "version": None,
            }

    with TestClient(create_app(make_provider("fixture"), resolver=Down())) as c:
        body = assert_contract(post(c, RESOLVE, {"postcode": "G12 8QQ"}), RESOLVE)
    assert body["data"]["manual_selection_required"] is True
    assert [e["code"] for e in body["errors"]] == ["SOURCE_UNAVAILABLE"]


# Q4 question types


def test_integer_questions_carry_unit_and_bounds(client, jamie_request):
    del jamie_request["consent_hosted_calculation"]
    question = assert_contract(post(client, QUESTIONS, jamie_request), QUESTIONS)["data"][
        "question"
    ]
    assert question["answer_type"] == "integer"
    assert (question["unit"], question["minimum"], question["maximum"]) == ("pence", 0, 100_000_000)


def test_student_gate_is_asked_before_amounts(client):
    from decision import profiles

    request = profiles.request("alex-all-student-flat", mode="live")
    del request["consent_hosted_calculation"]
    request["facts"]["answers"] = []
    question = assert_contract(post(client, QUESTIONS, request), QUESTIONS)["data"]["question"]
    assert question["id"] == "student-dependent-child"
    assert question["answer_type"] == "boolean"


@pytest.mark.parametrize(
    "edit",
    [
        lambda facts: facts.update(
            benefit_awards=[{"entitlement_id": "universal-credit", "status": "awarded"}]
        ),
        lambda facts: facts.update(council="OTHER"),
    ],
    ids=["uc-awarded", "council-not-covered"],
)
def test_gates_that_cannot_change_the_plan_are_not_asked(client, edit):
    from decision import profiles

    request = profiles.request("alex-all-student-flat", mode="live")
    del request["consent_hosted_calculation"]
    request["facts"]["answers"] = []
    edit(request["facts"])  # CTR is already excluded by the all-student exemption
    asked = []
    while True:
        data = assert_contract(post(client, QUESTIONS, request), QUESTIONS)["data"]
        if data["complete"]:
            break
        asked.append(data["question"]["id"])
        request["skipped_question_ids"] = list(asked)
    exceptions = {"student-dependent-child", "student-disability-exception"}
    exceptions |= {"other-student-uc-exception", "student-ctr-other-exception"}
    assert not exceptions & set(asked)
