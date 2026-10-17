"""Unit tests for integration.health.aggregate. Route behaviour lives in test_api.py."""

from __future__ import annotations

import pytest

from integration.health import aggregate
from integration.manifest import SourceHealthEntry


def _entry(source_id: str, status: str = "available") -> SourceHealthEntry:
    return {
        "source_id": source_id,
        "status": status,
        "checked_at": "2026-10-17T12:00:00Z",
        "version": "1.0",
    }


HEALTHY = [
    (_entry("provider"), "calculation_provider"),
    (_entry("data-a"), "decision_data"),
    (_entry("data-b"), "decision_data"),
]


def test_entries_pass_through_in_order_without_role():
    sources, _ = aggregate(HEALTHY)
    assert sources == [entry for entry, _ in HEALTHY]
    assert all(set(s) == {"source_id", "status", "checked_at", "version"} for s in sources)


def test_all_available_is_not_degraded():
    assert aggregate(HEALTHY)[1] is False


def test_empty_is_not_degraded():
    assert aggregate([]) == ([], False)


@pytest.mark.parametrize("status", ["unavailable", "stale", "unknown"])
@pytest.mark.parametrize("role", ["calculation_provider", "decision_data"])
def test_any_non_available_degrading_source_sets_degraded(role, status):
    assert aggregate([*HEALTHY, (_entry("x", status), role)])[1] is True


@pytest.mark.parametrize("status", ["unavailable", "stale", "unknown"])
def test_freshness_only_source_never_sets_degraded(status):
    sources, degraded = aggregate([*HEALTHY, (_entry("govuk-page", status), "freshness_only")])
    assert degraded is False
    assert sources[-1]["source_id"] == "govuk-page"


def test_degradation_depends_on_role_not_source_id():
    entry = _entry("same-id", "unavailable")
    assert aggregate([(entry, "decision_data")])[1] is True
    assert aggregate([(entry, "freshness_only")])[1] is False


def test_accepts_any_iterable():
    assert aggregate(iter(HEALTHY))[1] is False
