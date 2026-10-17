# Frontend PRD

17 October 2026 · Owners: Abdu (`abdurazzag`) and Sophina (`sophinaa`) · Design and engineering acceptance plan; implementation pending.

## Outcome, scope and ownership

Help **Jamie, 24, a single parent in Glasgow working about 20 hours/week**, answer **“Which three should I claim first?”** through one editable intake → plan → evidence → official application journey. Success target from the [technical PRD](../PRD.md): four of five Jamie-like proxy users identify their next actions and explain one condition without help within three minutes. This is a proposed measure, not a study result. Alex, 20, a full-time UofG student, is a labelled **“same engine, different answer”** second run with potentially fewer than three actions.

Abdu and Sophina jointly own flows, content, visual system, accessibility, components, API consumption and frontend tests. No designer/engineer identity is assumed for either. Suggested default for kickoff: Abdu leads entry/intake, transient state, API client and mocks; Sophina leads plan/evidence views, visual tokens and accessibility coordination. Both workstreams include design and engineering, and each reviews the other's work. Confirm or redistribute this split at kickoff. Pedro is PM across both teams and the escalation point for scope and persona questions, with final scope-cut authority and milestone persona sign-off. He owns PRD/open-question upkeep, compliance, organiser answers, demo/pitch and user testing; see the [PM track](README.md#milestone-level-pm-track). Engineering ownership stays with Abdu and Sophina; technical verification gates still apply.

Read the [backend PRD](backend.md) and [handoff contract](interfaces.md) alongside [architecture](../architecture.md), [decision engine](../decision-engine.md), [sources](../data-sources.md), [test strategy](../testing-strategy.md), [responsible AI](../responsible-ai.md) and [OpenAPI](../../api/openapi.yaml). The frontend presents decisions from the own API; it does not calculate eligibility, rank actions, call providers or turn missing data into numbers.

Core covers the six groups in the technical PRD: UC, SCP, CTR, exemption/SPD as alternative routes in one group, broadband tariff and Young Persons' Free Bus Travel. Accessible dependency lists, effort ranges and explanation text are core. The visual unlock graph is optional; elaborate effort maps, earnings scenarios and advanced adaptive optimisation are stretch. Screens below are view states/panels in a cohesive journey, not a requirement for separate pages. No accounts, claim submission, uploads or product endorsements in core.

## Journeys and information architecture

| Journey | Sequence and user control | Acceptance |
| --- | --- | --- |
| Jamie primary | Coverage/privacy intro → manual household/council/finances → student exceptions if relevant → review confirmed facts → assessment → up to three actions → prerequisite and why → official link or reset | Can identify what to do this week, what depends on an award and what remains uncertain; no preselected winners |
| Answer changes the plan | Edit facts from plan → invalidate old assessment → resend current facts/question request → show revised result | Latest confirmed facts determine the displayed plan; stale/in-flight responses cannot overwrite newer edits; focus/announcement explains update |
| Alex second run | Explicit synthetic profile or manual intake → student/exception questions → all-student liability trace → free-bus check and supported actions | No blanket exclusion of student parents; all-student flat has no additive SPD/CTR savings; accept 0–2 actions |
| Provider unavailable | Local failure; hosted consent offered only when backend supports reviewed fallback → decline or accept → partial independent plan/referral | No automatic external transfer; omitted amounts and source limitations visible, useful surviving actions remain accessible |
| Offline demo | Explicit labelled synthetic Jamie/Alex fixture → plan/evidence walkthrough | Label remains on every relevant view; arbitrary custom facts never receive canned persona results. Device offline is distinct from server `offline_demo` mode |
| No useful action / unsupported coverage | Unknown facts, already-claimed support or non-Glasgow council → clarify questions, supported coverage and advice links | Never fill slots speculatively or portray missing support as £0 entitlement |

## Screen and state specification

Field paths below are relative to the relevant response's `data` unless prefixed `envelope.`. All required consumer fields and guarantors are listed in [interfaces](interfaces.md). Always handle HTTP status, `errors[]`, `degraded` and `data=null` before rendering a result.

