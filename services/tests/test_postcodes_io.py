"""Tests for the postcodes.io geography adapter (T1).

All tests use httpx.MockTransport — no live network calls.
Covers: Glasgow hit (by GSS code S12000049), other council, invalid postcode,
timeout, retry on 5xx, cache hit, manual-selection path, coverage warning,
privacy (postcode not in issues[]), health contribution.
"""

from __future__ import annotations

import httpx
import pytest

from integration.adapters.postcodes_io import (
    PostcodesIoResolver,
    SOURCE_ID,
    coverage_warning,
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


def _counting_transport(responses: list[tuple[int, dict]]):
    """Returns successive responses from the list; tracks call count."""
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        status, body = responses[min(len(calls) - 1, len(responses) - 1)]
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


def test_other_council_triggers_coverage_warning():
    assert coverage_warning("OTHER") is not None
    assert "Glasgow" in coverage_warning("OTHER")


def test_glasgow_has_no_coverage_warning():
    assert coverage_warning("GLASGOW_CITY") is None


def test_unknown_council_has_no_coverage_warning():
    assert coverage_warning("UNKNOWN") is None


# ---------------------------------------------------------------------------
# Invalid postcode
# ---------------------------------------------------------------------------

def test_invalid_postcode_format_raises_malformed():
    resolver = _resolver(_transport(200, GLASGOW_BODY))
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("NOTAPOSTCODE")
    assert exc_info.value.kind == SourceFailure.MALFORMED


def test_postcode_not_found_404_raises():
    resolver = _resolver(_transport(404, NOT_FOUND_BODY))
    with pytest.raises(SourceError) as exc_info:
        resolver.resolve("ZZ9 9ZZ")
    assert exc_info.value.kind == SourceFailure.MALFORMED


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
    transport, calls = _counting_transport(
        [(500, {"error": "server error"}), (200, GLASGOW_BODY)]
    )
    r = _resolver(transport).resolve("G12 8QQ")
    assert r.council == "GLASGOW_CITY"
    assert len(calls) == 2


def test_retry_on_429_succeeds_second_attempt():
    transport, calls = _counting_transport(
        [(429, {"error": "rate limited"}), (200, GLASGOW_BODY)]
    )
    r = _resolver(transport).resolve("G12 8QQ")
    assert r.council == "GLASGOW_CITY"
    assert len(calls) == 2


# ---------------------------------------------------------------------------
# Cache hit — no second network request
# ---------------------------------------------------------------------------

def test_cache_hit_avoids_second_request():
    transport, calls = _counting_transport([(200, GLASGOW_BODY), (200, GLASGOW_BODY)])
    resolver = _resolver(transport)
    r1 = resolver.resolve("G12 8QQ")
    r2 = resolver.resolve("G12 8QQ")
    assert r1.council == "GLASGOW_CITY"
    assert r2.council == "GLASGOW_CITY"
    assert len(calls) == 1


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
# Manual council selection (Q1 baseline — no postcode in Facts yet)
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
