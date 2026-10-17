"""Privacy (ADR 0003): household values and postcodes never reach logs, errors or echoes.

Every route that accepts household facts or a postcode is driven with distinctive
sentinel values while all logging is captured at DEBUG, including the uvicorn, FastAPI,
Starlette and httpx loggers. Offline only: the postcodes.io resolver runs over a mock
transport. `Cache-Control: no-store` is asserted by `conftest.assert_contract`.
"""

from __future__ import annotations

import copy
import json
import logging
import warnings

import httpx
import pytest
from fastapi.testclient import TestClient

from decision.app import create_app
from decision.rate_limit import RateLimitConfig, RateLimiter
from integration.policyengine import AdapterError, make_provider
from integration.policyengine.providers import DisabledProvider
from integration.policyengine.types import FailureKind
from integration.sources.postcodes_io import GLASGOW_CITY_GSS, PostcodesIoResolver
from integration.sources.standins import SyntheticCouncilResolver
from tests.conftest import assert_contract

ASSESS, QUESTIONS, RESOLVE = "/v1/assessments", "/v1/questions/next", "/v1/councils/resolve"

# Distinctive values that appear nowhere else in the code, data or fixtures.
INCOME, RENT, COUNCIL_TAX, CAPITAL = 1_357_913, 864_297, 197_531, 2_468_013
PERSON_ID, ANSWER_TEXT, ISSUE = "zqxsentinel", "zqxanswer", "zqxissue"
POSTCODE = "ZX9 7QJ"
# Pence, their GBP renderings (PE works in pounds) and the postcode in each normal form.
SENTINELS = [
    *(str(p) for p in (INCOME, RENT, COUNCIL_TAX, CAPITAL)),
    *(f"{p / 100:.2f}" for p in (INCOME, RENT, COUNCIL_TAX, CAPITAL)),
    *(f"{p // 100:,}" for p in (INCOME, RENT, COUNCIL_TAX, CAPITAL)),
    PERSON_ID,
    ANSWER_TEXT,
    POSTCODE,
    POSTCODE.replace(" ", ""),
    POSTCODE.lower(),
    "ZX9%207QJ",
    "zx9%207qj",
    ISSUE,
]
LOGGERS = ["", "uvicorn", "uvicorn.error", "uvicorn.access", "fastapi", "starlette", "httpx"]
LOGGERS += ["httpcore", "asyncio", "py.warnings", "decision", "integration", "policyengine_uk"]


def facts(**overrides) -> dict:
    return {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": PERSON_ID,
                "age": 37,
                "full_time_student": False,
                "employment_income_annual_pence": INCOME,
                "relationship_to_applicant": "self",
            },
            {"id": f"{PERSON_ID}_child", "age": 6, "relationship_to_applicant": "child"},
        ],
        "rent_annual_pence": RENT,
        "council_tax_annual_pence": COUNCIL_TAX,
        "capital_pence": CAPITAL,
        **overrides,
    }


def request(**fact_overrides) -> dict:
    return {"assessment_date": "2026-10-17", "mode": "live", "facts": facts(**fact_overrides)}


@pytest.fixture
def logs(caplog):
    """Every record from every relevant logger at DEBUG, propagating or not, and every
    warning, whether or not the app routes warnings through logging."""
    caplog.set_level(logging.DEBUG)
    attached = []
    for name in LOGGERS:
        logger = logging.getLogger(name)
        caplog.set_level(logging.DEBUG, logger=name)
        if name and not logger.propagate:
            logger.addHandler(caplog.handler)
            attached.append(logger)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        caplog.warnings = caught
        yield caplog
    for logger in attached:
        logger.removeHandler(caplog.handler)


def leaked(text: str) -> list[str]:
    return [s for s in SENTINELS if s in text]


