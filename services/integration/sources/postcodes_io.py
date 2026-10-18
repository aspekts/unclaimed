"""postcodes.io council resolver (Q1). Keyless public API; the postcode is used once.

The postcode travels only in the request path to postcodes.io over HTTPS. It is never
logged, cached or returned. Glasgow City is identified by its GSS council-area code, not
by a display name. No match means UNKNOWN; an outage or malformed reply is a typed
`SourceError`, and the API falls back to manual council selection.
"""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from integration.manifest import Source, SourceHealthEntry
from integration.sources.types import CouncilResolution, SourceError, SourceFailure

BASE_URL = "https://api.postcodes.io"
GLASGOW_CITY_GSS = "S12000049"
TIMEOUT_SECONDS = 1.5  # within the 5s assessment deadline; one retry on transient failure
SOURCE: Source = {
    "id": "postcodes-io",
    "url": "https://postcodes.io/",
    "last_checked_at": None,
    "verification": "unverified_check_before_build",
    "badge": "curated_official_rule",
    "licence": "OGL-UK-3.0 (ONS Postcode Directory); MIT (postcodes.io)",
    "role": "decision_data",
}


class PostcodesIoResolver:
    def __init__(self, client: httpx.Client | None = None):
        self._client = client or httpx.Client(base_url=BASE_URL, timeout=TIMEOUT_SECONDS)
        self._status, self._checked_at = "unknown", None

    def resolve(self, postcode: str) -> CouncilResolution:
        response = self._get(f"/postcodes/{quote(postcode.strip(), safe='')}")
        if response.status_code == 404:
            return self._result("UNKNOWN")
        try:
            result = response.json()["result"]
            code = result["codes"]["admin_district"]
            country = result["country"]
        except (ValueError, KeyError, TypeError):
            self._record("unavailable")
            raise SourceError(
                SourceFailure.MALFORMED, ["unexpected postcodes.io payload"]
            ) from None
        if code == GLASGOW_CITY_GSS:
            return self._result("GLASGOW_CITY")
        return self._result("OTHER" if country else "UNKNOWN")

    def _get(self, path: str) -> httpx.Response:
        for attempt in range(2):  # at most one transient retry
            try:
                response = self._client.get(path)
            except httpx.TransportError:
                if attempt:
                    self._record("unavailable")
                    raise SourceError(
                        SourceFailure.UNAVAILABLE, ["postcodes.io unreachable"]
                    ) from None
                continue
            if response.status_code in {429, 500, 502, 503, 504}:
                if attempt:
                    self._record("unavailable")
                    raise SourceError(SourceFailure.UNAVAILABLE, [f"HTTP {response.status_code}"])
                continue
            if response.status_code not in {200, 404}:
                self._record("unavailable")
                raise SourceError(SourceFailure.MALFORMED, [f"HTTP {response.status_code}"])
            return response
        raise AssertionError("unreachable")

    def _result(self, council) -> CouncilResolution:
        self._record("available")
        return CouncilResolution(council, {**SOURCE, "last_checked_at": self._checked_at})

    def _record(self, status: str) -> None:
        self._status = status
        self._checked_at = datetime.now(UTC).replace(microsecond=0).isoformat()

    def health(self) -> SourceHealthEntry:
        # Reflects the last real lookup only; no background probe, no postcode retained.
        return {
            "source_id": SOURCE["id"],
            "status": self._status,
            "checked_at": self._checked_at,
            "version": None,
        }
