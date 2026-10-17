"""Tests for the postcodes.io geography adapter (T1).

All tests use httpx.MockTransport — no live network calls.
Covers: Glasgow hit (by GSS code S12000049), other council, missing district,
invalid postcode (no request), 404 -> UNKNOWN, timeout, retry on transport error,
429 and 5xx, non-2xx and malformed payloads, percent-encoded path, no postcode in
resolver state, manual-selection path, privacy (postcode not in issues[]), health.
"""

from __future__ import annotations

import httpx
import pytest

from integration.adapters.postcodes_io import (
    SOURCE_ID,
    PostcodesIoResolver,
    manual_council_resolution,
)
from integration.sources.types import CouncilResolution, SourceError, SourceFailure

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _transport(status: int, body: dict) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handler)


def _timeout_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out", request=request)

    return httpx.MockTransport(handler)


def _counting_transport(responses: list):
    """Returns successive responses from the list; tracks requests.

    Each item is a (status, json_body) tuple, an httpx.Response, or an exception
    instance to raise as a transport error.
    """
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(item, Exception):
            raise item
        if isinstance(item, httpx.Response):
            return item
        status, body = item
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handler), calls


GLASGOW_BODY = {
    "status": 200,
    "result": {
        "postcode": "G12 8QQ",
        "admin_district": "Glasgow City",
        "codes": {"admin_district": "S12000049"},
    },
}

EDINBURGH_BODY = {
    "status": 200,
    "result": {
        "postcode": "EH1 1YZ",
        "admin_district": "City of Edinburgh",
        "codes": {"admin_district": "S00000007"},
    },
}

NOT_FOUND_BODY = {"status": 404, "error": "Postcode not found"}


def _resolver(transport: httpx.MockTransport) -> PostcodesIoResolver:
    return PostcodesIoResolver(client=httpx.Client(transport=transport))


# ---------------------------------------------------------------------------
# Glasgow hit — matched by GSS code S12000049, not display name
# ---------------------------------------------------------------------------


def test_glasgow_postcode_resolves_to_glasgow_city():
    r = _resolver(_transport(200, GLASGOW_BODY)).resolve("G12 8QQ")
    assert isinstance(r, CouncilResolution)
    assert r.council == "GLASGOW_CITY"
    assert r.source["id"] == SOURCE_ID


def test_glasgow_postcode_without_space():
    r = _resolver(_transport(200, GLASGOW_BODY)).resolve("G128QQ")
    assert r.council == "GLASGOW_CITY"


def test_glasgow_matched_by_gss_code_not_display_name():
    """A hypothetical council with 'Glasgow' in name but wrong GSS code → OTHER."""
    body = {
        "status": 200,
        "result": {
            "postcode": "XX1 1XX",
            "admin_district": "Greater Glasgow Region",
            "codes": {"admin_district": "S99999999"},
        },
    }
    r = _resolver(_transport(200, body)).resolve("XX1 1XX")
    assert r.council == "OTHER"


# ---------------------------------------------------------------------------
# Other council
# ---------------------------------------------------------------------------


def test_other_council_resolves_to_other():
    r = _resolver(_transport(200, EDINBURGH_BODY)).resolve("EH1 1YZ")
    assert r.council == "OTHER"


@pytest.mark.parametrize(
    "result",
    [
        {"postcode": "AB1 2CD", "codes": {}},
        {"postcode": "AB1 2CD", "codes": {"admin_district": None}},
        {"postcode": "AB1 2CD", "codes": None},
        {"postcode": "AB1 2CD"},
    ],
)
def test_missing_or_null_admin_district_resolves_to_unknown(result):
    r = _resolver(_transport(200, {"status": 200, "result": result})).resolve("AB1 2CD")
    assert r.council == "UNKNOWN"


def test_resolution_source_is_unverified_with_licence_and_lookup_time():
    r = _resolver(_transport(200, GLASGOW_BODY)).resolve("G12 8QQ")
    assert r.source["verification"] == "unverified_check_before_build"
    assert r.source["badge"] == "curated_official_rule"
    assert r.source["role"] == "decision_data"
    assert "OGL-UK-3.0" in r.source["licence"]
    assert r.source["last_checked_at"] is not None
    assert r.source["last_checked_at"].endswith("Z")


