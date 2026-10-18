"""postcodes.io resolver (issue #9): failure paths, Glasgow GSS and postcode privacy.

Offline only: every lookup runs over httpx.MockTransport. The postcode is distinctive so a
leak into a log, error, result, health entry or resolver state is unmistakable.
"""

from __future__ import annotations

import contextlib
import logging
import traceback

import httpx
import pytest
from fastapi.testclient import TestClient

from decision.app import create_app
from decision.rate_limit import RateLimitConfig, RateLimiter
from integration.policyengine import make_provider
from integration.sources.postcodes_io import GLASGOW_CITY_GSS, PostcodesIoResolver
from integration.sources.types import SourceError, SourceFailure

POSTCODE = "G12 8QQ"
POSTCODE_FORMS = ("G12 8QQ", "G128QQ", "g12 8qq", "G12%208QQ")
OTHER_COUNCIL_GSS = "S12000036"  # City of Edinburgh


def found(code, country="Scotland", name=None):
    result = {"country": country, "admin_district": name, "codes": {"admin_district": code}}
    return httpx.Response(200, json={"status": 200, "result": result})


def build(*responses) -> tuple[PostcodesIoResolver, list[httpx.Request]]:
    """A resolver replaying `responses` in order; an Exception item is raised as httpx would."""
    queue, requests = list(responses), []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://x")
    return PostcodesIoResolver(client), requests


def unreachable(exc_type: type[httpx.TransportError]) -> httpx.TransportError:
    return exc_type(f"failed https://x/postcodes/{POSTCODE.replace(' ', '')}")


def leaked(text: str) -> bool:
    return any(form.lower() in text.lower() for form in POSTCODE_FORMS)


def printed(error: BaseException) -> str:
    """What a traceback or logger.exception would show, chained exceptions included."""
    return "".join([*traceback.format_exception(error), *getattr(error, "issues", [])])


# Glasgow, other council, no match


def test_glasgow_is_matched_on_the_gss_code_whatever_the_country_says():
    resolver, _ = build(found(GLASGOW_CITY_GSS, country="England"))
    assert resolver.resolve(POSTCODE).council == "GLASGOW_CITY"


def test_a_glasgow_name_on_another_gss_code_is_not_glasgow():
    resolver, _ = build(found(OTHER_COUNCIL_GSS, name="Glasgow City"))
    assert resolver.resolve(POSTCODE).council == "OTHER"


def test_another_council_is_other_not_glasgow():
    resolver, _ = build(found(OTHER_COUNCIL_GSS))
    assert resolver.resolve("EH1 1YZ").council == "OTHER"


def test_a_near_miss_gss_code_is_not_glasgow():
    resolver, _ = build(found(GLASGOW_CITY_GSS.lower()))
    assert resolver.resolve(POSTCODE).council == "OTHER"


def test_a_match_with_no_country_is_unknown():
    resolver, _ = build(found(OTHER_COUNCIL_GSS, country=None))
    assert resolver.resolve("EH1 1YZ").council == "UNKNOWN"


def test_no_match_is_unknown_and_not_a_source_failure():
    resolver, requests = build(httpx.Response(404, json={"status": 404}))
    assert resolver.resolve("ZZ1 1ZZ").council == "UNKNOWN"
    assert len(requests) == 1  # a 404 is final: no retry
    assert resolver.health()["status"] == "available"


def test_resolution_carries_the_source_with_a_lookup_time():
    resolver, _ = build(found(GLASGOW_CITY_GSS))
    source = resolver.resolve(POSTCODE).source
    assert source["id"] == "postcodes-io"
    assert source["role"] == "decision_data"
    assert source["last_checked_at"] is not None


# Failure: timeout, outage, malformed


@pytest.mark.parametrize("exc_type", [httpx.ReadTimeout, httpx.ConnectTimeout, httpx.ConnectError])
def test_transport_failure_twice_is_unavailable_after_one_retry(exc_type):
    resolver, requests = build(unreachable(exc_type), unreachable(exc_type))
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    assert caught.value.kind is SourceFailure.UNAVAILABLE
    assert len(requests) == 2
    assert resolver.health()["status"] == "unavailable"


