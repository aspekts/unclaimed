# services

One deployable, two logical layers ([ADR 0001](../docs/adr/0001-three-layer-architecture.md)): `decision/` owns the public API, validation, gates, reconciliation and ranking; `integration/` owns provider adapters. Integration never imports decision (tested).

The services are mixed-language for now. The deployable API is Python. Kay's source-manifest types and GOV.UK freshness adapter are TypeScript (`integration/manifest.ts`, `integration/adapters/`) and run under Node's built-in test runner in CI. The Python server does not call the freshness adapter, because ADR 0007 Q2 omits the badge from this slice. The PolicyEngine manifest emits a `source` entry in the `SourceManifestEntry` shape, and a test parses `manifest.ts` to keep the two in step.

Status: B1 skeleton. All five routes, the envelope and request validation are implemented against [`api/openapi.yaml`](../api/openapi.yaml). Assessment and question responses are deterministic, honest mocks: degraded, no invented money, no actions. Calculation orchestration is B2.

## Run

Python 3.13 via [uv](https://docs.astral.sh/uv/). From `services/`:

```sh
uv sync                                                   # API + tests, no PolicyEngine (~50 MB)
uv run uvicorn decision.app:app --port 8000 --no-access-log
uv run pytest                                             # what CI runs
uv run ruff check . && uv run ruff format --check .
node --test "integration/__tests__/*.test.ts"             # Kay's TypeScript tests
```

Keep `--no-access-log`: access logs record URLs, and the API must not log anything a client puts there.

`UNCLAIMED_PE_PROVIDER` selects the calculation provider:

| Value | Behaviour |
| --- | --- |
| `fixture` (default) | Replays recorded synthetic calculations from [`data/policyengine`](../data/policyengine). Unrecorded households fail as `UNAVAILABLE`; nothing is substituted |
| `local` | Pinned `policyengine-uk` in-process; needs `uv sync --extra policyengine` (~360 MB). Preloaded at startup |
| `off` | Every calculation fails as `UNAVAILABLE`; for degraded-path testing |

Hosted PolicyEngine is deliberately not implemented: [ADR 0007](../docs/adr/0007-hackathon-contract-decisions.md) keeps it disabled until the hosted model matches the local pin.

## Contract and validation

The OpenAPI document is the only schema. Requests and tests validate against it directly; there are no parallel Pydantic models and FastAPI's generated docs are off. Order: media type (415) → size ≤64 KiB, including chunked bodies (413) → strict JSON with no duplicate keys or NaN (400) → schema (422) → cross-field rules (422). Cross-field rules cover exactly one self, unique people, the typed answer registry, duplicates, skipped-and-answered questions and contradictions. Error details carry a JSON path and fixed text; they never echo request values or property names. GET routes reject any query string. Every response, including unknown routes and 500s, uses the six-field envelope and `Cache-Control: no-store`.

`decision/invariants.py` checks the assessment rules the schema cannot express. Synthetic evidence implies `degraded`, and source references must resolve. Expected values stay null while ranking is uncalibrated. Ranks run 1..n with prerequisites first, ranges are ordered, and relief never exceeds liability. Mocks and every shared consumer fixture in [`data/fixtures`](../data/fixtures) are tested against the schema and these rules.

`offline_demo` accepts only bundled synthetic profiles (the OpenAPI Jamie example). `earnings_scenarios_annual_pence` returns 422 until B5. Rate limiting (429) is not implemented yet.

## PolicyEngine adapter

`integration/policyengine` validates every request against a pinned metadata snapshot before dispatch. Checks cover allowlisted variables, entity placement, membership, period, type, enum values, and explicit `region` and `local_authority`. After a calculation, any missing, null or non-finite requested output is an `ADAPTER_ERROR`, even when the provider reported success. Requests may contain only null placeholders for requested outputs.

Refresh the snapshot and fixtures after changing the allowlist or pin:

```sh
uv run --extra policyengine python scripts/capture_pe_metadata.py \
  --hosted-metadata <scratch uk-metadata.json> --hosted-specification <scratch specification.json>
uv run --extra policyengine python scripts/record_pe_fixtures.py   # network disabled
uv run --extra policyengine pytest -m policyengine                 # local model == fixtures
```

Never commit hosted captures or real household data.
