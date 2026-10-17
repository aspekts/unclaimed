"""Source manifest types (Kay's design, ported from manifest.ts).

`Source` is the public shape in API envelopes (provenance[], sources[]) and matches the
OpenAPI Source schema exactly. `SourceManifestEntry` adds internal provenance fields for
two-person review and snapshot integrity; it is never serialised into API responses.
"""

# No `from __future__ import annotations`: TypedDict must see NotRequired at runtime.
from typing import Literal, NotRequired, TypedDict

SourceVerification = Literal["verified", "unverified_check_before_build"]
SourceBadge = Literal["model_estimate", "curated_official_rule", "stale", "synthetic", "conflict"]
SourceRole = Literal["calculation_provider", "decision_data", "freshness_only"]
SourceJurisdiction = Literal["UK", "SCOTLAND", "GLASGOW_CITY"]
ManifestVerificationStatus = Literal["reviewed", "pending_review", "stale"]
SourceStatus = Literal["available", "stale", "unavailable", "unknown"]


class Source(TypedDict):
    id: str
    url: str
    last_checked_at: str | None
    verification: SourceVerification
    badge: SourceBadge
    effective_from: NotRequired[str | None]
    effective_to: NotRequired[str | None]
    licence: NotRequired[str | None]
    role: NotRequired[SourceRole]


class SourceManifestEntry(Source):
    publisher: str
    jurisdiction: SourceJurisdiction
    retrieved_at: str
    hash: str
    version: str
    owner: str
    reviewer: str
    verification_status: ManifestVerificationStatus


class SourceHealthEntry(TypedDict):
    """One per-source entry in the GET /v1/sources/health payload."""

    source_id: str
    status: SourceStatus
    checked_at: str | None
    version: str | None


class SourceHealthPayload(TypedDict):
    sources: list[SourceHealthEntry]


def public_source(entry: SourceManifestEntry) -> Source:
    """Project a manifest entry onto the public Source shape, dropping internal fields."""
    public = Source.__required_keys__ | Source.__optional_keys__
    return {k: v for k, v in entry.items() if k in public}  # type: ignore[return-value]