| Screen / panel | Required content and behaviour | API fields / frontend inputs | Acceptance / priority |
| --- | --- | --- | --- |
| Welcome, coverage and privacy | One decision, Glasgow-first coverage, estimate notice, manual entry or labelled synthetic profile, transient-data explanation and reset | Local copy aligned to `estimate_notice`; request `mode`; catalogue `entitlements[].scope/verification`; council coverage known from intake | Manual path works without AI or uploads; no implied official endorsement. Core |
| Intake and confirmed-facts review | Household relationships/ages; finances in labelled periods; council selection; education/exceptions before exclusion; unknown/skippable answers; explain why facts matter; edit and back | Request `assessment_date`, `mode`, `facts` and typed `answers`; next-question `complete`, `question.{id,prompt,why,answer_type,choices,can_skip}`; `skipped_question_ids` | Validate only confirmed facts against contract; no local policy guesses. Manual council core; postcode UI blocked by Q1 |
| Assessment pending | Clear progress text, preserve editable transient facts, cancel/back/reset; no fabricated percentage or preview money | In-flight assessment request, transport timeout/cancellation; envelope on completion | No focus trap; prevent duplicate submission; ignore out-of-date responses. Core |
| Headline range and coverage summary | Selected portfolio's next-12-month joint low/high, estimate notice, what is omitted, scenario basis and ordering uncertainty | `headline.{lower_pence,upper_pence,value_basis}`, `ranking.{calibrated,assumptions,sensitivity_note}`, `omitted_entitlement_ids`, `estimate_notice`, `referral_urls`; envelope versions/provenance/degraded | Null → “Not enough verified information to estimate”; zero → genuine £0 only when supplied. Never sum cards or quote statistical confidence. Core |
| Top-three action plan | Ordered ≤3 action cards: next step, value/basis, eligibility/conditions, active effort, wait, recurring duties, risks, prerequisite and official application link | `actions[]` all fields in handoff; catalogue `id/name`; `ranking`; `sources`; `council_tax_liability` for shared-bill explanation | Preserve backend rank/topological order; no guaranteed awards from “apply for UC”; missing `apply_url` → explanation/referral, no invented link. Core |
| Effort view / map | Core: per-action effort range alongside separate waiting-time/duties. Stretch: comparison map with value versus effort and textual table | `actions[].effort_minutes_range.{lower,upper,basis}`, `value`, `waiting_time_note`, `ongoing_obligations`; `ranking.sensitivity_note/quick_wins_max_minutes` | Editorial/unvalidated ranges labelled; no £/minute score, precision or local reranking. Interactive quick-wins control blocked by Q6. Elaborate map stretch |
| Unlock view / graph | Core prerequisite list for each action; optional graph with labelled conditional edges, already-satisfied conditions distinguished where evidence permits | `actions[].entitlement_id/prerequisite_ids/eligibility/assumptions`, rule `prerequisite_ids/predicates/value_base`; Q5 covers missing award-state detail | Applying is not awarded. Graph adds no fourth action or financial-product edges; list conveys every edge without colour/hover. Graph optional |
| Rule-trace “why” card / evidence drawer | Facts supplied, rule predicates, explanation, failed/unknown conditions where explicitly evidenced, source links, model/curated/stale/synthetic/conflict badges, effective/checked dates and versions | Action `rule_ids/source_ids/assumptions`; `GET /rules/{id}` fields; `sources`, envelope `provenance`; `rule_pack_version/model_version/engine_version/snapshot_id`; `reconciliations` | Never label a predicate passed/failed from the frontend's own policy evaluation. Current contract lacks evaluated predicate outcomes: use honest template/condition text until Q3 resolved. Core |
| “Is extra work worth it?” chart | Same-household annual earnings versus annual net household income; units, assumptions, gaps, uncertainty and accessible table | Optional request `earnings_scenarios_annual_pence` (2–7); response `earnings_scenarios[].employment_income_annual_pence/net_household_income_annual_pence/reconciled`, `model_version`, `ranking.assumptions`, reconciliations | Stretch only after core. Do not plot unreconciled/null points or interpolate across omitted values; no hourly claim from annual-only inputs; 422 unsupported → unavailable explanation |
| Reconciliation notice | Which estimate changed/was omitted, why, relevant rule and official advice. Raw diagnostic model figure only with explicit context | `reconciliations[].entitlement_id/model_annual_pence/adjusted_annual_pence/status/reason/rule_ids`; `omitted_entitlement_ids`, headline, provenance badges | Unresolved disagreement visible before action CTA; never average values or reinstate disputed lower-bound money. Core |
| Degraded / source-status / offline states | Partial-result notice and omission reasons; source status details on demand; synthetic badge; manual-council recovery; useful remaining actions | Envelope `errors/degraded/provenance/snapshot_id`; assessment omissions; health `sources[].source_id/status/checked_at/version`; request mode | Source health is not personal eligibility. Optional GOV.UK badge failure alone does not block/degrade assessment; no-store/no persistent results. Core |
| Errors and retry | Field-specific corrections plus summary; malformed payload, rate limit, backend unavailable and network failure; preserve entered facts in memory | HTTP 400/413/415/422/429/500/503; rule-only 404; envelope `errors[].code/message/details[].path/message`; `Retry-After` | Link validation errors to fields; no household values in diagnostics; meaningful retry/back/manual options. Local network failure has no fabricated envelope. Core |
| Secondary information and completion/reset | Label secondary catalogue, official advice, unranked LISA/Help to Save contribution/access/bonus risks if provided; reset all transient facts | Catalogue `scope=secondary_information`; `financial_information[].id/information/required_contribution_note/risks/source_ids`; `referral_urls` | Excluded from headline/action ranking; no guessed hardship award, fictional Scottish prescription saving or automatic UC→WHD claim. Core signposting; expanded catalogue optional |

