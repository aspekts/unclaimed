"""postcodes.io geography adapter: implements the CouncilResolver port.

Resolves a UK postcode to a council via the public postcodes.io API, one lookup per
call. Nothing is cached and the postcode is never stored, logged or written into
diagnostic strings (ADR 0003 stateless privacy).

Failure modes raise SourceError. issues[] are internal diagnostics and must never be
copied into API responses. A 404 ("no such postcode") is not a failure: it resolves to
UNKNOWN so the caller falls back to manual council selection.

Glasgow is identified by GSS code S12000049, not by the display name, which can vary.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

import httpx

from integration.manifest import Source, SourceHealthEntry, SourceStatus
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

# Cheap local pre-check (defence in depth: the API already validates the request
# against OpenAPI's CouncilResolveRequest). A failure here makes no network call.
_POSTCODE_RE = re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}$", re.IGNORECASE)

_SOURCE: Source = {
    "id": SOURCE_ID,
    "url": "https://postcodes.io",
    "last_checked_at": None,
    "verification": "unverified_check_before_build",
    "badge": "curated_official_rule",
    "licence": "OGL-UK-3.0 (ONS Postcode Directory); MIT (postcodes.io)",
    "role": "decision_data",
}


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _normalise(postcode: str) -> str:
    return re.sub(r"\s+", "", postcode).upper()


def _source_at(checked_at: str | None) -> Source:
    return {**_SOURCE, "last_checked_at": checked_at}


def _council_from_codes(codes: dict[str, Any] | None) -> Council:
    district = codes.get("admin_district") if codes else None
    if district == _GLASGOW_GSS:
        return "GLASGOW_CITY"
    if district:
        return "OTHER"
    return "UNKNOWN"


class PostcodesIoResolver:
    """Live postcodes.io CouncilResolver.

    Inject a custom httpx.Client (for example with MockTransport) for testing.
    Holds no postcode state: only the outcome and time of the last real lookup.
    """

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=_TIMEOUT)
        self._last_status: SourceStatus = "unknown"
        self._last_checked: str | None = None

    def resolve(self, postcode: str) -> CouncilResolution:
        """Resolve a postcode to a CouncilResolution.

        Raises SourceError(MALFORMED) for an invalid format (no network call) or an
        unusable response, and SourceError(UNAVAILABLE) for transport failures or
        429/5xx after one retry. A 404 resolves to UNKNOWN.
        """
        if not _POSTCODE_RE.match(postcode.strip()):
            raise SourceError(SourceFailure.MALFORMED, ["postcode failed format validation"])

        response = self._fetch(_normalise(postcode))
        checked_at = _now()

        if response.status_code == 404:
            self._record("available", checked_at)
            return CouncilResolution(council="UNKNOWN", source=_source_at(checked_at))

        if response.status_code == 429 or response.status_code >= 500:
            self._record("unavailable", checked_at)
            raise SourceError(
                SourceFailure.UNAVAILABLE, [f"postcodes.io status {response.status_code}"]
            )

        if not response.is_success:
            self._record("unavailable", checked_at)
            raise SourceError(
                SourceFailure.MALFORMED, [f"postcodes.io status {response.status_code}"]
            )

        try:
            council = self._parse(response)
        except SourceError:
            self._record("unavailable", checked_at)
            raise

        self._record("available", checked_at)
        return CouncilResolution(council=council, source=_source_at(checked_at))

    def _record(self, status: SourceStatus, checked_at: str) -> None:
        self._last_status = status
        self._last_checked = checked_at

    def _get(self, canonical: str) -> httpx.Response:
        return self._client.get(
            f"{POSTCODES_IO_BASE}/postcodes/{quote(canonical, safe='')}",
            headers={"Accept": "application/json"},
        )

    def _fetch(self, canonical: str) -> httpx.Response:
        """GET with exactly one retry on a transport error, 429 or 5xx."""
        try:
            resp = self._get(canonical)
        except httpx.HTTPError:
            resp = None
        if resp is not None and resp.status_code != 429 and resp.status_code < 500:
            return resp
        try:
            return self._get(canonical)
        except httpx.HTTPError:
            self._record("unavailable", _now())
            raise SourceError(SourceFailure.UNAVAILABLE, ["postcodes.io request failed"]) from None

    @staticmethod
    def _parse(response: httpx.Response) -> Council:
        try:
            result = response.json()["result"]
            if not isinstance(result, dict):
                raise TypeError("result is not an object")
            codes = result.get("codes")
            if codes is not None and not isinstance(codes, dict):
                raise TypeError("codes is not an object")
        except (ValueError, KeyError, TypeError, AttributeError):
            raise SourceError(
                SourceFailure.MALFORMED, ["postcodes.io response not parseable"]
            ) from None
        return _council_from_codes(codes)

    def health(self) -> SourceHealthEntry:
        return {
            "source_id": SOURCE_ID,
            "status": self._last_status,
            "checked_at": self._last_checked,
            "version": None,
        }


def manual_council_resolution(council: str) -> CouncilResolution:
    """Geography from a council the user selected.

    The recovery path when postcode lookup fails or returns UNKNOWN, or when the user
    chooses a council directly. Unrecognised values coerce to UNKNOWN.
    """
    valid: Council
    if council == "GLASGOW_CITY":
        valid = "GLASGOW_CITY"
    elif council == "OTHER":
        valid = "OTHER"
    else:
        valid = "UNKNOWN"
    return CouncilResolution(council=valid, source=_SOURCE)
