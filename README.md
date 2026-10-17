# Unclaimed

**Money left on the table.** One app. Every source. One clear decision: **Which three should I claim first?**

Status: **documentation only**. No application, dependencies, executable tests, provider snapshots or deployment are included. The target is a Glasgow-first entitlement action planner, led by **Jamie, 24, a single parent in Glasgow working about 20h/week**. Alex, a full-time UofG student, is a labelled “same engine, different answer” second run. The core target is six entitlement groups; no AI is needed for the core path.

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
| data/ | Future public snapshots, rule packs and synthetic fixtures |
| docs/ | Product, architecture, sources, testing and responsible AI |
| docs/adr/ | Architectural decisions and review revision |
| api/ | API-first contract; design only |

## Review setup

Prerequisites: Git and a Markdown/YAML viewer. Clone or open this repository, read docs/PRD.md, then review api/openapi.yaml alongside the architecture. No installation, environment variables or API keys are needed. There is no run command yet. The build must later supply one documented command or container for the entire offline demo, with pinned dependencies and fixtures; this is an unmet implementation gate, not an existing capability.

## Evidence and status

Specifications dated 17 October 2026. Supplied context records live API checks on that date; they were not re-run for this documentation task. The baseline documentation records review of both supplied challenge PDFs; the extended brief controls grading. The independent review supplies corrected facts; the source register distinguishes those from official pages checked during this revision. No application/model tests were rerun. **Unverified — check before build** means a release blocker for the affected rule. Proposed metrics, deadlines, schemas and heuristics are design decisions rather than measured behaviour.

Documentation changes use a branch and pull request against `main`, with independent teammate review before merging. Every output is an estimate, never a determination. LISA/Help to Save are unranked information excluded from the headline. See [liability policy](docs/PRD.md#9-liability-and-financial-information-policy), [sources](docs/data-sources.md) and [contributing](CONTRIBUTING.md).
