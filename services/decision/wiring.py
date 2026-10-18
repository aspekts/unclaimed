"""Choose the rule pack and decision-data adapters. Real sources are the default.

    UNCLAIMED_RULE_PACK      glasgow-2026-27-draft (default) | synthetic-b2-standin
    UNCLAIMED_DECISION_DATA  snapshot (default: committed official snapshots) | synthetic
    UNCLAIMED_GEOGRAPHY      postcodes_io (default: live lookup) | synthetic

Tests and CI pass synthetic pieces explicitly where they need determinism or no network.
"""

from __future__ import annotations

import os

from decision.assessment import Dependencies
from decision.rules import glasgow, standin
from integration.policyengine import CalculationProvider
from integration.sources.postcodes_io import PostcodesIoResolver
from integration.sources.snapshots import SnapshotBandBills, SnapshotOffers
from integration.sources.standins import (
    SyntheticBandBills,
    SyntheticCouncilResolver,
    SyntheticOffers,
)
from integration.sources.types import CouncilResolver

PACKS = {glasgow.VERSION: glasgow.load, standin.VERSION: standin.load}


def _choice(name: str, default: str, allowed) -> str:
    value = os.environ.get(name, default)
    if value not in allowed:
        raise ValueError(f"unknown {name} {value!r}")
    return value


def dependencies(provider: CalculationProvider) -> Dependencies:
    pack = PACKS[_choice("UNCLAIMED_RULE_PACK", glasgow.VERSION, PACKS)]()
    if _choice("UNCLAIMED_DECISION_DATA", "snapshot", {"snapshot", "synthetic"}) == "synthetic":
        return Dependencies(provider, pack, SyntheticBandBills(), SyntheticOffers())
    return Dependencies(provider, pack, SnapshotBandBills(), SnapshotOffers())


def resolver() -> CouncilResolver:
    if _choice("UNCLAIMED_GEOGRAPHY", "postcodes_io", {"postcodes_io", "synthetic"}) == "synthetic":
        return SyntheticCouncilResolver()
    return PostcodesIoResolver()
