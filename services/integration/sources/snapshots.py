"""Band-bill and broadband-offer adapters over the committed decision-data snapshots.

Snapshots are captured at build time by scripts/capture_sources.py into data/sources/ and
hashed in its manifest; nothing is fetched at runtime. A file whose hash differs from the
manifest is refused. A date outside a snapshot's effective period yields no bill (never a
guessed one). Offers are priced only while their provider check is current: past
`valid_until`, or where the provider page contradicts Ofcom, the price is unknown (None), so
no saving is stated.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from integration.manifest import SourceHealthEntry
from integration.sources.types import (
    BandBill,
    BroadbandOffer,
    Council,
    SourceError,
    SourceFailure,
)

SOURCES_DIR = Path(__file__).resolve().parents[3] / "data" / "sources"
BAND_BILLS = "band-bills/glasgow-2026-27.json"
OFFERS = "offers/ofcom-social-tariffs.json"
OFFER_CHECKS = "offers/provider-checks.json"
BAND_BILLS_SCHEMA = "unclaimed.band-bills/1"
OFFERS_SCHEMA = "unclaimed.broadband-offers/1"
OFFER_CHECKS_SCHEMA = "unclaimed.offer-checks/1"
UNPRICED_STATUSES = {"discrepancy"}
NATIONWIDE = {"UK", "England, Scotland, Wales", "England, Wales and Scotland"}


def load_snapshot(relative: str, schema: str, data_dir: Path = SOURCES_DIR) -> dict[str, Any]:
    manifest = json.loads((data_dir / "manifest.json").read_text())
    raw = (data_dir / relative).read_bytes()
    if manifest["files"].get(relative) != hashlib.sha256(raw).hexdigest():
        raise SourceError(SourceFailure.MALFORMED, [f"{relative} hash does not match manifest"])
    try:
        document = json.loads(raw)
    except ValueError:
        raise SourceError(SourceFailure.MALFORMED, [f"{relative} is not JSON"]) from None
    if not isinstance(document, dict) or document.get("schema") != schema:
        raise SourceError(SourceFailure.MALFORMED, [f"{relative} is not schema {schema}"])
    return document


def _health(source: dict[str, Any]) -> SourceHealthEntry:
    # A snapshot is available evidence for its period; its check date is the capture date.
    return {
        "source_id": source["id"],
        "status": "available",
        "checked_at": source["last_checked_at"],
        "version": source.get("effective_from"),
    }


class SnapshotBandBills:
    def __init__(self, data_dir: Path = SOURCES_DIR):
        document = load_snapshot(BAND_BILLS, BAND_BILLS_SCHEMA, data_dir)
        try:
            self.source = document["source"]
            self.council: Council = document["council"]
            self.start = date.fromisoformat(document["period"]["effective_from"])
            self.end = date.fromisoformat(document["period"]["effective_to"])
            self.charges: dict[str, int] = dict(document["council_tax_pence"])
        except (KeyError, TypeError, ValueError):
            raise SourceError(SourceFailure.MALFORMED, [f"{BAND_BILLS} is unreadable"]) from None
        if not all(type(pence) is int for pence in self.charges.values()):
            raise SourceError(SourceFailure.MALFORMED, [f"{BAND_BILLS} charges are not pence"])

    def lookup(self, council: Council, band: str, on: date) -> BandBill | None:
        pence = self.charges.get(band) if council == self.council else None
        if pence is None or not self.start <= on <= self.end:
            return None
        return BandBill(council, band, self.start, self.end, pence, None, None, self.source)

    def health(self) -> SourceHealthEntry:
        return _health(self.source)


class SnapshotOffers:
    def __init__(self, data_dir: Path = SOURCES_DIR):
        document = load_snapshot(OFFERS, OFFERS_SCHEMA, data_dir)
        checks = load_snapshot(OFFER_CHECKS, OFFER_CHECKS_SCHEMA, data_dir)
        try:
            self._valid_until = date.fromisoformat(checks["valid_until"])
            self._unpriced = {
                offer_id
                for offer_id, check in checks["offers"].items()
                if check["status"] in UNPRICED_STATUSES
            }
        except (AttributeError, KeyError, TypeError, ValueError):
            raise SourceError(SourceFailure.MALFORMED, [f"{OFFER_CHECKS} is unreadable"]) from None
        try:
            self.source = document["source"]
            qualifying = tuple(document["qualifying_entitlement_ids"])
            self._offers = tuple(
                BroadbandOffer(
                    id=offer["id"],
                    provider_id=offer["id"],
                    monthly_pence=None if offer["id"] in self._unpriced else offer["monthly_pence"],
                    qualifying_entitlement_ids=qualifying,
                    effective_from=None,
                    effective_to=None,
                    source=self.source,
                    nationwide=offer["availability"] in NATIONWIDE,
                    restricted=offer["restricted"],
                    apply_url=offer["provider_url"],
                )
                for offer in document["offers"]
            )
        except (KeyError, TypeError):
            raise SourceError(SourceFailure.MALFORMED, [f"{OFFERS} is unreadable"]) from None

    def offers(self, on: date) -> tuple[BroadbandOffer, ...]:
        if on > self._valid_until:
            return tuple(replace(offer, monthly_pence=None) for offer in self._offers)
        return self._offers

    def health(self) -> SourceHealthEntry:
        return _health(self.source)
