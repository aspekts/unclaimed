# Team PRDs

17 October 2026 · Documentation only; no application, snapshots or executable tests are delivered here.

The [technical PRD](../PRD.md) fixes the product scope and acceptance gates. These team PRDs translate it into work and handoffs; they do not supersede it. Read the [architecture](../architecture.md), [decision engine](../decision-engine.md), [source register](../data-sources.md), [PolicyEngine adapter](../policyengine-integration.md), [test strategy](../testing-strategy.md), [brief compliance](../brief-compliance.md), [ADRs](../adr/README.md) and [OpenAPI](../../api/openapi.yaml) alongside them. The extended challenge brief controls grading. Repository decisions take precedence over the background review, which takes precedence over the original context brief.

| Document | Use |
| --- | --- |
| [Backend PRD](backend.md) | Endpoints, adapters, rules, calculation correctness, tests and per-person milestones |
| [Frontend PRD](frontend.md) | Journeys, design system, screens, components, engineering, accessibility and per-person milestones |
| [Handoff contract](interfaces.md) | Exact consumer fields, accountable backend owners, examples and unresolved API gaps |

## People and ownership

| Person | GitHub | Accountable scope |
| --- | --- | --- |
| Marcus | `aspekts` | Calculation and API layer: public contract/endpoints, validation/envelope, PE adapter, orchestration and PE-facing student gates/reconciliation |
| Kay | `naykakashima` | Data sources and rules data: GOV.UK freshness first; then geography, band bills, Ofcom offers, curated rules, snapshot/provenance format and source-health semantics |
| Marcus + Kay | As above | Shared decision engine. Suggested default to confirm at kickoff: Marcus implements ranking/interactions and evaluation; Kay implements rule-pack loading and curated entries; each reviews the other's policy-facing work |
| Abdu + Sophina | `abdurazzag`, `sophinaa` | Frontend design and engineering together, including flows, visual system, accessible UI and API consumption. Suggested workstream split in [frontend milestones](frontend.md#milestones-and-acceptance); confirm at kickoff without assuming either person's job title |
| Pedro | `PedroMarkFernandes` | Repo access confirmed in the task; role is an open question. No assigned deliverable |

Marcus owns the common HTTP implementation, including `/v1/sources/health`; Kay owns that endpoint's source-status aggregation, payload meaning and acceptance fixtures. This preserves one API owner and one accountable source-health owner.

## Kickoff and change rules

- [ ] Four assigned teammates confirm the suggested shared-engine and frontend workstream splits; ask Pedro which role, if any, he will take.
- [ ] Review [interface gaps](interfaces.md#open-contract-questions) before wiring affected controls. Marcus changes OpenAPI first if the team approves a contract extension; Kay reviews evidence semantics; Abdu and Sophina review consumer impact.
- [ ] Keep Jamie primary, Alex a labelled second run, six core groups and up to three feasible actions. No £/minute ranking, invented probabilities or financial products in the headline.
- [ ] Build manual intake, accessible dependency lists and templates first. Graph, elaborate effort map, earnings chart, uploads, change detection and request coalescing remain optional/stretch as the technical PRD specifies.
- [ ] Treat **Unverified — check before build** as a blocker for the affected capability, not permission to fabricate data. Record a second named reviewer for every enabled rule.

The old SWE/Designer numbers do not identify people reliably. Existing docs now use the named component owners where scope is clear; frontend subdivisions and other ambiguities stay explicit kickoff decisions. No historic designer-to-person mapping is asserted.
