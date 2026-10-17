# data/policyengine

Pinned PolicyEngine evidence for the calculation adapter. Public model metadata and synthetic fixtures only; no household data.

- `manifest.json`: package pins (`policyengine-uk` 2.135.3, `policyengine-core` 3.33.4, Python 3.13), SHA-256 of the snapshot and every fixture, and a hashed comparison with the hosted API capture. The hosted files themselves are not committed.
- `metadata-policyengine-uk-2.135.3.json`: the 20 allowlisted variables, introspected from the local package in the hosted `/uk/metadata` field shape.
- `fixtures/`: synthetic recordings made with the local model (reference `policyengine_uk.Simulation` path) with networking disabled. Jamie is the supplied regression. The Alex diagnostics show why student gates must run before calculation; the MAIDSTONE variant shows that region, not local authority, selects Scotland's CTR scheme. Each `assessment-*` file is the single batched request the API sends for a bundled profile. They are model estimates, not award oracles.

Regenerate with the scripts in [`services/`](../../services/README.md#policyengine-adapter); the fixture provider refuses any file whose hash differs from the manifest.