## Component inventory and engineering responsibilities

Suggested leads below are provisional workstreams to confirm at kickoff; Abdu and Sophina both own design and implementation quality.

| Component / module | Suggested lead | Requirements |
| --- | --- | --- |
| App shell, navigation, coverage/privacy intro, estimate notice and reset | Abdu, Sophina reviews | One clear primary action, semantic landmarks, stable headings and transient-state clear behaviour |
| Typed form fields, household editor, unknown answer, error summary and fact review | Abdu, Sophina reviews | Labels/units/help/errors; registry-backed answer types; exactly-one-self and supported choices; no unsupported controls silently added |
| API client, envelope guard, cancellation, loading/error/partial states and mock routing | Abdu, Sophina reviews | Own API only; inspect HTTP and envelope; schema fixtures; ignore stale responses; no logs/localStorage/IndexedDB/service-worker household cache |
| Portfolio headline, action list/card, effort summary and prerequisite list | Sophina, Abdu reviews | Null-safe GBP formatting, backend rank preserved, timing/obligations beside amount, official CTA and no-result state |
| Why drawer, rule sections, provenance badge/link/date and reconciliation notice | Sophina, Abdu reviews | Lazy public rule lookup by ID, match source IDs, return focus on close, unknown dates honest; avoid full-screen dead ends on mobile |
| Source-status details, referral/financial information and synthetic-mode banner | Sophina, Abdu reviews | Separate legal validity, freshness and availability; long source URLs/titles wrap; no authority implied by a badge |
| Optional graph, stretch effort map and earnings chart/table | Joint after core | Equal text alternatives, no colour-only meanings, reduced motion, reconciled points only; no deadline dependency |
| Shared tokens, typography, spacing, icons and interaction states | Joint; Sophina coordinates proposed default | Deliver reusable specification and components; review intake and plan together at narrow/wide widths |

The API client translates presentation units only: GBP pence ↔ user-visible pounds with explicit annual/monthly labels. It never infers thresholds, eligibility or portfolio totals. Omit unknown non-nullable optional request properties, use null only where allowed, and send typed registry answers. Form values remain in memory; reset clears facts, consent, fetched household results and pending requests. Public rule/catalogue caches must not become household caches. Do not put facts in URLs/history/analytics/error telemetry.

