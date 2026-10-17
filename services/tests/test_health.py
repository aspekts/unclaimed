"""Tests for source health aggregation (T5b).

Covers: all-available not degraded; one unavailable sets degraded; unknown
sets degraded (ADR 0010); GOV.UK outage does NOT set degraded because
display-only sources are never passed to aggregate().
"""

from __future__ import annotations

from integration.health import aggregate, is_degraded
from integration.manifest import SourceHealthEntry


def _entry(source_id: str, status: str = "available") -> SourceHealthEntry:
    return {
        "source_id": source_id,
        "status": status,
        "checked_at": "2026-10-17T12:00:00Z",
        "version": "1.0",
    }


PE_AVAILABLE = _entry("policyengine")
POSTCODES_AVAILABLE = _entry("postcodes-io")
BAND_BILLS_AVAILABLE = _entry("band-bills-2026-27")
OFCOM_AVAILABLE = _entry("ofcom-tariffs-2026")
RULES_AVAILABLE = _entry("curated-rules")


# ---------------------------------------------------------------------------
# Shape: aggregate collects exactly the provided entries
# ---------------------------------------------------------------------------


def test_aggregate_collects_all_entries():
    payload = aggregate(PE_AVAILABLE, POSTCODES_AVAILABLE)
    assert len(payload["sources"]) == 2
    ids = {e["source_id"] for e in payload["sources"]}
    assert ids == {"policyengine", "postcodes-io"}


def test_aggregate_single_entry():
    payload = aggregate(PE_AVAILABLE)
    assert payload["sources"] == [PE_AVAILABLE]


def test_aggregate_five_entries():
    payload = aggregate(
        PE_AVAILABLE, POSTCODES_AVAILABLE, BAND_BILLS_AVAILABLE, OFCOM_AVAILABLE, RULES_AVAILABLE
    )
    assert len(payload["sources"]) == 5


# ---------------------------------------------------------------------------
# Not degraded: all available
# ---------------------------------------------------------------------------


def test_all_available_not_degraded():
    payload = aggregate(
        PE_AVAILABLE, POSTCODES_AVAILABLE, BAND_BILLS_AVAILABLE, OFCOM_AVAILABLE, RULES_AVAILABLE
    )
    assert is_degraded(payload) is False


# ---------------------------------------------------------------------------
# Degraded: unavailable or stale source
# ---------------------------------------------------------------------------


def test_unavailable_source_sets_degraded():
    payload = aggregate(_entry("policyengine", "unavailable"), POSTCODES_AVAILABLE)
    assert is_degraded(payload) is True


def test_stale_source_sets_degraded():
    payload = aggregate(PE_AVAILABLE, _entry("postcodes-io", "stale"))
    assert is_degraded(payload) is True


# ---------------------------------------------------------------------------
# Degraded: unknown counts as degraded (ADR 0010)
# ---------------------------------------------------------------------------


def test_unknown_status_sets_degraded():
    """unknown = source not yet wired; cannot confirm evidence — counts as degraded."""
    payload = aggregate(_entry("curated-rules", "unknown"))
    assert is_degraded(payload) is True


def test_single_available_not_degraded():
    payload = aggregate(PE_AVAILABLE)
    assert is_degraded(payload) is False


# ---------------------------------------------------------------------------
# GOV.UK freshness outage alone does NOT set degraded
#
# Display-only sources are never passed to aggregate(); callers are the
# enforcement boundary. This test documents the contract by showing that
# govuk entries simply do not appear in assessment health checks.
# ---------------------------------------------------------------------------


def test_govuk_outage_not_passed_to_aggregate_so_not_degraded():
    """Callers must not pass display-only sources; here we pass only the five
    assessment-relevant sources, all available, so degraded is False."""
    payload = aggregate(
        PE_AVAILABLE, POSTCODES_AVAILABLE, BAND_BILLS_AVAILABLE, OFCOM_AVAILABLE, RULES_AVAILABLE
    )
    assert is_degraded(payload) is False
