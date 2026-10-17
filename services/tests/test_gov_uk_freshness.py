"""GOV.UK freshness adapter (ported from Kay's TypeScript tests; offline via MockTransport)."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from decision import contract
from integration.adapters.gov_uk_freshness import (
    FreshnessResult,
    fetch_all_gov_uk_freshness,
    fetch_gov_uk_freshness,
    freshness_result_to_source,
    to_content_api_url,
    to_source_id,
)

UC = "https://www.gov.uk/universal-credit/eligibility"
LISA = "https://www.gov.uk/lifetime-isa"
UPDATED = {"public_updated_at": "2026-09-01T10:00:00Z"}


def run(coro_factory, handler):
    async def main():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await coro_factory(client)

    return asyncio.run(main())


def ok(_request):
    return httpx.Response(200, json=UPDATED)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (UC, "https://www.gov.uk/api/content/universal-credit/eligibility"),
        ("https://www.gov.uk/universal-credit", "https://www.gov.uk/api/content/universal-credit"),
        ("https://www.mygov.scot/scottish-child-payment", None),
        ("https://www.legislation.gov.uk/ssi/2021/249/regulation/20", None),
        ("not-a-url", None),
    ],
)
def test_to_content_api_url(url, expected):
    assert to_content_api_url(url) == expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (UC, "govuk-universal-credit-eligibility"),
        (LISA, "govuk-lifetime-isa"),
        ("not-a-url", "govuk-unknown"),
    ],
)
def test_to_source_id(url, expected):
    assert to_source_id(url) == expected


def test_success_returns_public_updated_at():
    result = run(lambda c: fetch_gov_uk_freshness(UC, c), ok)
    assert result.public_updated_at == "2026-09-01T10:00:00Z"
    assert result.url == UC and result.error is None


def test_requests_the_content_api_url():
    seen = []

    def handler(request):
        seen.append(str(request.url))
        return ok(request)

    run(lambda c: fetch_gov_uk_freshness(UC, c), handler)
    assert seen == ["https://www.gov.uk/api/content/universal-credit/eligibility"]


def test_non_200_returns_null_and_error():
    result = run(lambda c: fetch_gov_uk_freshness(UC, c), lambda _r: httpx.Response(503))
    assert result.public_updated_at is None
    assert "503" in result.error


@pytest.mark.parametrize(
    "handler",
    [
        lambda _r: (_ for _ in ()).throw(httpx.ConnectError("network failure")),
        lambda _r: httpx.Response(200, content=b"not json"),
    ],
    ids=["transport-error", "invalid-json"],
)
def test_failures_never_raise(handler):
    result = run(lambda c: fetch_gov_uk_freshness(UC, c), handler)
    assert result.public_updated_at is None and result.error


def test_transport_error_message_is_kept_internally():
    def handler(_request):
        raise httpx.ConnectError("network failure")

    assert run(lambda c: fetch_gov_uk_freshness(UC, c), handler).error == "network failure"


def test_non_gov_uk_url_is_not_fetched():
    def handler(_request):
        raise AssertionError("should not be called")

    result = run(
        lambda c: fetch_gov_uk_freshness("https://www.mygov.scot/scottish-child-payment", c),
        handler,
    )
    assert result.public_updated_at is None
    assert "Not a GOV.UK URL" in result.error


def test_fetch_all_returns_one_result_per_url_in_order():
    results = run(lambda c: fetch_all_gov_uk_freshness([UC, LISA], c), ok)
    assert [r.url for r in results] == [UC, LISA]


def test_fetch_all_survives_one_failure():
    def handler(request):
        if "lifetime-isa" in str(request.url):
            raise httpx.ReadTimeout("timeout")
        return ok(request)

    results = run(lambda c: fetch_all_gov_uk_freshness([UC, LISA], c), handler)
    assert results[0].error is None
    assert results[1].error == "timeout" and results[1].public_updated_at is None


def test_successful_result_maps_to_freshness_only_source():
    source = freshness_result_to_source(
        FreshnessResult(UC, "2026-09-01T10:00:00Z", "2026-10-17T12:00:00Z")
    )
    assert source["id"] == "govuk-universal-credit-eligibility"
    assert source["role"] == "freshness_only"
    assert source["badge"] == "curated_official_rule"
    assert source["last_checked_at"] == "2026-10-17T12:00:00Z"
    assert contract.schema_errors("Source", source) == []


def test_failed_result_uses_stale_badge():
    source = freshness_result_to_source(
        FreshnessResult(UC, None, "2026-10-17T12:00:00Z", "GOV.UK Content API returned 503")
    )
    assert source["badge"] == "stale" and source["role"] == "freshness_only"
    assert contract.schema_errors("Source", source) == []