## Mock-first strategy and contract handshake

1. Abdu/Sophina review `api/openapi.yaml` with Marcus and Kay at kickoff. Identify consumed fields from the [handoff](interfaces.md) before UI wiring. Framework, mock tooling and generated-client choice are **Unverified — check before build**; no package is installed by this PR.
2. During implementation, use an OpenAPI-generated mock server if the chosen tooling supports OpenAPI 3.1; otherwise use deterministic fixture routes behind the same API-client interface. The final mocked requests/responses must validate against the actual schemas, not a parallel frontend-only shape.
3. Start with embedded `jamie_design_only` and `null_provider_output` plus the complete examples in the handoff. They intentionally contain no calculated actions/headline. They test empty/unknown/degraded rendering, not a finished Jamie result.
4. Marcus supplies reviewed synthetic full-action examples with complete required `Action` fields; Kay supplies rule/source/catalogue/health fixtures and IDs. Include 0/1/2/3 actions, null/zero ranges, conditional prerequisites, reconciliation override/unresolved, stale/synthetic/conflict badges, missing application URL, source failure and each declared error. A visual mock amount must be labelled synthetic and must not become a legal expected result.
5. Match mock variants by explicit test scenario; never use a fixture silently for arbitrary user input. Test delayed/out-of-order responses and network failures. `offline_demo` requires supported bundled synthetic profiles; a browser disconnected from the server cannot promise runtime calculation.
6. Switch base URL/transport once backend is ready; components and fact model remain unchanged. Run consumer contract tests and the combined offline Jamie integration before removing mock-only controls from the demo path.

## Brand, visual and content deliverables

- [ ] A one-page Unclaimed visual specification: wordmark usage, six-group icon vocabulary, colour/semantic status tokens, typography scale, spacing, borders, focus and interaction states. Do not imply Glasgow/BlackRock/awarding-body endorsement or copy their brand assets without permission.
- [ ] Low-fidelity flow and responsive high-fidelity states for intake, plan, evidence, reconciliation, empty/error/degraded and synthetic demo, plus an annotated component state matrix. Include narrow 320 CSS px and small-laptop/wide layouts; no fixed desktop-only chart or drawer assumptions.
- [ ] A concise content sheet: privacy/coverage intro, units, unknown/skip, question “why”, action conditions, pending awards, provenance labels, conflicts, reset and errors. Backend rule facts remain owned/reviewed by Kay and Marcus; frontend owns understandable wording.
- [ ] Use calm, direct British English. “You may be eligible”/“Check the conditions” fits conditional results; do not say “You've been awarded” or guarantee savings. Avoid shame about unclaimed support, alarmist red debt messaging or “free money” framing.
- [ ] Every result/headline/copied plan uses the exact `estimate_notice`: “Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.” Explain obligations/overpayment risk where supplied, and include advice routes for complex cases.
- [ ] Explain `model_estimate`, `curated_official_rule`, `stale`, `synthetic`, `conflict` with text. Verified evidence is not a government award decision; `last_checked_at` is not legal effective date; optional page-last-updated badge awaits Q2.
- [ ] Keep financial information outside the plan and headline; show own contribution, bonus timing, access/withdrawal risks and source dates. Do not quantify SAAS/hardship or NHS prescription savings from old/general guidance.
- [ ] Show AI-assisted product use/checks/fallback accurately if any stretch feature ships. Core manual input and deterministic template explanations work without AI, as [responsible AI](../responsible-ai.md) requires.

## Accessibility acceptance: WCAG 2.2 AA target

Abdu and Sophina jointly deliver these checks; suggested coordinator Sophina, with Abdu testing the full intake/error path. Screen reader/browser pair and automation tool/version are **Unverified — check before build**; choose and record them at kickoff. Keyboard and manual screen-reader review are required even if automated checks pass.

