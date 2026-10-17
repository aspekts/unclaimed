"""postcodes.io geography adapter — implements CouncilResolver Protocol.

Resolves a UK postcode to a council via the public postcodes.io API. The
resolved geography is cached in-process; the postcode is never written to
logs or diagnostic strings (ADR 0003 stateless privacy).

Failure modes: raises SourceError so callers use try/except rather than
discriminated unions. issues[] are internal diagnostics and must never be
copied into API responses.

Glasgow is identified by GSS code S12000049 (not string matching on the
display name, which can vary).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

import httpx

from integration.manifest import Source, SourceHealthEntry
from integration.sources.types import (
    Council,
    CouncilResolution,
    SourceError,
    SourceFailure,
)

SOURCE_ID = "postcodes-io"
POSTCODES_IO_BASE = "https://api.postcodes.io"
_TIMEOUT = 1.5
_GLASGOW_GSS = "S12000049"

_POSTCODE_RE = re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}$", re.IGNORECASE)

_SOURCE: Source = {
    "id": SOURCE_ID,
    "url": "https://postcodes.io",
    "last_checked_at": None,
    "verification": "verified",
    "badge": "curated_official_rule",
    "role": "decision_data",
}


def _normalise(postcode: str) -> str:
    return re.sub(r"\s+", "", postcode).upper()


def _council_from_codes(codes: dict[str, Any] | None) -> Council:
    if codes and codes.get("admin_district") == _GLASGOW_GSS:
        return "GLASGOW_CITY"
    if codes and codes.get("admin_district"):
        return "OTHER"
    return "UNKNOWN"


class PostcodesIoResolver:
    """Live postcodes.io CouncilResolver.

    Inject a custom httpx.Client (e.g. with MockTransport) for testing.
    """

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=_TIMEOUT)
        self._cache: dict[str, CouncilResolution] = {}
        self._last_status: str = "unknown"
        self._last_checked: str | None = None

    def resolve(self, postcode: str) -> CouncilResolution:
        """Resolve postcode to CouncilResolution.

        Raises SourceError on network failure, invalid format, or 404.
        Postcode never appears in issues[] or log output.
        """
        canonical = _normalise(postcode)

        if canonical in self._cache:
            return self._cache[canonical]

        if not _POSTCODE_RE.match(postcode.strip()):
            raise SourceError(SourceFailure.MALFORMED, ["postcode failed format validation"])

        response = self._fetch(canonical)
        resolution = self._parse(response)
        self._cache[canonical] = resolution
        self._last_status = "available"
        self._last_checked = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        return resolution

    def _fetch(self, canonical: str) -> httpx.Response:
        try:
            resp = self._client.get(
                f"{POSTCODES_IO_BASE}/postcodes/{canonical}",
                headers={"Accept": "application/json"},
            )
        except httpx.TimeoutException as err:
            self._last_status = "unavailable"
            raise SourceError(
                SourceFailure.UNAVAILABLE, ["postcodes.io request timed out"]
            ) from err
        except Exception as err:
            self._last_status = "unavailable"
            raise SourceError(
                SourceFailure.UNAVAILABLE, ["postcodes.io request failed"]
            ) from err

        if resp.status_code == 429 or resp.status_code >= 500:
            # One retry on rate-limit or server error.
            try:
                resp = self._client.get(
                    f"{POSTCODES_IO_BASE}/postcodes/{canonical}",
                    headers={"Accept": "application/json"},
                )
            except Exception as err:
                self._last_status = "unavailable"
                raise SourceError(
                    SourceFailure.UNAVAILABLE, ["postcodes.io retry failed"]
                ) from err

        if resp.status_code == 404:
            raise SourceError(SourceFailure.MALFORMED, ["postcode not found"])

        if not resp.is_success:
            self._last_status = "unavailable"
            raise SourceError(
                SourceFailure.UNAVAILABLE, [f"postcodes.io status {resp.status_code}"]
            )

        return resp

    def _parse(self, response: httpx.Response) -> CouncilResolution:
        try:
            result = response.json().get("result", {})
            codes: dict[str, Any] | None = result.get("codes")
        except Exception as err:
            raise SourceError(
                SourceFailure.MALFORMED, ["postcodes.io response not parseable"]
            ) from err
        council = _council_from_codes(codes)
        return CouncilResolution(council=council, source=_SOURCE)

    def health(self) -> SourceHealthEntry:
        return {
            "source_id": SOURCE_ID,
            "status": self._last_status,
            "checked_at": self._last_checked,
            "version": "public-api",
        }


# ---------------------------------------------------------------------------
# Manual-council fallback (Q1 baseline — postcode not yet in Facts schema)
# ---------------------------------------------------------------------------

def manual_council_resolution(council: str) -> CouncilResolution:
    """Geography from a manually selected council value in Facts.

    Used when the postcode transport is unavailable or the Q1 contract
    change has not landed yet.
    """
    valid: Council
    if council == "GLASGOW_CITY":
        valid = "GLASGOW_CITY"
    elif council == "OTHER":
        valid = "OTHER"
    else:
        valid = "UNKNOWN"
    return CouncilResolution(council=valid, source=_SOURCE)


def coverage_warning(council: Council) -> str | None:
    """Non-null when council is outside Unclaimed's Glasgow coverage."""
    if council == "OTHER":
        return "Coverage is limited to Glasgow City; results may be incomplete for this area."
    return None
