"""Capture the decision-data snapshots: Glasgow band charges and Ofcom social tariffs.

    uv run python scripts/capture_sources.py            # download, normalise, hash
    uv run python scripts/capture_sources.py --offline  # re-normalise the committed workbook

Build time only; the API never fetches these pages. Outputs go to data/sources/ with a
hashed manifest. A capture is evidence for review, not a reviewed rule: every entry stays
`unverified_check_before_build` until two-person review (ADR 0010).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import zipfile
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from xml.etree import ElementTree

import httpx

DATA = Path(__file__).resolve().parents[2] / "data" / "sources"
BAND_URL = (
    "https://www.gov.scot/binaries/content/documents/govscot/publications/statistics/2019/04/"
    "council-tax-datasets/documents/average-council-tax-per-dwelling/council-tax-by-band-2026-27/"
    "council-tax-by-band-2026-27/govscot%3Adocument/CTAS%2B2026%2B-%2BCouncil%2BTax%2B"
    "Assumptions%2B-%2BCouncil%2BTax%2Bby%2BBand%2B-%2B2026-27.xlsx"
)
BAND_PAGE = "https://www.gov.scot/publications/council-tax-datasets/"
WORKBOOK = DATA / "band-bills" / "council-tax-by-band-2026-27.xlsx"
OFCOM_URL = "https://www.ofcom.org.uk/phones-and-broadband/saving-money/social-tariffs"
BANDS = "ABCDEFGH"
# Ofcom's site is not OGL: reproduction is free if accurate, not misleading and acknowledged.
OFCOM_LICENCE = (
    "Ofcom copyright (not OGL): free reproduction if accurate, not misleading, "
    "acknowledged as Ofcom copyright"
)
HEADERS = {
    "User-Agent": "Unclaimed build-time snapshot capture (hackathon; no scraping at runtime)"
}
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def pence(value: str) -> int:
    return int((Decimal(value) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _rows(workbook: Path) -> list[list[str]]:
    with zipfile.ZipFile(workbook) as archive:
        shared = [
            "".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t"))
            for item in ElementTree.fromstring(archive.read("xl/sharedStrings.xml")).findall(
                "m:si", NS
            )
        ]
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iter(f"{{{NS['m']}}}row"):
        values = []
        for cell in row.findall("m:c", NS):
            value = cell.find("m:v", NS)
            if value is None:
                values.append("")
            else:
                values.append(shared[int(value.text)] if cell.get("t") == "s" else value.text)
        rows.append(values)
    return rows


def band_bills(retrieved_at: str) -> dict:
    rows = _rows(WORKBOOK)
    if rows[0][0].strip() != "COUNCIL TAX BY BAND 2026-27":
        raise SystemExit("unexpected workbook title: refusing to guess")
    header = next(r for r in rows if r[1:9] == [f"Band {b}" for b in BANDS])
    if not header:
        raise SystemExit("band header not found")
    glasgow = [r for r in rows if r and r[0].strip() == "Glasgow City"]
    if len(glasgow) != 1:
        raise SystemExit("expected exactly one Glasgow City row")
    charges = dict(zip(BANDS, (pence(v) for v in glasgow[0][1:9]), strict=True))
    return {
        "schema": "unclaimed.band-bills/1",
        "council": "GLASGOW_CITY",
        "period": {"effective_from": "2026-04-01", "effective_to": "2027-03-31"},
        "component": "council tax only; water and sewerage charges are separate and excluded",
        "council_tax_pence": charges,
        "raw_row": glasgow[0][:9],
        "source": {
            "id": "gov-scot-council-tax-by-band-2026-27",
            "url": BAND_PAGE,
            "last_checked_at": retrieved_at,
            "verification": "unverified_check_before_build",
            "badge": "curated_official_rule",
            "effective_from": "2026-04-01",
            "effective_to": "2027-03-31",
            "licence": "OGL-UK-3.0",
            "role": "decision_data",
        },
        "workbook": {"url": BAND_URL, "sha256": sha256(WORKBOOK.read_bytes())},
    }


def offers(page: bytes, retrieved_at: str) -> dict:
    """Parse Ofcom's tariff table: one <tr> per tariff, cells name/price/speed/availability."""
    document = page.decode("utf-8")
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", document)))
    updated = re.search(r"Last updated: (\d{1,2} \w+ \d{4})", text)
    found = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", document, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) != 4:
            continue
        link = re.search(r'href="([^"]+)"', cells[0])
        name, price, speed, where = (
            re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in cells
        )
        amount = re.fullmatch(r"£ ?(\d+(?:\.\d{2})?) (?:a|per) month", price)
        if amount is None:
            raise SystemExit("unexpected price cell: refusing to guess")
        in_scotland = where.startswith("UK") or "Scotland" in where
        if not in_scotland or "5G" in speed:  # mobile-only SIM tariffs are not home broadband
            continue
        restricted = name.endswith("*")
        name = name.rstrip("*").strip()
        found.append(
            {
                "id": "ofcom-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:70],
                "name": name,
                "monthly_pence": pence(amount[1]),
                "speed": speed,
                "availability": where,
                "provider_url": link[1] if link else None,
                "restricted": restricted,
            }
        )
    if len(found) < 10:
        raise SystemExit(f"parsed only {len(found)} Scottish offers: page layout changed?")
    return {
        "schema": "unclaimed.broadband-offers/1",
        "page_last_updated": updated[1] if updated else None,
        "qualifying_entitlement_ids": ["universal-credit"],
        "qualification_note": (
            "Ofcom: anyone in a household claiming Universal Credit could switch to any listed "
            "tariff; other qualifying benefits are outside the core scope. Tariffs marked "
            "restricted carry an Ofcom footnote (for example zero-income Universal Credit only) "
            "and are not offered as a default."
        ),
        "offers": found,
        "source": {
            "id": "ofcom-social-tariffs",
            "url": OFCOM_URL,
            "last_checked_at": retrieved_at,
            "verification": "unverified_check_before_build",
            "badge": "curated_official_rule",
            "effective_from": None,
            "effective_to": None,
            "licence": OFCOM_LICENCE,
            "role": "decision_data",
        },
        "page_sha256": sha256(page),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    retrieved_at = now()
    outputs = {}
    if not args.offline:
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30) as client:
            WORKBOOK.parent.mkdir(parents=True, exist_ok=True)
            WORKBOOK.write_bytes(client.get(BAND_URL).raise_for_status().content)
            page = client.get(OFCOM_URL).raise_for_status().content
        outputs["offers/ofcom-social-tariffs.json"] = offers(page, retrieved_at)
    outputs["band-bills/glasgow-2026-27.json"] = band_bills(retrieved_at)
    for path, document in outputs.items():
        target = DATA / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
        print("wrote", path)
    manifest = {
        "schema": "unclaimed.source-manifest/1",
        "label": "Public decision-data snapshots only; no household data.",
        "files": {
            str(p.relative_to(DATA)): sha256(p.read_bytes())
            for p in sorted(DATA.rglob("*"))
            if p.is_file() and p.suffix != ".md" and p.name != "manifest.json"
        },
    }
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    sys.exit(main())