- [ ] Semantic landmarks/headings, explicit labels and fieldsets/legends for grouped household/consent inputs; accessible name matches visible label. Error/help text is associated with its field; error summary links move focus to corrections.
- [ ] Entire journey keyboard-only with visible, unobscured focus, logical order, no traps, usable back/edit/skip/reset. Dialog/drawer focus is contained where modal and restored on close; graph interaction never requires drag or hover.
- [ ] Normal text contrast ≥4.5:1, large text ≥3:1, controls/focus indicators ≥3:1 against adjacent colours; never encode eligibility/status/graph edges by colour alone. Review disabled/loading/badge states too.
- [ ] Usable at 200% zoom and reflows at 320 CSS px without page-level horizontal scrolling; long source text wraps. Touch targets meet WCAG 2.2 AA minimum 24×24 CSS px or documented spacing exception; aim for 44×44 for primary controls.
- [ ] Concise live announcements for loading, updated plan and errors without repeatedly reading all cards; maintain the user's focus context. Read range, currency, period and uncertainty in meaningful screen-reader text.
- [ ] Every graph/map/chart has a nearby semantic list/table and short conclusion conveying the same relationships, units and omissions. Null/unreconciled points have a text explanation; data is never only in tooltips/canvas/SVG.
- [ ] Respect reduced-motion preferences; no essential information depends on animation. No countdown pressure, auto-advancing intake or unexplained session expiry.
- [ ] Record automated accessibility results, keyboard walkthrough and screen-reader pass for Jamie, Alex, unknown/zero, validation error and provider-off journeys; fix blocking failures before demo.

## Testing obligations

| Check | Suggested accountable lead / reviewer | Pass condition |
| --- | --- | --- |
| Component/state and formatting | Abdu API/form; Sophina plan/evidence; mutual review | Pence/period formatting, null versus zero, 0–3 actions, long text, no URL for missing apply link, all badge states and deterministic backend ordering |
| Consumer contract | Abdu with Marcus; Sophina reviews display fixtures | Requests/responses validate; missing/malformed envelope handled visibly; no invented fields, request flags or household IDs; rule/source references resolve |
| Journey integration | Abdu + Sophina with Marcus/Kay | Manual facts → question/review → API result → evidence → official link/reset; out-of-order responses ignored; golden-case UI assertions agree with backend |
| Failure/privacy | Abdu intake/client; Sophina partial/conflict views | HTTP errors, Retry-After, no network, declined hosted consent, 503 and offline profile 422 have recovery; no household persistence/logs; reset clears state |
| Accessibility and responsive | Joint, proposed Sophina coordinates | Checklist above passes on recorded screen-reader/browser and narrow/wide layouts; charts have equivalent text/table |
| Usability and demo | Pedro owns testing/script; Abdu + Sophina support sessions, implement findings and rehearse UI; Marcus/Kay support source-disable operation | Five Jamie-like parent proxies, ≥4 identify next actions plus one condition in <3 min; compare with raw sources, record uncertainty and issues. Rehearse Jamie → source trace → provider-off, then Alex second run |

These tests are future obligations; this PR adds documentation only. Backend's six-group/golden/integration tests and frontend consumer checks jointly prove the vertical slice; UI snapshots alone do not prove policy correctness.

## Milestones and acceptance

Suggested per-person tasks below require kickoff confirmation and can be swapped without changing shared ownership.

