"""GOV.UK Content API freshness adapter (Kay's design, ported from gov-uk-freshness.ts).

Reads `public_updated_at` for GOV.UK pages: page freshness only, never policy validity.
Not wired into the API: ADR 0007 Q2 omits the freshness badge from the hackathon slice.
Never raises; an outage must not block assessment. `error` is internal diagnostics and is
never copied into API responses.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx

from integration.manifest import Source

GOV_UK_ORIGIN = "https://www.gov.uk"
GOV_UK_CONTENT_API = "https://www.gov.uk/api/content"
TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True)
class FreshnessResult:
    url: str
    public_updated_at: str | None
    fetched_at: str
    error: str | None = None


def to_content_api_url(page_url: str) -> str | None:
    """Content API URL for a www.gov.uk page; None otherwise (mygov.scot, legislation.gov.uk)."""
    parts = urlsplit(page_url)
    if f"{parts.scheme}://{parts.netloc}" != GOV_UK_ORIGIN:
        return None
    return f"{GOV_UK_CONTENT_API}{parts.path}"


def to_source_id(page_url: str) -> str:
    """Stable ID, e.g. https://www.gov.uk/universal-credit/eligibility
    -> govuk-universal-credit-eligibility."""
    parts = urlsplit(page_url)
    if not parts.scheme or not parts.netloc:
        return "govuk-unknown"
    return "govuk-" + parts.path.removeprefix("/").replace("/", "-")


async def fetch_gov_uk_freshness(page_url: str, client: httpx.AsyncClient) -> FreshnessResult:
    fetched_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    api_url = to_content_api_url(page_url)
    if api_url is None:
        return FreshnessResult(
            page_url, None, fetched_at, "Not a GOV.UK URL — freshness unavailable"
        )
    try:
        response = await client.get(
            api_url, headers={"Accept": "application/json"}, timeout=TIMEOUT_SECONDS
        )
        if not response.is_success:
            return FreshnessResult(
                page_url, None, fetched_at, f"GOV.UK Content API returned {response.status_code}"
            )
        return FreshnessResult(page_url, response.json().get("public_updated_at"), fetched_at)
    except Exception as exc:  # never rethrow: freshness is optional
        return FreshnessResult(page_url, None, fetched_at, str(exc) or "Unknown fetch error")


async def fetch_all_gov_uk_freshness(
    page_urls: list[str], client: httpx.AsyncClient
) -> list[FreshnessResult]:
    """Fetch in parallel; one result per URL, in input order. Failures do not raise."""
    return list(await asyncio.gather(*(fetch_gov_uk_freshness(u, client) for u in page_urls)))


def freshness_result_to_source(result: FreshnessResult) -> Source:
    """Public Source for envelopes. Always freshness_only: never a decision-changing source."""
    return {
        "id": to_source_id(result.url),
        "url": result.url,
        "last_checked_at": result.fetched_at,
        "verification": "unverified_check_before_build",
        "badge": "stale" if result.error else "curated_official_rule",
        "role": "freshness_only",
    }
