"""Evidence-based degradation (ADR 0007 Q7), shared by every route.

A response is degraded when any evidence is synthetic, stale or conflicting, or when any
decision-data source is still unverified (two-person review pending). The calculation
provider's model-estimate badge is disclosed separately and does not degrade on its own.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

DEGRADING_BADGES = {"synthetic", "stale", "conflict"}


def degraded(sources: Iterable[dict[str, Any]]) -> bool:
    return any(
        s["badge"] in DEGRADING_BADGES
        or (s.get("role") != "calculation_provider" and s["verification"] != "verified")
        for s in sources
    )
