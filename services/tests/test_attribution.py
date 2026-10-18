"""docs/attribution.md must name every source used by the committed rule pack and snapshots."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTION = (ROOT / "docs" / "attribution.md").read_text(encoding="utf-8")


def _source_ids(pack: str) -> list[str]:
    path = ROOT / "data" / "rules" / pack / "pack.json"
    return [s["id"] for s in json.loads(path.read_text(encoding="utf-8"))["sources"]]


def test_every_glasgow_pack_source_is_attributed():
    missing = [i for i in _source_ids("glasgow-2026-27-draft") if f"`{i}`" not in ATTRIBUTION]
    assert missing == []


def test_every_snapshot_source_is_attributed():
    for rel in ("band-bills/glasgow-2026-27.json", "offers/ofcom-social-tariffs.json"):
        source_id = json.loads((ROOT / "data/sources" / rel).read_text(encoding="utf-8"))["source"][
            "id"
        ]
        assert f"`{source_id}`" in ATTRIBUTION


def test_every_frozen_manifest_is_named():
    for name in ("sources", "rules", "policyengine"):
        assert f"data/{name}/manifest.json" in ATTRIBUTION