def test_a_timeout_that_recovers_on_the_retry_resolves():
    resolver, requests = build(unreachable(httpx.ReadTimeout), found(GLASGOW_CITY_GSS))
    assert resolver.resolve(POSTCODE).council == "GLASGOW_CITY"
    assert len(requests) == 2


@pytest.mark.parametrize("status", [429, 500, 502, 503, 504])
def test_transient_status_twice_is_unavailable(status):
    resolver, requests = build(httpx.Response(status), httpx.Response(status))
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    assert caught.value.kind is SourceFailure.UNAVAILABLE
    assert len(requests) == 2


@pytest.mark.parametrize("status", [400, 401, 403, 418])
def test_unexpected_status_is_malformed_and_not_retried(status):
    resolver, requests = build(httpx.Response(status))
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    assert caught.value.kind is SourceFailure.MALFORMED
    assert len(requests) == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="<html>not json</html>"),
        httpx.Response(200, json={"status": 200}),
        httpx.Response(200, json={"status": 200, "result": None}),
        httpx.Response(200, json={"status": 200, "result": {"country": "Scotland"}}),
        httpx.Response(200, json={"status": 200, "result": {"country": "Scotland", "codes": None}}),
        httpx.Response(200, json=["unexpected"]),
    ],
    ids=["html", "no-result", "null-result", "no-codes", "null-codes", "list"],
)
def test_malformed_payload_is_a_typed_failure(response):
    resolver, _ = build(response)
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    assert caught.value.kind is SourceFailure.MALFORMED
    assert resolver.health()["status"] == "unavailable"


# No cache: every resolve is a fresh lookup


def test_a_repeat_lookup_is_not_served_from_a_cache():
    resolver, requests = build(found(GLASGOW_CITY_GSS), found(OTHER_COUNCIL_GSS))
    assert resolver.resolve(POSTCODE).council == "GLASGOW_CITY"
    assert resolver.resolve(POSTCODE).council == "OTHER"  # the second answer comes from upstream
    assert len(requests) == 2


def test_the_resolver_keeps_no_container_that_could_hold_a_cache():
    resolver, _ = build(found(GLASGOW_CITY_GSS))
    resolver.resolve(POSTCODE)
    held = {k: v for k, v in vars(resolver).items() if k != "_client"}
    assert not any(isinstance(v, (dict, list, set)) and v for v in held.values())


# Privacy: the postcode is used once and never retained, logged or returned


def test_the_postcode_travels_only_in_the_request_path():
    resolver, requests = build(found(GLASGOW_CITY_GSS))
    resolver.resolve(f" {POSTCODE} ")
    request = requests[0]
    assert request.url.raw_path == b"/postcodes/G12%208QQ"
    assert not request.url.query and not request.content
    assert "postcode" not in {k.lower() for k in request.headers}


def test_the_postcode_is_percent_encoded_so_it_cannot_alter_the_path():
    resolver, requests = build(httpx.Response(404, json={"status": 404}))
    resolver.resolve("G1/../admin?x=1#y")
    assert requests[0].url.raw_path == b"/postcodes/G1%2F..%2Fadmin%3Fx%3D1%23y"


@pytest.mark.parametrize(
    "outcome",
    [found(GLASGOW_CITY_GSS), found(OTHER_COUNCIL_GSS), httpx.Response(404, json={"status": 404})],
    ids=["glasgow", "other", "no-match"],
)
def test_the_postcode_is_not_in_the_result_health_or_state(outcome):
    resolver, _ = build(outcome)
    resolution = resolver.resolve(POSTCODE)
    assert not leaked(repr(resolution))
    assert not leaked(repr(resolver.health()))
    assert not leaked(repr({k: v for k, v in vars(resolver).items() if k != "_client"}))