def captured_text(logs, capsys) -> str:
    out, err = capsys.readouterr()
    records = [logs.handler.format(r) for r in logs.records]
    # exc_text and args too: a formatter could print either.
    records += [f"{r.args!r} {r.exc_text or ''}" for r in logs.records]
    records += [f"{w.category.__name__}: {w.message}" for w in logs.warnings]
    return "\n".join([*records, out, err])


def make_client(provider=None, resolver=None) -> TestClient:
    app = create_app(
        provider or make_provider("fixture"),
        resolver=resolver or SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    return TestClient(app, raise_server_exceptions=False)


def postcodes_io(status: int = 200, raises: type[Exception] | None = None) -> PostcodesIoResolver:
    def handler(request: httpx.Request) -> httpx.Response:
        if raises is not None:
            # As httpx would: the exception carries the request, URL and all.
            raise raises(f"failed {request.url}", request=request)
        if status != 200:
            return httpx.Response(status, json={"status": status})
        body = {"country": "Scotland", "codes": {"admin_district": GLASGOW_CITY_GSS}}
        return httpx.Response(200, json={"status": 200, "result": body})

    transport = httpx.MockTransport(handler)
    return PostcodesIoResolver(httpx.Client(transport=transport, base_url="https://x"))


class LeakyProvider(DisabledProvider):
    """Fails with household values in its message, as a real model error might."""

    name = "leaky"

    def __init__(self, exc: Exception):
        super().__init__(make_provider("off").snapshot)
        self._exc = exc

    def calculate(self, _request):
        raise self._exc


def drive_everything(client: TestClient) -> list[httpx.Response]:
    """Valid, unknown-household and invalid requests on every household or postcode route."""
    answered = request(answers=[{"question_id": "zqx-unknown", "value": ANSWER_TEXT}])
    contradiction = request()
    contradiction["facts"]["people"][1]["relationship_to_applicant"] = "self"
    too_large = request()
    too_large["facts"]["people"][0]["employment_income_annual_pence"] = 999_999_999
    unknown_key = request()
    unknown_key["facts"]["people"][0][PERSON_ID] = INCOME
    duplicate = request()
    duplicate["facts"]["people"][1]["id"] = PERSON_ID
    bodies = [request(), answered, contradiction, too_large, unknown_key, duplicate]
    responses = []
    for path in (ASSESS, QUESTIONS):
        for body in bodies:
            responses.append(client.post(path, json=copy.deepcopy(body)))
        # Malformed and duplicate-key JSON with sentinels in the raw text.
        raw = json.dumps(request())
        for content in (raw[:-7], raw[:-1] + f', "facts": {{"rent_annual_pence": {RENT}}}}}'):
            responses.append(
                client.post(path, content=content, headers={"content-type": "application/json"})
            )
    for body in ({"postcode": POSTCODE}, {"postcode": POSTCODE.lower()}):
        responses.append(client.post(RESOLVE, json=body))
    responses.append(client.post(RESOLVE, json={"postcode": f"{POSTCODE} {PERSON_ID}"}))
    responses.append(client.post(RESOLVE, json={"postcode": POSTCODE, "extra": RENT}))
    return responses


@pytest.mark.parametrize(
    "resolver", [SyntheticCouncilResolver, postcodes_io], ids=["synthetic", "postcodes_io"]
)
def test_no_household_value_or_postcode_is_logged_or_printed(logs, capsys, resolver):
    with make_client(resolver=resolver()) as client:
        responses = drive_everything(client)
    assert {r.status_code for r in responses} >= {200, 400, 422}
    assert leaked(captured_text(logs, capsys)) == []


def test_postcode_is_never_echoed(logs, capsys):
    for resolver in (SyntheticCouncilResolver(), postcodes_io(), postcodes_io(404)):
        with make_client(resolver=resolver) as client:
            for body in ({"postcode": POSTCODE}, {"postcode": "g12 8qq"}):
                response = client.post(RESOLVE, json=body)
                assert_contract(response, RESOLVE)
                assert leaked(response.text) == []
                assert "G12" not in response.text.upper()
    with make_client(resolver=postcodes_io(503)) as client:
        response = client.post(RESOLVE, json={"postcode": POSTCODE})
    assert_contract(response, RESOLVE)
    assert leaked(response.text) == []
    assert leaked(captured_text(logs, capsys)) == []


@pytest.mark.parametrize("raises", [httpx.ConnectError, httpx.ReadTimeout])
def test_postcodes_io_transport_failure_keeps_the_postcode_private(logs, capsys, raises):
    with make_client(resolver=postcodes_io(raises=raises)) as client:
        response = client.post(RESOLVE, json={"postcode": POSTCODE})
    body = assert_contract(response, RESOLVE)
    assert body["data"]["manual_selection_required"] is True
    assert [e["code"] for e in body["errors"]] == ["SOURCE_UNAVAILABLE"]
    assert leaked(response.text) == []
    assert leaked(captured_text(logs, capsys)) == []


def test_error_responses_never_carry_household_values():
    with make_client() as client:
        responses = drive_everything(client)
    errors = [r for r in responses if r.status_code >= 400]
    assert len(errors) >= 12
    for response in errors:
        body = response.json()
        assert response.headers["cache-control"] == "no-store"
        assert body["data"] is None and body["errors"]
        assert leaked(response.text) == [], (response.status_code, body["errors"])


@pytest.mark.parametrize(
    "exc",
    [
        AdapterError(FailureKind.MALFORMED_OUTPUT, [f"{ISSUE} income {INCOME / 100:.2f}"]),
        AdapterError(FailureKind.UNAVAILABLE, [f"{ISSUE} person {PERSON_ID} rent {RENT}"]),
    ],
    ids=["malformed", "unavailable"],
)
def test_provider_failure_text_never_reaches_responses_or_logs(logs, capsys, exc):
    with make_client(provider=LeakyProvider(exc)) as client:
        for path in (ASSESS, QUESTIONS):
            response = client.post(path, json=request())
            assert response.status_code in {200, 503}
            assert_contract(response, path)
            # A success may return the client's own facts (e.g. the bill); never the issues.
            assert ISSUE not in response.text and PERSON_ID not in response.text
    assert leaked(captured_text(logs, capsys)) == []


def test_unexpected_exception_is_contained_and_logged_without_its_message(logs, capsys):
    """Starlette re-raises after a 500 handler so the server can log the traceback; a
    message built from household values would then reach the server log."""
    exc = RuntimeError(f"cannot value {PERSON_ID}: income {INCOME}, rent {RENT}")
    app = create_app(
        LeakyProvider(exc),
        resolver=SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    # raise_server_exceptions=True: anything escaping the app would reach uvicorn's logger.
    with TestClient(app, raise_server_exceptions=True) as client:
        response = client.post(ASSESS, json=request())
    body = assert_contract(response, ASSESS)
    assert response.status_code == 500
    assert [e["code"] for e in body["errors"]] == ["INTERNAL_ERROR"]
    assert leaked(response.text) == []
    text = captured_text(logs, capsys)
    assert leaked(text) == []
    assert "RuntimeError" in text  # the type is still diagnosable


def test_contained_500_survives_a_failure_to_build_its_envelope(logs, capsys, monkeypatch):
    def broken(_exc):
        raise RuntimeError(f"envelope failed for {PERSON_ID}")

    monkeypatch.setattr("decision.app.error_response", broken)
    app = create_app(
        LeakyProvider(RuntimeError(f"income {INCOME}")),
        resolver=SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    with TestClient(app, raise_server_exceptions=True) as client:
        response = client.post(ASSESS, json=request())
    body = assert_contract(response, ASSESS)
    assert response.status_code == 500
    assert [e["code"] for e in body["errors"]] == ["INTERNAL_ERROR"]
    assert leaked(response.text + captured_text(logs, capsys)) == []
