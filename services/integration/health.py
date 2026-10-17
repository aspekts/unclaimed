"""Source health aggregation utilities for GET /v1/sources/health.

Each adapter exposes a health() method returning a SourceHealthEntry. This
module collects those entries and determines the global degraded flag.

Degraded is true when any source has status other than "available".
Unknown counts as degraded (ADR 0010): a source not yet wired cannot
be assumed to provide evidence.

Callers control which sources appear in the payload — only pass entries for
sources that are assessment-relevant. GOV.UK freshness (display-only) should
not be passed; its outage must never flip the degraded flag.
"""

from __future__ import annotations

from integration.manifest import SourceHealthEntry, SourceHealthPayload


def aggregate(*entries: SourceHealthEntry) -> SourceHealthPayload:
    """Collect adapter health entries into a SourceHealthPayload.

    Pass one SourceHealthEntry per adapter. Only pass entries for
    assessment-relevant sources; do not pass display-only sources
    (e.g. govuk-universal-credit-eligibility).
    """
    return {"sources": list(entries)}


def is_degraded(payload: SourceHealthPayload) -> bool:
    """True when any source is not fully available.

    "unknown" counts as degraded: a source not yet wired or probed is not
    confirmed available evidence (ADR 0010). Only "available" is healthy.
    """
    return any(entry["status"] != "available" for entry in payload["sources"])
