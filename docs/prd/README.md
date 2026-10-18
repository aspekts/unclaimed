# Team PRDs

17 October 2026 · These PRDs are documentation. The backend, hashed source snapshots and backend tests are in [`services/`](../../services/README.md) and [`data/`](../../data/README.md); the frontend and its tests are in [`apps/web/`](../../apps/web/README.md). All persona sign-offs below remain pending.

The [technical PRD](../PRD.md) fixes the product scope and acceptance gates. These team PRDs translate it into work and handoffs; they do not supersede it. Read the [architecture](../architecture.md), [decision engine](../decision-engine.md), [source register](../data-sources.md), [PolicyEngine adapter](../policyengine-integration.md), [test strategy](../testing-strategy.md), [brief compliance](../brief-compliance.md), [ADRs](../adr/README.md) and [OpenAPI](../../api/openapi.yaml) alongside them. The extended challenge brief controls grading. Repository decisions take precedence over the background review, which takes precedence over the original context brief.

| Document | Use |
| --- | --- |
| [Backend PRD](backend.md) | Endpoints, adapters, rules, calculation correctness, tests and per-person milestones |
| [Frontend PRD](frontend.md) | Journeys, design system, screens, components, engineering, accessibility and per-person milestones |
| [Handoff contract](interfaces.md) | Exact consumer fields, accountable backend owners, examples and unresolved API gaps |
| [PM milestone track](#milestone-level-pm-track) | Pedro’s tasks, persona sign-off and compliance acceptance criteria for B0–B5/F0–F5 |

## People and ownership

| Person | GitHub | Accountable scope |
| --- | --- | --- |
| Marcus | `aspekts` | Calculation and API layer: public contract/endpoints, validation/envelope, PE adapter, orchestration and PE-facing student gates/reconciliation |
| Kay | `naykakashima` | Data sources and rules data: GOV.UK freshness first; then geography, band bills, Ofcom offers, curated rules, snapshot/provenance format and source-health semantics |
| Marcus + Kay | As above | Shared decision engine. Suggested default to confirm at kickoff: Marcus implements ranking/interactions and evaluation; Kay implements rule-pack loading and curated entries; each reviews the other's policy-facing work |
| Abdu + Sophina | `abdurazzag`, `sophinaa` | Frontend design and engineering together, including flows, visual system, accessible UI and API consumption. Suggested workstream split in [frontend milestones](frontend.md#milestones-and-acceptance); confirm at kickoff without assuming either person's job title |
| Pedro | `PedroMarkFernandes` | PM across both teams: personas/sign-off, PRD upkeep, brief compliance, organiser questions, scope decisions, demo/pitch and user testing |

Marcus owns the common HTTP implementation, including `/v1/sources/health`; Kay owns that endpoint's source-status aggregation, payload meaning and acceptance fixtures. This preserves one API owner and one accountable source-health owner.

## Product management

Pedro (`PedroMarkFernandes`) is PM across the backend (Marcus, Kay) and frontend (Abdu, Sophina) teams, as agreed by Marcus. He owns:

1. **Personas and sign-off:** maintain Jamie as lead and the student personas; check that design and engineering serve their decisions. Sign off a persona check for every B0–B5 and F0–F5 milestone before acceptance.
2. **Living PRDs:** maintain [the technical PRD](../PRD.md) and these team PRDs, resolve contradictions explicitly and triage every open-questions list, assigning an owner and next action.
3. **Brief compliance:** maintain [the compliance matrix](../brief-compliance.md) and check the submission checklist before each milestone; record evidence and gaps.
4. **Organiser questions:** own the [day-one checklist](../PRD.md#day-1-organiser-checklist-answers-pending), obtain answers on collection/scraping, source counting, AI disclosure and demo expectations, and record dated answers in the docs.
5. **Scope decisions:** make the final decision on scope cuts under time pressure after input from the affected owners; record the cut, reason, persona impact and affected acceptance criteria so engineering can proceed.
6. **Demo and pitch:** own the shared demo script, pitch narrative and judging story, including the live **“disable a data source”** moment and useful degraded results. Lead with [ADR 0012](../adr/0012-explain-trade-offs.md): “Each source tells Jamie what they might get; none can say which three first, because the claims interact. We compare every feasible combination, pick the best, and show what it beat and why.” Use the final clause only once `trade_offs[]` is merged.
7. **User testing:** recruit and run quick student tests and Jamie-like parent proxy sessions; seek a money adviser's review of Jamie's case, and feed findings and resulting decisions back into the PRDs.

Pedro is the escalation point for scope and persona questions. He has final scope-cut authority and persona sign-off; Marcus/Kay retain backend engineering ownership and two-person policy review, while Abdu/Sophina retain frontend design and engineering ownership. Owners bring evidence, feasibility and proposed cuts to Pedro; he records decisions across the PRDs and handoff contract. PM sign-off does not waive verification, privacy or correctness gates. Any proposed change to the six-group baseline or brief requirements must be recorded as a conflict and compliance gap before affected acceptance criteria change.

### Milestone-level PM track

The B/F pairs below coordinate PM work; each retains its own engineering exit gate and dependencies. Pedro records a dated persona sign-off with reviewed evidence, compliance status, open issues/owners and scope decisions in the relevant PRD at each gate. All sign-offs, tests and organiser answers remain pending; this documentation does not pass a milestone.

| Existing milestones | Pedro's tasks | PM acceptance criteria |
| --- | --- | --- |
| B0: kickoff/contract; F0: kickoff/design contract | Confirm Jamie/student needs with both teams; review flows and API gaps; triage open questions; take day-one questions to organisers; draft the demo/pitch story | Persona checks signed for B0 and F0; named owner/next action for each question; dated organiser answers or explicit pending/blocking status; submission checklist reviewed |
| B1: adapter pattern and parallel mocks; F1: design + mocks | Review mock journeys and unknown/degraded wording with students; ensure optional freshness does not obstruct Jamie; update PRDs and checklist | Persona checks signed for B1 and F1 against labelled mocks; student findings and revisions recorded; gaps assigned; checklist evidence/pending items recorded |
| B2: decision-changing data and Jamie slice; F2: Jamie vertical slice | Review Jamie's up-to-three decision, student exceptions and evidence with owners; seek a money adviser for Jamie; revise demo script and judging narrative | Persona checks signed for B2 and F2; Jamie's next actions, prerequisites and uncertainty reviewed; adviser feedback recorded, or unavailable/pending review explicitly logged without claiming policy validation; PRDs/checklist updated |
| B3: correctness and freeze; F3: resilience/accessibility | Review failure/accessibility evidence and student comprehension; triage findings and contradictions; decide proposed cuts with owner input | Persona checks signed for B3 and F3; findings have owners/dispositions; cuts and unresolved blockers recorded; checklist reviewed without treating PM sign-off as technical verification |
| B4: release rehearsal; F4: source freeze/demo | Run five Jamie-like parent proxy sessions with frontend support and quick student tests; incorporate findings; rehearse pitch and live source-disable moment with both teams | Persona checks signed for B4 and F4; ≥4/5 parent-proxy comprehension target met or shortfall recorded for release decision; student findings recorded; demo script names source, operator, expected omissions and surviving results; checklist and pending organiser answers reviewed |
| B5: optional stretch; F5: optional views | Decide stretch scope after B4/F4 evidence and owner capacity input; check persona value, compliance and updated demo/test needs | Pedro's scope decision recorded; if proceeding, B5 and F5 persona checks signed and checklist reviewed; if deferred, record the cut and rationale without claiming either milestone passed |

## Kickoff and change rules

- [ ] Marcus, Kay, Abdu and Sophina confirm the suggested shared-engine and frontend workstream splits; Pedro records the decisions and owns scope/persona escalations. Shared-engine split agreed by Marcus and Kay ([ADR 0010](../adr/0010-shared-engine-split.md)); frontend split pending.
- [ ] Review [interface gaps](interfaces.md#open-contract-questions) before wiring affected controls. Marcus changes OpenAPI first if the team approves a contract extension; Kay reviews evidence semantics; Abdu and Sophina review consumer impact.
- [ ] Keep Jamie primary, Alex a labelled second run, six core groups and up to three feasible actions. No £/minute ranking, invented probabilities or financial products in the headline.
- [ ] Build manual intake, accessible dependency lists and templates first. Graph, elaborate effort map, earnings chart, uploads, change detection and request coalescing remain optional/stretch as the technical PRD specifies.
- [ ] Treat **Unverified — check before build** as a blocker for the affected capability, not permission to fabricate data. Record a second named reviewer for every enabled rule.

The old SWE/Designer numbers do not identify people reliably. Existing docs now use the named component owners where scope is clear; frontend subdivisions and other ambiguities stay explicit kickoff decisions. No historic designer-to-person mapping is asserted.
