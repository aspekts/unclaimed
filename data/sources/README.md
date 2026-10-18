# data/sources

Decision-data snapshots captured at build time by [`services/scripts/capture_sources.py`](../../services/scripts/capture_sources.py). The API never fetches these pages at runtime. `manifest.json` hashes every file, and the adapters (`services/integration/sources/snapshots.py`) refuse any file that does not match.

- `band-bills/council-tax-by-band-2026-27.xlsx`: the Scottish Government's *Council Tax by band 2026-27* workbook (OGL v3, page updated 31 March 2026; re-downloaded 2026-10-18, hash unchanged), committed unmodified.
- `band-bills/glasgow-2026-27.json`: Glasgow City's council-tax-only charges per band, normalised to integer pence (A £1,137.33 to H £4,179.70; B £1,326.89, D £1,706.00). Water and sewerage are excluded.
- `offers/provider-checks.json`: per-offer manual provider-page check (price, qualification, exit terms, status) and a `valid_until` date. Past it, or where a provider page contradicts Ofcom, the price is unknown, so no saving is stated.
- `source-provenance.json`: URL, hash, dates, licence, owner and reviewer for each source, plus the Glasgow application links (links only; `reviewer` stays null until the two-person review).
- `offers/ofcom-social-tariffs.json`: the 17 home-broadband social tariffs available in Scotland from Ofcom's table (page updated 2 October 2026), with provider links. Mobile-only (5G SIM) tariffs are excluded, and footnoted tariffs are marked `restricted`. Only the page hash is kept, not the page itself.

Ofcom's page is Ofcom copyright, not OGL: reproduction needs accuracy, no misleading use and acknowledgement. Every source stays `unverified_check_before_build` until Kay's two-person review ([ADR 0010](../../docs/adr/0010-shared-engine-split.md)), so assessments using them are degraded. Glasgow's pages blocked automated access on 2026-10-17 but loaded for single link checks on 2026-10-18; only links are recorded, nothing is captured, and bot challenges are never bypassed.