@pytest.mark.parametrize("exc_type", [httpx.ReadTimeout, httpx.ConnectError])
def test_a_transport_error_carrying_the_url_does_not_leak_the_postcode(exc_type):
    resolver, _ = build(unreachable(exc_type), unreachable(exc_type))
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    # The original error holds the request URL: it must be neither the cause nor the
    # implicit context a traceback prints ("During handling of the above exception").
    assert caught.value.__cause__ is None and caught.value.__suppress_context__
    assert not leaked(printed(caught.value))


def test_a_malformed_reply_does_not_leak_the_postcode():
    resolver, _ = build(httpx.Response(200, json={"status": 200, "echo": POSTCODE}))
    with pytest.raises(SourceError) as caught:
        resolver.resolve(POSTCODE)
    assert not leaked(printed(caught.value))


@pytest.mark.parametrize(
    "outcome",
    [
        [found(GLASGOW_CITY_GSS)],
        [httpx.Response(404, json={"status": 404})],
        [httpx.Response(503), httpx.Response(503)],
        [unreachable(httpx.ReadTimeout), unreachable(httpx.ReadTimeout)],
        [httpx.Response(200, text="oops")],
    ],
    ids=["glasgow", "no-match", "outage", "timeout", "malformed"],
)
def test_the_postcode_is_never_logged_or_printed(caplog, capsys, outcome):
    caplog.set_level(logging.DEBUG)
    # httpx logs every request URL at INFO, mock transport or not. create_app mutes it to
    # WARNING (end to end in test_privacy.py); pin that here so this checks the resolver's
    # own output and does not depend on decision.app having been imported.
    caplog.set_level(logging.WARNING, logger="httpx")
    resolver, _ = build(*outcome)
    with contextlib.suppress(SourceError):
        resolver.resolve(POSTCODE)
    out, err = capsys.readouterr()
    records = [f"{r.getMessage()} {r.args!r} {r.exc_text or ''}" for r in caplog.records]
    assert not leaked("\n".join([*records, out, err]))


# Manual selection: a failed or empty lookup sends the user to pick a council


@pytest.fixture
def api():
    def make(resolver: PostcodesIoResolver) -> TestClient:
        app = create_app(
            make_provider("fixture"),
            resolver=resolver,
            limiter=RateLimiter(RateLimitConfig.disabled()),
        )
        return TestClient(app, raise_server_exceptions=False)

    return make


def resolve(client: TestClient):
    return client.post("/v1/councils/resolve", json={"postcode": POSTCODE})


@pytest.mark.parametrize(
    ("outcome", "council", "supported"),
    [
        ([found(GLASGOW_CITY_GSS)], "GLASGOW_CITY", True),
        ([found(OTHER_COUNCIL_GSS)], "OTHER", False),
        ([httpx.Response(404, json={"status": 404})], "UNKNOWN", False),
    ],
    ids=["glasgow", "other", "no-match"],
)
def test_the_api_asks_for_manual_selection_unless_glasgow_resolves(
    api, outcome, council, supported
):
    resolver, _ = build(*outcome)
    response = resolve(api(resolver))
    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["council"], data["supported"]) == (council, supported)
    assert data["manual_selection_required"] is (not supported)
    assert not leaked(response.text)


@pytest.mark.parametrize(
    "outcome",
    [
        [httpx.Response(503), httpx.Response(503)],
        [unreachable(httpx.ReadTimeout), unreachable(httpx.ReadTimeout)],
        [httpx.Response(200, text="oops")],
    ],
    ids=["outage", "timeout", "malformed"],
)
def test_the_api_degrades_to_manual_selection_when_the_lookup_fails(api, outcome):
    resolver, _ = build(*outcome)
    response = resolve(api(resolver))
    body = response.json()
    assert body["data"] == {
        "council": "UNKNOWN",
        "supported": False,
        "manual_selection_required": True,
    }
    assert body["degraded"] is True
    assert not leaked(response.text)
