"""Public catalogue and rule definitions, served from the loaded rule pack (ADR 0010).

Definitions only: no household facts, no per-household predicate outcomes.
"""

from __future__ import annotations

from typing import Any

from decision.envelope import ApiError, Code, envelope
from decision.rules.types import RulePack

DEGRADING = {"synthetic", "stale", "conflict"}


def _degraded(sources) -> bool:
    return any(s["badge"] in DEGRADING or s["verification"] != "verified" for s in sources)


def entitlements(pack: RulePack) -> dict[str, Any]:
    sources = list(pack.sources())
    data = {"entitlements": list(pack.catalogue()), "sources": sources}
    return envelope(data, degraded=_degraded(sources), provenance=sources)


def rule(pack: RulePack, rule_id: str) -> dict[str, Any]:
    definition = pack.public_rule(rule_id)
    if definition is None:
        raise ApiError(404, Code.NOT_FOUND)
    sources = definition["sources"]
    return envelope(definition, degraded=_degraded(sources), provenance=sources)
