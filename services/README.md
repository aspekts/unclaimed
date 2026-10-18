# services

One deployable, two logical layers ([ADR 0001](../docs/adr/0001-three-layer-architecture.md)): `decision/` owns the public API, validation, gates, reconciliation and ranking; `integration/` owns provider adapters. Integration never imports decision (tested).

All backend code is Python ([ADR 0008](../docs/adr/0008-python-backend.md)). `integration/manifest.py` defines the public `Source` and internal `SourceManifestEntry` types (Kay's design); tests keep `Source` identical to the OpenAPI schema. `integration/adapters/gov_uk_freshness.py` is Kay's GOV.UK freshness adapter. It is tested offline but not wired in, because ADR 0007 Q2 omits the badge from this slice. The PolicyEngine manifest emits a `source` entry in the `SourceManifestEntry` shape.

Status: B2 orchestration ([ADR 0009](../docs/adr/0009-b2-orchestration-decisions.md)). All six routes are implemented against [`api/openapi.yaml`](../api/openapi.yaml) 0.5.0. Assessments and questions run the real pipeline; the catalogue and rule routes serve the loaded rule pack. By default they use the Glasgow 2026/27 pack and committed official snapshots ([wiring](#sources-and-wiring)); the labelled synthetic stand-ins remain for tests and CI. Kay and Marcus signed off the pack on 2026-10-18 ([review record](../docs/rule-review-glasgow-2026-27.md)). The sources behind three items open at sign-off (#34–#36) and the band-charge and offer snapshots (issue #12) are still unverified, so assessments stay `degraded=true`.

## Assessment pipeline

`decision/assessment.py` orchestrates; each step is a separate module:

1. `household.py` gives a read-only view of validated facts, where missing means unknown.
2. A `RulePack` (`rules/types.py`: the shared interface) decides the student UC/CTR gates and the council-tax route **before** any calculation. A confirmed exclusion sends `is_uc_eligible=false`. A CTR exclusion or zero liability sends CTR take-up false and requests no CTR output, because PE 2.135.3 has no CTR eligibility input.
   The pack is hybrid ([ADR 0010](../docs/adr/0010-shared-engine-split.md)). Hashed JSON in `data/rules/<version>/pack.json` holds metadata, questions, sources, dated rule definitions and every rule number. Python predicates keyed by rule ID (`rules/glasgow.py` for the default Glasgow pack, `rules/standin.py` for the synthetic stand-in) hold the logic. `rules/loader.py` binds the two and refuses broken packs, and rules outside their dates yield unknown.
3. Exemption or SPD is applied first; PE sees only the residual as `council_tax`. The gross baseline prefers a band-bill snapshot when the band is known (`integration/sources/types.py`).
4. `integration/policyengine/household.py` batches every take-up/route combination, in each "world" (unknown facts resolved against or for the household), into one PE request per input signature, so at most two. PE defaults a formula variable on every entity that leaves it unset once any entity sets it, so scenarios that set different inputs never share a situation. Pence ↔ GBP conversion happens only there.
5. `portfolio.py` values every feasible subset of at most three actions jointly, including the empty set. It applies slots, prerequisites and exclusive groups, then selects and orders the plan. The value objective, scenario bounds and tie-breaks are in its docstring and ADR 0009.
6. Reconciliations record each gate that overrode or withheld a model value. A provider failure omits the PE claims and keeps independent results (`ADAPTER_ERROR`, degraded), or returns 503 when nothing independent remains.

`questions.py` asks only the registry questions that would resolve an open gate or amount, ordered by decision impact with rule-pack order breaking ties. It classifies candidate gates and liability routes structurally, without a PE call; see [ADR 0013](../docs/adr/0013-question-decision-impact.md). `POST /v1/councils/resolve` resolves a postcode (Q1) without echoing or storing it. `decision/profiles.py` holds the labelled synthetic households: the offline-demo allowlist and the golden cases.

### Sources and wiring

`decision/wiring.py` picks the rule pack and adapters. The real ones are the defaults:

| Variable | Default | Alternative |
| --- | --- | --- |
| `UNCLAIMED_RULE_PACK` | `glasgow-2026-27`: official sources, real parameters, signed off 2026-10-18 with open items #34–#36 | `synthetic-b2-standin` |
| `UNCLAIMED_DECISION_DATA` | `snapshot`: Scottish Government band charges and Ofcom tariffs in [`data/sources`](../data/sources) | `synthetic` |
| `UNCLAIMED_GEOGRAPHY` | `postcodes_io`: live lookup by GSS code, one retry, falls back to manual selection | `synthetic` (CI) |

Any unverified decision data in a response keeps it `degraded=true` (`decision/evidence.py`). Scottish CTR amounts from the model are withheld after failing the [independent validation check](../docs/validation/ctr-independent-check.md). CTR shows as an unknown-valued action with an `unresolved` reconciliation. UC and SCP agreed with the check for Jamie. Every PE request sets `brma=GREATER_GLASGOW`, because the model's default is LOTHIAN.

Shared frontend fixtures are generated from the pipeline: `uv run python scripts/build_consumer_fixtures.py`. CI fails if they are stale.

## Run

Python 3.13 via [uv](https://docs.astral.sh/uv/). From `services/`:

```sh
uv sync                                                   # API + tests, no PolicyEngine (~50 MB)
uv run python scripts/serve.py                            # offline API on 127.0.0.1:8000
uv run pytest                                             # what CI runs
uv run ruff check . && uv run ruff format --check .
```

`scripts/serve.py` is the one-command offline start. It binds `127.0.0.1` with no access log and sets `UNCLAIMED_GEOGRAPHY=synthetic` when unset, so a postcode never leaves the machine: only the bundled synthetic postcodes are recognised (`G12 8QQ` is Glasgow), and any other falls back to manual council selection. Everything else keeps the app's defaults: the Glasgow pack, committed snapshots and recorded PolicyEngine fixtures, so an unrecorded household's calculation fails as `UNAVAILABLE`. For any other household, start it with `UNCLAIMED_PE_PROVIDER=local uv run --extra policyengine python scripts/serve.py`; startup then preloads the model. Any variable set in the environment wins, and the app's own defaults are unchanged.

To run uvicorn directly, keep `--no-access-log` (`uv run uvicorn decision.app:app --port 8000 --no-access-log`): access logs record URLs, and the API must not log anything a client puts there.

`UNCLAIMED_PE_PROVIDER` selects the calculation provider:

| Value | Behaviour |
| --- | --- |
| `fixture` (default) | Replays recorded synthetic calculations from [`data/policyengine`](../data/policyengine). Unrecorded households fail as `UNAVAILABLE`; nothing is substituted |
| `local` | Pinned `policyengine-uk` in-process; needs `uv sync --extra policyengine` (~360 MB). Preloaded at startup. Reuses one tax-benefit system per process; `UNCLAIMED_PE_REUSE_SYSTEM=0` builds a fresh simulation per request |
| `off` | Every calculation fails as `UNAVAILABLE`; for degraded-path testing |

Each assessment's model calls share one deadline: `UNCLAIMED_PE_BUDGET_SECONDS` (default 2) from the first call, capped by `UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS` (default 5) from the start of the assessment. A call past it fails as `ADAPTER_ERROR` with `degraded=true`; independent results survive, and 503 is returned only when none remain. An abandoned call cannot be killed, so it finishes under the model lock and its result is discarded; a later call waits at most its own remaining budget for that lock. Values below 0.01s, or a budget above the deadline, stop startup. With `UNCLAIMED_PE_REUSE_SYSTEM=0` a fresh simulation (~2.3s p95) usually exceeds the default budget.

Hosted PolicyEngine is deliberately not implemented: [ADR 0007](../docs/adr/0007-hackathon-contract-decisions.md) keeps it disabled until the hosted model matches the local pin.

### Hosted manual assessments

`services/Dockerfile` installs the pinned PolicyEngine extra and defaults to
`UNCLAIMED_PE_PROVIDER=local`. Manual onboarding sends `mode=live`, so the local
model calculates the supplied facts, including frontend-generated person IDs,
entered savings and changed income. No household data is sent to a hosted model.
Bundled `offline_demo` assessments still use the recorded fixture provider when
the local provider is selected, keeping their displayed sample-data description
accurate. An unavailable local model leaves independent results available; it
never substitutes a sample household's calculation.

The command-line default remains `fixture`; `compose.yaml` explicitly selects
it for the offline demo. To calculate arbitrary manual inputs with Compose,
set the API service's `UNCLAIMED_PE_PROVIDER` environment value to `local`.
On Railway, remove any old `UNCLAIMED_PE_PROVIDER=fixture` override or set it to
`local` before deploying this image. The local model increases image size and
startup time; it is preloaded before serving requests.

## Contract and validation

The OpenAPI document is the only schema. Requests and tests validate against it directly; there are no parallel Pydantic models. Swagger UI at `/docs`, ReDoc at `/redoc`, and `/openapi.json` serve this same contract, with a relative server URL so requests work both directly and through the web app's `/api` proxy. On Railway, open the web app at `/api/docs` to explore and call the API. Order: media type (415) → size ≤64 KiB, including chunked bodies (413) → strict JSON with no duplicate keys or NaN (400) → schema (422) → cross-field rules (422). Cross-field rules cover exactly one self, unique people, the typed answer registry, duplicates, skipped-and-answered questions and contradictions. Error details carry a JSON path and fixed text; they never echo request values or property names. GET routes reject any query string. Every API operation response, including unknown routes and 500s, uses the six-field envelope. API responses and documentation use `Cache-Control: no-store`.

`decision/invariants.py` checks the assessment rules the schema cannot express. Synthetic evidence implies `degraded`, and source references must resolve. Expected values stay null while ranking is uncalibrated. Ranks run 1..n with prerequisites first, ranges are ordered, and relief never exceeds liability. The plan, `trade_offs` and omissions are disjoint and, given the pre-selection candidates, cover every unselected one. Mocks, golden cases and every shared consumer fixture in [`data/fixtures`](../data/fixtures) are tested against the schema and these rules; they are a test gate and are not checked per request.

`offline_demo` accepts only the bundled synthetic profiles in `decision/profiles.py`. `earnings_scenarios_annual_pence` returns 422 until B5.

## Rate limiting

Every path, unknown ones included, is rate-limited per client by `decision/rate_limit.py` before any handler reads the body, so an over-limit request gets 429 rather than 413. Each client has an in-memory token bucket for all requests (`UNCLAIMED_RATE_LIMIT_PER_MINUTE`, default 60). The expensive POST routes (assessments, questions, councils) also draw on a stricter bucket (`UNCLAIMED_RATE_LIMIT_POST_PER_MINUTE`, default 20). The burst equals the per-minute limit, and `0` disables a limit. A 429 uses the error envelope with `RATE_LIMITED`, `no-store` and an integer `Retry-After` (seconds until one token is free, at least 1); there are no `X-RateLimit-*` headers.

The client is the socket peer. `X-Forwarded-For` is ignored unless `UNCLAIMED_TRUST_PROXY=1`, and then only its right-most address is used. Addresses are never logged or stored: buckets are keyed by an HMAC-SHA256 under a random per-process secret, so keys mean nothing after a restart. At most 10,000 clients are held (least recently seen evicted first), and clients idle for 10 minutes are dropped. The limiter is per process, so several workers each apply their own limit.

## Privacy and performance checks

`tests/test_privacy.py` drives the assessment, question and council routes with sentinel household values and a sentinel postcode while capturing every log record at DEBUG (root, uvicorn, FastAPI, Starlette, httpx, httpcore), every warning, stdout and stderr. No sentinel may appear there, in any error envelope, or in a council response, including when postcodes.io is unreachable. The app pins the `httpx` and `httpcore` loggers at WARNING, because httpx logs each outbound URL at INFO and the postcodes.io URL holds the postcode, and routes warnings through logging. An unhandled exception is answered with the 500 envelope inside the app (a prebuilt one if that fails) and logged by type only, so its message, which may hold household values, never reaches the server log. The `secret-scan` workflow runs pinned gitleaks over all history with [`.gitleaks.toml`](../.gitleaks.toml).

`scripts/measure_api.py` records the PRD timing row: cold start (process start to first response, including the model preload) and p50/p95/max over 100 distinct synthetic 10-person `POST /v1/assessments` requests through the ASGI app, offline. Recorded fixtures hold no 10-person households, so it needs the local provider:

```sh
uv run --extra policyengine python scripts/measure_api.py --label "<named demo hardware>"   # --json too
```

It prints the machine (platform, CPU, logical CPUs, RAM, versions) with the numbers. The target is p95 under 2 s and nothing over the 5 s deadline, recorded on the named demo hardware; a run elsewhere is indicative only. `scripts/measure_pe.py` times the provider alone.

Recorded by Marcus, 18 October 2026, on his MacBook (Apple M2, 8 logical CPUs, 8 GB RAM, macOS 26.5.2 arm64; Python 3.13.13, `policyengine-uk` 2.135.3, FastAPI 0.143.3). **Unverified — confirm this is the demo laptop**; the run was not given a named `--label`.

| Measure | Seconds |
| --- | --- |
| Imports, including `policyengine_uk` | 3.576 |
| App built | 4.574 |
| Startup done (model warm) | 5.100 |
| First response (cold start) | 5.247 |
| First request alone | 0.147 |
| Warm p50 / p95 / max, 100 synthetic 10-person households | 0.0480 / 0.0757 / 0.3851 |

Target met: p95 under 2 s and max under the 5 s deadline. Cold start is process start to first response, so the model preload happens before the API accepts traffic.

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