# ---------------------------------------------------------------------------
# Invalid postcode
# ---------------------------------------------------------------------------


def test_invalid_postcode_format_raises_malformed():
    transport, calls = _counting_transport([(200, GLASGOW_BODY)])
    resolver = _resolver(transport)
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("NOTAPOSTCODE")
    assert exc_info.value.kind == SourceFailure.MALFORMED
    assert calls == []
    assert resolver.health()["status"] == "unknown"


def test_postcode_not_found_404_resolves_to_unknown():
    resolver = _resolver(_transport(404, NOT_FOUND_BODY))
    r = resolver.resolve("ZZ9 9ZZ")
    assert r.council == "UNKNOWN"
    assert r.source["id"] == SOURCE_ID
    assert resolver.health()["status"] == "available"


# ---------------------------------------------------------------------------
# Timeout
# ---------------------------------------------------------------------------


def test_timeout_raises_unavailable():
    resolver = _resolver(_timeout_transport())
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("G12 8QQ")
    assert exc_info.value.kind == SourceFailure.UNAVAILABLE


# ---------------------------------------------------------------------------
# Retry on 5xx — one retry, then raises
# ---------------------------------------------------------------------------


def test_retry_on_500_succeeds_second_attempt():
    transport, calls = _counting_transport([(500, {"error": "server error"}), (200, GLASGOW_BODY)])
    r = _resolver(transport).resolve("G12 8QQ")
    assert r.council == "GLASGOW_CITY"
    assert len(calls) == 2


def test_retry_on_429_succeeds_second_attempt():
    transport, calls = _counting_transport([(429, {"error": "rate limited"}), (200, GLASGOW_BODY)])
    r = _resolver(transport).resolve("G12 8QQ")
    assert r.council == "GLASGOW_CITY"
    assert len(calls) == 2


def test_transport_error_then_success_retries():
    transport, calls = _counting_transport(
        [httpx.ConnectError("connection refused"), (200, GLASGOW_BODY)]
    )
    r = _resolver(transport).resolve("G12 8QQ")
    assert r.council == "GLASGOW_CITY"
    assert len(calls) == 2


def test_two_503s_raise_unavailable():
    transport, calls = _counting_transport([(503, {"error": "down"}), (503, {"error": "down"})])
    resolver = _resolver(transport)
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("G12 8QQ")
    assert exc_info.value.kind == SourceFailure.UNAVAILABLE
    assert len(calls) == 2
    assert resolver.health()["status"] == "unavailable"


# ---------------------------------------------------------------------------
# Non-2xx and malformed payloads
# ---------------------------------------------------------------------------


def test_400_raises_malformed_without_retry():
    transport, calls = _counting_transport([(400, {"error": "bad request"})])
    with pytest.raises(SourceError) as exc_info:
        _resolver(transport).resolve("G12 8QQ")
    assert exc_info.value.kind == SourceFailure.MALFORMED
    assert len(calls) == 1


def test_non_json_body_raises_malformed():
    transport, _ = _counting_transport([httpx.Response(200, text="<html>oops</html>")])
    resolver = _resolver(transport)
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("G12 8QQ")
    assert exc_info.value.kind == SourceFailure.MALFORMED
    assert resolver.health()["status"] == "unavailable"
    assert resolver.health()["checked_at"] is not None


@pytest.mark.parametrize(
    "body",
    [
        {"status": 200},
        {"status": 200, "result": None},
        {"status": 200, "result": ["G12 8QQ"]},
        {"status": 200, "result": {"codes": "S12000049"}},
        ["not", "an", "object"],
    ],
)
def test_unusable_payload_raises_malformed(body):
    with pytest.raises(SourceError) as exc_info:
        _resolver(_transport(200, body)).resolve("G12 8QQ")
    assert exc_info.value.kind == SourceFailure.MALFORMED


# ---------------------------------------------------------------------------
# URL path is percent-encoded
# ---------------------------------------------------------------------------


