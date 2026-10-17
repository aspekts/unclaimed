"""Ports for Kay's decision-data adapters: geography, band bills and broadband offers.

Each adapter returns normalised data with its public `Source`, or raises `SourceError`.
The decision layer never sees provider payloads. Money is integer GBP pence.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Literal, Protocol

from integration.manifest import Source, SourceHealthEntry

Council = Literal["GLASGOW_CITY", "OTHER", "UNKNOWN"]


class SourceFailure(StrEnum):
    UNAVAILABLE = "unavailable"  # outage, timeout or 429 after the permitted retry
    MALFORMED = "malformed"  # payload failed validation
    EXPIRED = "expired"  # outside its reviewed effective period: cannot enable numbers


class SourceError(Exception):
    """Typed failure. `issues` are internal diagnostics: never copy them into responses."""

    def __init__(self, kind: SourceFailure, issues: list[str] | None = None):
        super().__init__(kind.value)
        self.kind = kind
        self.issues = issues or []


@dataclass(frozen=True)
class CouncilResolution:
    council: Council  # UNKNOWN when nothing matched
    source: Source


@dataclass(frozen=True)
class BandBill:
    """One council's gross band charge for a period, before any relief.

    Water and sewerage stay separate: council-tax relief applies to `council_tax_pence`.
    """

    council: Council
    band: str
    effective_from: date
    effective_to: date
    council_tax_pence: int
    water_pence: int | None
    sewerage_pence: int | None
    source: Source


@dataclass(frozen=True)
class BroadbandOffer:
    id: str
    provider_id: str
    monthly_pence: int | None  # None: price not verified, so no saving can be stated
    qualifying_entitlement_ids: tuple[str, ...]  # any one actual award qualifies
    effective_from: date | None
    effective_to: date | None
    source: Source
    nationwide: bool = True  # available UK-wide or across Scotland, not one region
    restricted: bool = False  # extra conditions beyond the qualifying award (e.g. nil income)
    apply_url: str | None = None


class CouncilResolver(Protocol):
    def resolve(self, postcode: str) -> CouncilResolution: ...

    def health(self) -> SourceHealthEntry: ...


class BandBillSnapshot(Protocol):
    def lookup(self, council: Council, band: str, on: date) -> BandBill | None: ...

    def health(self) -> SourceHealthEntry: ...


class OfferCatalogue(Protocol):
    def offers(self, on: date) -> tuple[BroadbandOffer, ...]: ...

    def health(self) -> SourceHealthEntry: ...