| Gate | Abdu tasks (suggested) | Sophina tasks (suggested) | Exit criterion / dependency | Persona-check acceptance criterion |
| --- | --- | --- | --- | --- |
| F0: kickoff/design contract | Map intake/questions/transient state and API gaps with Marcus | Map plan/evidence hierarchy, brand/accessibility states with Kay | Both approve flow/state matrix and work split; choose tooling and screen-reader/browser; blocking controls wait for API decision | Persona check: the journey prioritises Jamie’s decision and asks student exceptions before exclusion — Pedro signs off (pending). |
| F1: design + mocks | Intake wireframes, typed form/review and API mock/client boundary | Tokens, action/why/partial high-fidelity states and component patterns | One cohesive responsive journey with schema-valid synthetic fixtures, unknown/zero/empty and errors; backend need not be live | Persona check: Jamie/students can understand the mock actions, unknowns and estimates — Pedro signs off (pending). |
| F2: Jamie vertical slice | Wire questions/assessment, edit/retry/reset and latest-response handling | Wire headline/cards, dependency lists, rule fetches, provenance/reconciliation and official links | Reviewed backend full-action/rule/source fixtures from B2 consumed unchanged; no local ranking or fake totals | Persona check: Jamie can identify up to three next actions and their prerequisites without invented totals — Pedro signs off (pending). |
| F3: resilience/accessibility | Exercise validation, out-of-order/network/offline/consent and privacy states | Coordinate keyboard/screen-reader/contrast/reflow pass and fix evidence/plan issues | Both review other's path; errors/degraded and unknown values understandable; recorded accessibility checks pass | Persona check: Jamie/students can understand and navigate errors, unknowns and degraded results accessibly — Pedro signs off (pending). |
| F4: source freeze/demo | Integrate frozen backend and clean-start/reset; support Pedro’s demo script | Support Pedro’s five proxy sessions; content revisions, Alex second run and evidence walkthrough | B3/B4 backend gates satisfied; ≥4/5 comprehension target or explicit recorded shortfall before release decision; core coherent and usable | Persona check: tested users understand next actions and a condition; the source-disable demo explains remaining coverage — Pedro signs off (pending). |
| F5: optional views | Assist scenario request/client if backend supports it | Graph/map/chart + equivalent table/list | Pedro approves scope with owner input after B4/F4 core gates; unsupported stretch requests produce 422; no fake chart data or new policy logic | Persona check: any approved optional view improves Jamie/student understanding and has an accessible equivalent — Pedro signs off (pending). |

## Dependencies, risks and open questions

Pedro owns this list: triage, assign owners/next actions and record resolutions or explicit contradictions with the technical PRD. Technical owners below supply evidence.

| Item | Owner / next action | Treatment |
| --- | --- | --- |
| Full-action Jamie mock absent; embedded success is degraded/empty | Marcus provides reviewed consumer fixtures; Kay source/rule IDs; Abdu/Sophina enumerate state needs | Do not design around assumed awards or copy diagnostic PE amounts into the headline |
| Postcode input, freshness timestamp, evaluated predicate traces, question types, award state and quick-wins transport missing | Marcus + Kay review [Q1–Q7](interfaces.md#open-contract-questions) with Abdu/Sophina | **Unverified — check before build**; manual council and honest textual evidence work without unsupported fields |
| Frontend allocation, framework/mocks and screen-reader/browser undecided | Abdu + Sophina confirm at kickoff | Suggested leads above are provisional; no assumption either is only a designer or only an engineer |
| Effort/probabilities and calendar-year-to-first-year assumptions unvalidated | Backend supplies explicit basis; Pedro tests understanding with proxies, frontend supports and implements findings | Label ranges/editorial assumptions and uncalibrated ordering, never imply measured success rates |
| Source dates/provider terms/Glasgow links and student exceptions incomplete | Kay + Marcus complete evidence gates | Unknown/conflict and referral states required; no confident award copy for affected items |
| Optional views could consume core delivery time | Pedro decides scope with owner input and rechecks B4/F4 gates | Keep dependency list/effort text first; optional graph and stretch earnings remain non-blocking |
| Hosted fallback consent/retention and device-offline expectations | Marcus reviews backend capability/retention; Abdu/Sophina confirm plain-language consent and synthetic labels | **Unverified — check before build**; no automatic external call, persisted profile or canned arbitrary calculation |
| Brand assets, proxy recruitment and demo hardware not selected | Abdu/Sophina choose original assets; Pedro recruits/runs user tests; Marcus records hardware with team | **Unverified — check before build**; do not imply completed user testing or sponsor approval |

The source register repeats free bus travel in its secondary table despite explicitly calling it core. The technical PRD controls: it is one of the six core groups; Kay should clarify the register heading later. This PR does not silently change that behaviour or invent a historic Designer 1/2 mapping.
