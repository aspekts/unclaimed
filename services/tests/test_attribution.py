"""docs/attribution.md must name every public source the API can cite as provenance."""

from __future__ import annotations

import json
from pathlib import Path

from integration.sources import postcodes_io

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
ATTRIBUTION = (ROOT / "docs" / "attribution.md").read_text(encoding="utf-8")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _pack_source_ids() -> list[str]:
    # Read from the rule manifest so a new pack cannot ship unattributed; synthetic stand-ins
    # cite no public data.
    packs = _load(DATA / "rules" / "manifest.json")["packs"]
    sources = [s for p in packs for s in _load(DATA / "rules" / p["path"])["sources"]]
    return [s["id"] for s in sources if s["badge"] != "synthetic"]


# Verification records describe the snapshots' sources; they are not cited themselves.
VERIFICATION_RECORDS = {"offers/provider-checks.json", "source-provenance.json"}


def _snapshot_source_ids() -> list[str]:
    files = _load(DATA / "sources" / "manifest.json")["files"]
    snapshots = [
        _load(DATA / "sources" / f)
        for f in files
        if f.endswith(".json") and f not in VERIFICATION_RECORDS
    ]
    return [s["source"]["id"] for s in snapshots]


def _missing(source_ids: list[str]) -> list[str]:
    return [i for i in source_ids if f"`{i}`" not in ATTRIBUTION]


def test_every_rule_pack_source_is_attributed():
    ids = _pack_source_ids()
    assert ids
    assert _missing(ids) == []


def test_every_snapshot_source_is_attributed():
    ids = _snapshot_source_ids()
    assert ids
    assert _missing(ids) == []


def test_calculation_and_live_sources_are_attributed():
    pe = _load(DATA / "policyengine" / "manifest.json")["source"]["id"]
    assert _missing([pe, postcodes_io.SOURCE["id"]]) == []


def test_every_frozen_manifest_is_named():
    for name in ("sources", "rules", "policyengine"):
        assert f"data/{name}/manifest.json" in ATTRIBUTION
