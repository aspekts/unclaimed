"""Source-health aggregation for GET /v1/sources/health.

Each entry comes from an adapter's own `health()`, paired with that source's role. The role
decides whether the entry counts towards `degraded`; source IDs are never matched against an
allowlist. The role is internal: the response carries only the `SourceHealthEntry` fields
(OpenAPI `SourceHealth`).

Evidence-based (ADR 0007 Q7): every `calculation_provider` or `decision_data` source whose
status is not `available` sets `degraded`, including `unknown`, because a source we have
not checked is not known to be healthy. `freshness_only` sources (GOV.UK page freshness) are
reported but never set `degraded`: a freshness outage alone cannot change a decision.

The decision-changing sources for the B2 slice are:
  1. PolicyEngine (calculation provider);
  2. postcode-to-council geography;
  3. council-tax band bills;
  4. broadband social-tariff offers;
  5. the curated rule pack.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from integration.manifest import SourceHealthEntry, SourceRole

RoleTagged = tuple[SourceHealthEntry, SourceRole]


class HealthCheck(Protocol):
    """Anything that reports its own health entry, such as a freshness-only source."""

    def health(self) -> SourceHealthEntry: ...


DEGRADING_ROLES: frozenset[SourceRole] = frozenset({"calculation_provider", "decision_data"})


def aggregate(entries: Iterable[RoleTagged]) -> tuple[list[SourceHealthEntry], bool]:
    """Return the public entries in order, and whether any degrading source is not available."""
    sources: list[SourceHealthEntry] = []
    degraded = False
    for entry, role in entries:
        sources.append(entry)
        if role in DEGRADING_ROLES and entry["status"] != "available":
            degraded = True
    return sources, degraded
