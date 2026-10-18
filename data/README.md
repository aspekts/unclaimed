# data

Public snapshots, curated rule packs, provenance manifests and synthetic demo fixtures will live here. No personal records or uploaded documents.

Status: [`policyengine/`](policyengine/README.md) holds the pinned PE metadata snapshot and synthetic fixtures (B1). `fixtures/` holds the shared synthetic Jamie and Alex request/response consumer fixtures; CI validates them against OpenAPI. [`sources/`](sources/README.md) holds hashed band-bill and Ofcom snapshots: their provenance record is two-person reviewed, but each snapshot stays `unverified_check_before_build` until a separate change flips it. `rules/` holds the synthetic stand-in and the Glasgow 2026/27 rule packs, hashed in `rules/manifest.json`. Kay and Marcus signed off the Glasgow pack on 18 October 2026 ([review record](../docs/rule-review-glasgow-2026-27.md)); the sources, rules and entitlements behind three open items (#34–#36) stay unverified.
