# Brief compliance

Sources read in full using pdftotext -layout: supplied extended GUTS challenge brief (three pages) and slides (challenge, engineering, prizes). Extended brief controls grading. Status throughout: **designed; implementation in progress**. The backend and its offline tests are in `services/`, and the frontend and its tests in `apps/web/`. No end-to-end application claim is made: there is no automated browser-to-API test, and the build items noted below are not yet reviewed as milestone evidence.

Pedro (`PedroMarkFernandes`) owns this document and checks the submission checklist before every backend/frontend milestone. He records evidence links, gaps and owner/next action, reconciles contradictions with the PRDs and escalates unresolved brief conflicts; engineering owners supply technical evidence. All build evidence remains pending. See the [PM milestone track](prd/README.md#milestone-level-pm-track).

## Core requirements

| Brief requirement | Where / how designed | Build evidence required |
| --- | --- | --- |
| 1. At least two distinct sources | data-sources.md: postcode jurisdiction, Scottish band-bill data, Ofcom offers and curated rules; PE is a separate calculation provider | Integrated source manifests and combined result, not two PE feeds |
| 2. API-first, request/response, consistent errors, specification | ../api/openapi.yaml; PRD §7 | Contract validation and consumer/adapter checks before UI wiring |
| 3. Three separated layers | architecture.md, apps/web/, services/decision/, services/integration/ | Boundary review and end-to-end call path |
| 4. Engineering standards | testing-strategy.md, CONTRIBUTING.md, ADRs, architecture resilience | Modular readable code, lint/format, unit and integration passes, meaningful commits, setup and secret scan |
| 5. Cohesive accessible UX | personas.md; PRD §4–6 | Jamie journey, unified visual language, accessibility and comprehension review |
| 6. Responsible AI, not an LLM call alone | responsible-ai.md answers four questions | Deterministic path, disclosure, verifier and manual/template fallback |

## Every submission checklist item

| Group / item | Design evidence | Acceptance and current gap |
| --- | --- | --- |
| Product: one named user + decision | personas.md: Jamie, 24, single parent working ~20h/week; “Which three should I claim first?” | Pedro owns the demo script; pending |
| Product: two independent sources | data-sources.md | Actual integration pending |
| Product: normalisation/comparison/interpretation | decision-engine.md; [ADR 0012](adr/0012-explain-trade-offs.md) | Expected first-year value, exhaustive feasible combinations, conflicts and sensitivity tests pending; `trade_offs[]` and impact-ordered questions in progress |
| Product: end-to-end path | architecture.md sequence; PRD §4 | Running intake → action → evidence demo pending |
| Engineering: API design | ../api/openapi.yaml | Draft present; implementation contract validation pending |
| Engineering: layer separation | Folder READMEs and ADR 0001 | Scaffold present; code boundaries pending |
| Engineering: core unit tests | testing-strategy.md | Backend tests in `services/tests/` (including eligible, ineligible and unknown paths for each of the six groups in `test_six_groups.py`) and frontend unit and contract tests in `apps/web/lib/` run in CI; evidence review pending |
| Engineering: at least one integration test | testing-strategy.md | Offline Jamie path is tested through the backend API; no automated UI-to-API test yet; evidence review pending |
| Engineering: graceful failure | architecture.md; API degraded envelope | Failure integration tests/demo pending |
| Engineering: no secrets / inputs validated | .gitignore; API bounded schemas; responsible-ai.md | Backend validates requests against OpenAPI at runtime; gitleaks secret scan runs in CI (`secret-scan.yml`); evidence review pending |
| Reproducibility: README/prerequisites | ../README.md | Documentation setup present; runtime prerequisites pending |
| Reproducibility: clean setup | ../README.md; PRD phase 4 | One-command offline backend start (`scripts/serve.py`) in ../services/README.md; the frontend starts separately (../apps/web/README.md); still supply a pinned one-command offline build for the whole demo |
| Reproducibility: architecture diagram/trade-offs | architecture.md and ADRs | Design present; verify it matches final implementation |
| Experience: accessible/cohesive | PRD §4–6; testing-strategy.md | WCAG and usability checks pending |
| Experience: source/recommendation explanations | decision-engine.md; rule contract; ADR 0012 | Trace UI and source manifests pending; “Why not …?” and “What we compared” UI pending |
| AI: usage/checks disclosed | responsible-ai.md | Documentation AI disclosed; future product usage must also be shown in app |
| AI: fallback unavailable/wrong | responsible-ai.md | Manual/template path designed; failure test pending |

## Slides and judging emphasis

Slides request original branded cohesion, modular linted code, slow/bad-data resilience and a one-command/container run: PRD §4, §6, §11 and testing-strategy.md cover these as build gates. The final slide contains prizes, not an additional product requirement.

Pedro owns the pitch narrative and judging story, rehearsed with both teams, including the live “disable a data source” moment and explanation of surviving results/omissions.

The brief's own wording is the test: “reconcile information, explain trade-offs and make the next action clearer”. Its example decisions all name traded dimensions, so judges will look for visible trade-offs. Ours are factual rather than preferences (exclusive routes, prerequisite slots, interactions, net value, timing); [ADR 0012](adr/0012-explain-trade-offs.md) makes the engine show them: what each plan beat, why, and by how much.

Judge's central question: does the app improve the decision over raw sources? Demonstrate a highest-impact question that reorders the top three when answered, a “Why not …?” line showing what the plan beat, a conditional unlock rather than an unconditional claim, and the student eligibility/liability gates explained in Alex’s labelled second run before money is counted. Measure comprehension, not number of data feeds or screens.

## Review scope and day-1 gate

Six core groups: UC, SCP, CTR, exemption/SPD, broadband tariff and Young Persons’ Free Bus Travel. Upload, change detection and coalescing are stretch. All responses use {data, errors[], degraded, provenance[], engine_version, snapshot_id}. Financial products are unranked information, excluded from the headline. Every output is an estimate, never a determination; referrals are in the [PRD](PRD.md#9-liability-and-financial-information-policy).

Pedro owns the [day-one organiser checklist](PRD.md#day-1-organiser-checklist-answers-pending): ask about scraping/attributed static collection, what counts as an independent data source, AI disclosure, sponsor-adjacent LISA recommendations and whether the single-persona Jamie demo is acceptable. Record dated answers in the PRD and this document. Answers are pending; no permission is implied. Alex is optional “same engine, different answer”.
