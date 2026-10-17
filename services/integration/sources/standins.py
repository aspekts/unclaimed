"""Labelled synthetic stand-ins for Kay's adapters, used until her reviewed ones land.

Every value here is illustrative. Each carries a `synthetic` badge, so any assessment that
uses one is degraded. The £1,400 band-B figure is the team's illustrative Jamie bill, not
the official 2026/27 Glasgow charge.
"""

from __future__ import annotations

import re
from datetime import date

from integration.manifest import Source, SourceHealthEntry
from integration.sources.types import (
    BandBill,
    BroadbandOffer,
    Council,
    CouncilResolution,
)


def synthetic_source(source_id: str, url: str) -> Source:
    return {
        "id": source_id,
        "url": url,
        "last_checked_at": None,
        "verification": "unverified_check_before_build",
        "badge": "synthetic",
        "role": "decision_data",
    }


def _health(source_id: str) -> SourceHealthEntry:
    # A stand-in is never "available" evidence.
    return {"source_id": source_id, "status": "unknown", "checked_at": None, "version": None}


GEOGRAPHY = synthetic_source("synthetic-geography", "https://postcodes.io/")
BAND_BILLS = synthetic_source(
    "synthetic-band-bills", "https://www.gov.scot/publications/council-tax-datasets/"
)
OFFERS = synthetic_source(
    "synthetic-broadband-offers",
    "https://www.ofcom.org.uk/phones-and-broadband/saving-money/social-tariffs",
)

# Postcodes compared in canonical form: upper case, no spaces.
_POSTCODES: dict[str, Council] = {"G128QQ": "GLASGOW_CITY", "EH11YZ": "OTHER"}


class SyntheticCouncilResolver:
    def resolve(self, postcode: str) -> CouncilResolution:
        canonical = re.sub(r"\s+", "", postcode).upper()
        return CouncilResolution(_POSTCODES.get(canonical, "UNKNOWN"), GEOGRAPHY)

    def health(self) -> SourceHealthEntry:
        return _health(GEOGRAPHY["id"])


class SyntheticBandBills:
    """Glasgow band B only; every other band is missing, so no bill is guessed."""

    _BILLS = {("GLASGOW_CITY", "B"): 140_000}
    _FROM, _TO = date(2026, 4, 1), date(2027, 3, 31)

    def lookup(self, council: Council, band: str, on: date) -> BandBill | None:
        pence = self._BILLS.get((council, band))
        if pence is None or not self._FROM <= on <= self._TO:
            return None
        return BandBill(council, band, self._FROM, self._TO, pence, None, None, BAND_BILLS)

    def health(self) -> SourceHealthEntry:
        return _health(BAND_BILLS["id"])


class SyntheticOffers:
    _OFFER = BroadbandOffer(
        id="synthetic-social-tariff",
        provider_id="synthetic-provider",
        monthly_pence=1_500,
        qualifying_entitlement_ids=("universal-credit",),
        effective_from=date(2026, 4, 1),
        effective_to=date(2027, 3, 31),
        source=OFFERS,
    )

    def offers(self, on: date) -> tuple[BroadbandOffer, ...]:
        offer = self._OFFER
        start, end = offer.effective_from, offer.effective_to
        if start and end and not start <= on <= end:
            return ()
        return (offer,)

    def health(self) -> SourceHealthEntry:
        return _health(OFFERS["id"])
