# Unclaimed

**Money left on the table.** One app. Every source. One clear decision: **Which three should I claim first?**

Status: **documentation only**. No application, dependencies, executable tests, provider snapshots or deployment are included. The target is a Glasgow-first entitlement action planner, led by a full-time student and supported by the same engine for working parents.

Start with [the technical PRD](docs/PRD.md), [brief compliance](docs/brief-compliance.md) and [draft API contract](api/openapi.yaml).

| Location | Responsibility |
| --- | --- |
| apps/web/ | Experience layer |
| services/decision/ | Eligibility, reconciliation and ranking |
| services/integration/ | Provider adapters and source resilience |
| data/ | Future public snapshots, rule packs and synthetic fixtures |
| docs/ | Product, architecture, sources, testing and responsible AI |
| docs/adr/ | Five accepted architectural decisions |
| api/ | API-first contract; design only |

## Review setup

Prerequisites: Git and a Markdown/YAML viewer. Clone or open this repository, read docs/PRD.md, then review api/openapi.yaml alongside the architecture. No installation, environment variables or API keys are needed. There is no run command yet. The build must later supply one documented command or container for the entire offline demo, with pinned dependencies and fixtures; this is an unmet implementation gate, not an existing capability.

## Evidence and status

Specifications dated 17 October 2026. Supplied context records live API checks on that date; they were not re-run for this documentation task. Both supplied challenge PDFs were extracted and read; the extended brief controls grading. URLs identify intended authoritative sources, not fresh verification. **Unverified — check before build** means a release blocker for the affected rule. Proposed metrics, deadlines, schemas and heuristics are design decisions rather than measured behaviour.

No remote or push is required. See [contributing](CONTRIBUTING.md).
