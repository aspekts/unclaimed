# Unclaimed

🥇 **Winner, BlackRock track, GUTS 2026.** [Live demo](https://web-production-82b74.up.railway.app)

**Money left on the table.** One app. Every source. One clear decision: **Which three should I claim first?**

Status: **in build**. The backend (Python 3.13, FastAPI) is in [`services/`](services/README.md): all six API routes, the PolicyEngine adapter, the Glasgow 2026/27 rule pack, hashed band-bill and Ofcom snapshots and the postcodes.io resolver. The Next.js frontend is in [`apps/web/`](apps/web/README.md). Backend and frontend tests and a secret scan run in CI. Kay and Marcus signed off the rule pack on 18 October 2026 ([review record](docs/rule-review-glasgow-2026-27.md)), but three of its sources (issues #34–#36), the snapshots and the postcode resolver are still **Unverified — check before build**, so every assessment is `degraded=true`. A live Railway demo is available at [web-production-82b74.up.railway.app](https://web-production-82b74.up.railway.app) (synthetic sample households and recorded calculations). The target is a Glasgow-first entitlement action planner, led by **Jamie, 24, a single parent in Glasgow working about 20h/week**. Alex, a full-time UofG student, is a labelled “same engine, different answer” second run. The core target is six entitlement groups; no AI is needed for the core path.

Start with [the technical PRD](docs/PRD.md), [team PRD index](docs/prd/README.md), [backend PRD](docs/prd/backend.md), [frontend PRD](docs/prd/frontend.md), [shared handoff contract](docs/prd/interfaces.md), [brief compliance](docs/brief-compliance.md) and [draft API contract](api/openapi.yaml).

| Team member | Ownership |
| --- | --- |
| Marcus (`aspekts`) | Calculation/API layer, PE adapter, orchestration and PE-facing student gates/reconciliation |
| Kay (`naykakashima`) | Non-PE sources, curated rules data, snapshots/provenance and source-health aggregation; starts with optional GOV.UK freshness |
| Marcus + Kay | Shared decision engine; suggested default: Marcus ranking/interactions, Kay rule loading/entries, confirmed at kickoff |
| Abdu (`abdurazzag`) + Sophina (`sophinaa`) | Frontend design and engineering, flows, visual system and accessibility; internal split confirmed at kickoff |
| Pedro (`PedroMarkFernandes`) | PM across both teams: personas/sign-off, living PRDs, compliance, organiser questions, scope, demo/pitch and user testing |

| Location | Responsibility |
| --- | --- |
| apps/web/ | Experience layer |
| services/decision/ | Eligibility, reconciliation and ranking |
| services/integration/ | Provider adapters and source resilience |
| data/ | Public snapshots, rule packs, PolicyEngine metadata and synthetic fixtures |
| docs/ | Product, architecture, sources, testing and responsible AI |
| docs/adr/ | Architectural decisions and review revision |
| api/ | API-first contract; implemented by `services/` and validated in its tests |

## Review setup

Prerequisites: Git and a Markdown/YAML viewer for the documents; Python 3.13 and [uv](https://docs.astral.sh/uv/) for the backend; Node 22.18 or later for the frontend. Read docs/PRD.md, then review api/openapi.yaml alongside the architecture. No API keys are needed. Run, test and lint commands are in [services/README.md](services/README.md#run) and [apps/web/README.md](apps/web/README.md#run). CI runs [`services.yml`](.github/workflows/services.yml) (`uv sync --locked`, `ruff check`, `ruff format --check` and `pytest` on recorded synthetic fixtures, with no PolicyEngine install), [`web.yml`](.github/workflows/web.yml) (lint, type checks, tests and build) and [`secret-scan.yml`](.github/workflows/secret-scan.yml) (gitleaks). `services/scripts/serve.py` starts the backend offline in one command, and the frontend starts separately.

## Run the offline demo

One command, with Docker and no keys, runs the API and the web app together:

```sh
docker compose up --build    # http://localhost:3000
```

[`compose.yaml`](compose.yaml) builds [`services/Dockerfile`](services/Dockerfile) (recorded PolicyEngine fixtures, committed snapshots, synthetic postcode resolver) and [`apps/web/Dockerfile`](apps/web/Dockerfile), which proxies `/api/v1` to the API container. Only port 3000 is published. Both images build from the repository root.

The API image includes the pinned local calculation model and defaults to it for
manual assessments; bundled samples remain recorded calculations. Compose
explicitly selects fixture-only mode for this offline demo. See
[hosted manual assessments](services/README.md#hosted-manual-assessments) for the
provider settings and deployment requirements.

Interactive [API docs](https://web-production-82b74.up.railway.app/api/docs), [ReDoc](https://web-production-82b74.up.railway.app/api/redoc) and the [OpenAPI schema](https://web-production-82b74.up.railway.app/api/openapi.json) are served through the same web origin. Swagger’s **Try it out** calls the running demo API.

The [judges’ demo script](docs/demo-script.md) includes five- and three-minute runs, checked sample walkthroughs and recorded-failure fallbacks.

## Evidence and status

Specifications dated 17 October 2026. Supplied context records live API checks on that date; they were not re-run for this documentation task. The baseline documentation records review of both supplied challenge PDFs; the extended brief controls grading. The independent review supplies corrected facts; the source register distinguishes those from official pages checked during this revision. Backend tests replay recorded synthetic model fixtures; passing them is not evidence that any rule or source is verified. **Unverified — check before build** means a release blocker for the affected rule. Proposed metrics, deadlines, schemas and heuristics are design decisions rather than measured behaviour.

Documentation changes use a branch and pull request against `main`, with independent teammate review before merging. Every output is an estimate, never a determination. LISA/Help to Save are unranked information excluded from the headline. See [liability policy](docs/PRD.md#9-liability-and-financial-information-policy), [sources](docs/data-sources.md) and [contributing](CONTRIBUTING.md).