def test_path_is_percent_encoded():
    transport, calls = _counting_transport([(200, GLASGOW_BODY)])
    resolver = _resolver(transport)
    resolver._get("G1/../X 1")
    assert len(calls) == 1
    assert calls[0].url.raw_path == b"/postcodes/G1%2F..%2FX%201"
    assert calls[0].url.raw_path.count(b"/") == 2  # "/postcodes/" + one encoded segment


def test_postcode_with_slash_is_rejected_before_any_request():
    transport, calls = _counting_transport([(200, GLASGOW_BODY)])
    with pytest.raises(SourceError) as exc_info:
        _resolver(transport).resolve("G1/1AA")
    assert exc_info.value.kind == SourceFailure.MALFORMED
    assert calls == []


def test_request_path_uses_normalised_postcode():
    transport, calls = _counting_transport([(200, GLASGOW_BODY)])
    _resolver(transport).resolve(" g12 8qq ")
    assert calls[0].url.raw_path == b"/postcodes/G128QQ"


# ---------------------------------------------------------------------------
# Privacy — no postcode retained in resolver state; one request per resolve
# ---------------------------------------------------------------------------


def _contains(value: object, needles: tuple[str, ...]) -> bool:
    if isinstance(value, str):
        return any(n in value.upper() for n in needles)
    if isinstance(value, dict):
        return any(_contains(k, needles) or _contains(v, needles) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(_contains(v, needles) for v in value)
    return False


def test_no_postcode_in_resolver_state_and_no_caching():
    transport, calls = _counting_transport([(200, GLASGOW_BODY), (200, GLASGOW_BODY)])
    resolver = _resolver(transport)
    r1 = resolver.resolve("G12 8QQ")
    r2 = resolver.resolve("G12 8QQ")
    assert r1.council == r2.council == "GLASGOW_CITY"
    assert len(calls) == 2

    state = {k: v for k, v in vars(resolver).items() if k != "_client"}
    assert not _contains(state, ("G12 8QQ", "G128QQ"))
    assert not _contains(repr(vars(resolver)), ("G12 8QQ", "G128QQ"))


# ---------------------------------------------------------------------------
# Privacy — postcode must not appear in issues[]
# ---------------------------------------------------------------------------


def test_postcode_not_in_issues_on_timeout():
    resolver = _resolver(_timeout_transport())
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("G12 8QQ")
    for issue in exc_info.value.issues:
        assert "G12" not in issue
        assert "G128QQ" not in issue


def test_postcode_not_in_issues_on_malformed():
    resolver = _resolver(_transport(200, GLASGOW_BODY))
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("NOTAPOSTCODE")
    for issue in exc_info.value.issues:
        assert "NOTAPOSTCODE" not in issue


# ---------------------------------------------------------------------------
# Manual council selection — recovery path when lookup fails or the user chooses
# ---------------------------------------------------------------------------


def test_manual_council_glasgow():
    r = manual_council_resolution("GLASGOW_CITY")
    assert r.council == "GLASGOW_CITY"


def test_manual_council_other():
    r = manual_council_resolution("OTHER")
    assert r.council == "OTHER"


def test_manual_council_unknown():
    r = manual_council_resolution("UNKNOWN")
    assert r.council == "UNKNOWN"


def test_manual_council_invalid_value_coerces_to_unknown():
    r = manual_council_resolution("MAIDSTONE")
    assert r.council == "UNKNOWN"


# ---------------------------------------------------------------------------
# Health contribution
# ---------------------------------------------------------------------------


def test_health_unknown_before_any_resolve():
    resolver = PostcodesIoResolver(client=httpx.Client(transport=_transport(200, GLASGOW_BODY)))
    entry = resolver.health()
    assert entry["source_id"] == SOURCE_ID
    assert entry["status"] == "unknown"
    assert entry["checked_at"] is None
    assert entry["version"] is None


def test_health_available_after_successful_resolve():
    resolver = _resolver(_transport(200, GLASGOW_BODY))
    resolver.resolve("G12 8QQ")
    entry = resolver.health()
    assert entry["status"] == "available"
    assert entry["checked_at"] is not None


def test_health_unavailable_after_timeout():
    resolver = _resolver(_timeout_transport())
    with pytest.raises(SourceError):
        resolver.resolve("G12 8QQ")
    assert resolver.health()["status"] == "unavailable"
