# Unclaimed: technical product requirements

Version 0.2 · 17 October 2026 · **Design baseline; backend (`services/`) and frontend (`apps/web/`) in build.** BlackRock / GUTS: “One app. Every source. One clear decision.”

Team delivery plans: [index and named ownership](prd/README.md), [backend PRD](prd/backend.md), [frontend PRD](prd/frontend.md) and [shared handoff contract](prd/interfaces.md). They elaborate this PRD without changing its scope or the OpenAPI contract.

Pedro (`PedroMarkFernandes`) is PM across both teams and owns this PRD and the team PRDs as living documents, persona sign-off, contradiction resolution and open-question triage/owner assignment. He owns brief compliance, organiser answers, scope cuts with engineering input, demo/pitch and user testing; see the [PM responsibilities and milestone track](prd/README.md#product-management). Per-person engineering ownership is unchanged.

## 1. One user, one decision

**Jamie, 24, a single parent in Glasgow working about 20 hours/week**, asks **“Which three should I claim first?”** The primary journey compares incremental support, explains interactions and gives an application sequence for this week. Jamie could also be a part-time student single parent to merge the parent and student stories: student parents can qualify for UC, subject to other conditions and student-income treatment. This optional variant must not change the named lead.

**Where the decision lives.** Each source can tell Jamie what they might be eligible for; none can say which three to claim first, because the answer depends on how claims interact: one unlocks others, some cancel each other out and some only pay in sequence. Unclaimed compares every feasible combination, picks the best, and **shows what it beat and why** ([ADR 0012](adr/0012-explain-trade-offs.md)). Three is a deliberate capacity limit that forces prioritisation, not an engine limit; it is a design assumption until user testing confirms it.

**Alex, 20, a full-time University of Glasgow student**, is a labelled **“same engine, different answer” second run**, never the primary demo. Alex may have fewer than three useful actions. See [personas](personas.md).

Policy in Practice's [Missing Out 2025](https://policyinpractice.co.uk/publication/missing-out-2025) estimates **£24.1bn/year unclaimed across Great Britain in 2025/26**, including social tariffs. This is an attributed national estimate, not a Glasgow estimate or an amount our limited catalogue can recover.

## 2. Goals and boundaries

Help Jamie identify up to three evidenced actions, their value, prerequisites and obligations. Normalise first-year value, explain why the combination is feasible, show what it beat and why, and show what missing fact could change it. Targets: four of five proxy users identify their next actions and one condition within three minutes; every ranked action has a dated rule trace; no double-counted bill reduction or disputed amount in the lower bound. These are proposed measures, not results.

Non-goals: submitting claims, guaranteed awards, all councils, comprehensive immigration/disability advice, accounts, runtime scraping or personalised financial-product advice. **Every output is an estimate, never a determination.** The core path needs no AI.

## 3. Six core entitlement groups

Glasgow City first; jurisdiction is UK → Scotland → council. Outside Glasgow show only supported coverage and explicit gaps. The release target is exactly these six groups, each tested end to end; exemption/SPD are alternative routes within one council-tax group.

| Group | Calculation / inputs | Required evidence before enabling |
| --- | --- | --- |
| Universal Credit | PolicyEngine (PE); earnings, rent, capital, household, education/funding and exceptions | Dated UC predicates, complete input mapping and student golden cases |
| Scottish Child Payment (SCP) | PE + curated qualifying-benefit/child rules | Child/responsibility and qualifying award, application timing and current rate |
| Council Tax Reduction (CTR) | Scottish PE calculation on residual liability | Scottish student exclusions/exceptions; Glasgow comparison; UC interaction |
| Council-tax exemption / single-person discount (SPD) | Own rules; all occupants, disregards, liability dates and bill/band | All-student exemption first; otherwise 25% SPD where one counted adult; students disregarded |
| Broadband social tariff | Curated Ofcom/provider offers; benefit, availability, current bill, service needs and exit cost | Provider-specific qualification; net incremental saving, not advertised saving |
| Young Persons’ Free Bus Travel | Curated Transport Scotland rule; age 5–21, Scottish residence, card status and bus use | Application/card conditions and self-reported displaced eligible spend; no invented universal £ value |

[Sources](data-sources.md) names dated official links, owners and verification status. General legal facts resolved in the review are accepted as supplied evidence; precise rule encoding, exceptions and local application details still require two-person review. No data snapshots or runnable tests exist yet.

### Scotland-first secondary information, outside the six

Retain only entries with a dated official source in [data sources](data-sources.md). SAAS bursary and discretionary/university funds are signposting, without a guessed award. Carer Support Payment includes full-time student carers aged 20+ who meet the other conditions; PE mapping must be tested before expansion. Scotland already provides free prescriptions, NHS dental treatment under 26 and eye examinations: HC2 is lower-priority help for remaining costs such as glasses and hospital travel, never fictional prescription savings.

Warm Home Discount is lower-priority, scheme-year-specific information: Scotland uses a Pension Credit Guarantee Core Group and supplier Broader Groups; UC alone does not automatically qualify. Do not publish a 2026/27 award without verified supplier terms.

Railcard information is outside MVP: 16–25 Railcard £35/year, roughly £105 break-even at one-third off eligible fares before restrictions. £12 minimum fare applies 04:30–10:00 Mon–Fri except July–August; full-time students aged 26+ may qualify. ScotRail abolished peak fares on 1 September 2025. Use **self-reported annual eligible rail spend**, not an unavailable fares dataset, and ask about minimum-fare journeys and existing cards.

LISA / Help to Save are **unranked financial information**, excluded from the headline and top three. LISA: open 18–39, contribute up to £4,000/year, 25% bonus; access restrictions and a 25% withdrawal charge can reduce the user's own capital. Budget 2025 announced a planned First Time Buyer ISA replacement; do not imply it has already replaced LISA. Help to Save requires UC and at least £1 take-home pay in the last assessment period; £1–£50 monthly savings and conditional 50% bonuses at years 2 and 4, not first-year free money. The review records extension to April 2027; a newer HMRC September 2026 notice says it has been made permanent (linked in the source register). Use dated terms rather than the old expiry as a current fact.

## 4. One cohesive journey

1. Explain Glasgow coverage, transient inputs and estimates; use manual confirmed facts or a labelled synthetic Jamie profile.
2. Ask household, finances, council, liability and education exceptions before any exclusion, highest decision impact first. Allow unknowns and show why a question matters and whether it could change the plan.
3. Show one first-year headline for the chosen feasible action portfolio, up to three ordered action cards, dependencies, active-effort range, waiting time and ongoing duties. Never fill empty slots with speculative claims. Show the number of combinations compared and, for close or conflicting alternatives, a “Why not …?” line from `trade_offs[]`.
4. Open an action's “why”: facts, failed/unknown predicates, exact source, effective/checked dates, model and rule versions, conflicts and omissions.
5. Follow official application links or reset transient state. No claim is submitted by Unclaimed.

Pedro owns the demo script, pitch narrative and judging story, including the live “disable a data source” moment with backend/frontend support. Demo: Jamie → top-three plan → prerequisite and source trace → provider-off partial result. Alex is the second run, labelled “same engine, different answer”; an all-student flat has £0 council-tax liability and no UC/CTR absent an exception. Accessible lists carry dependency information; a graph is optional. Earnings scenarios, elaborate effort maps and broad adaptive-question optimisation are stretch features.

## 5. Functional requirements

| ID | Acceptance design |
| --- | --- |
| F1 | Validate dates, GBP pence, household membership, typed answers and jurisdiction; missing is unknown, not zero |
| F2 | Select effective reviewed rules and expose provenance and coverage gaps |
| F3 | Apply liability/exemption/SPD and student eligibility gates before PE; validate every PE request against pinned metadata (enums, entities, periods and membership) |
| F4 | Set both region and local_authority plus applicable full-take-up flags; reject any null requested output as an adapter error even with status: ok |
| F5 | Enumerate feasible combinations of up to three actions, recalculate interactions and rank by expected first-year incremental value; effort only breaks value ties or filters quick wins |
| F6 | Carry dependencies, exclusive groups, assumptions, obligations, sensitivity and already-claimed adjustments in the plan |
| F7 | Reconcile before totals and ranking; independent supported results survive provider failure with errors[] and degraded=true |
| F8 | Offline fixtures are labelled synthetic and restricted to supported profiles; arbitrary inputs never receive canned live-looking estimates |
| F9 | Provide official application/referral links, estimates wording and rule traces; keep conditional financial products unranked |
| F10 | Explain trade-offs: every candidate outside the plan appears once in `trade_offs[]` (reason, actions it lost to, best plan with it, base difference, template explanation) or `omitted_entitlement_ids[]`; report the feasible portfolios compared; order questions by decision impact. Explanation never changes the selected plan |

## 6. Quality and privacy

Target WCAG 2.2 AA: keyboard-only operation, visible focus, accessible labels/errors, screen-reader pass, contrast, 200% zoom, narrow viewport and text alternatives (Abdu and Sophina; internal split to confirm at kickoff). No household body logs, accounts, analytics dimensions or persistent profile cache. Discard postcode after jurisdiction resolution; offer manual council selection. Responses use Cache-Control: no-store. Hosted PE requires explicit consent and retention review: stateless calculation does not prove no upstream logs. Postcode transport is an unresolved [contract gap](prd/interfaces.md#open-contract-questions); manual council selection is the current-contract baseline.

Proposed performance: p95 local <2s, 5s overall deadline, 64 KiB requests, at most 10 people. Pin model/rule/data versions. Basic timeouts, bounded retry and reviewed snapshots precede advanced resilience. **Document upload, automated change detection and request coalescing are stretch goals**, with no core dependency. One documented command/container and measured cold start are future build gates, not existing features.

## 7. API-first contract and sources

Review [OpenAPI 3.1](../api/openapi.yaml) **before implementation or consumer wiring**. Every success, partial and failure response uses **{data, errors[], degraded, provenance[], engine_version, snapshot_id}**. This replaces the original data/error/meta envelope. Complete success has errors=[]; partial success can have data plus errors and degraded=true; fatal failure has data=null and at least one error. Engine/snapshot versions are nullable when unavailable, never fabricated. Provenance identifies used calculation/data evidence; unknown values remain unknown. Error details are redacted field paths/messages. See the spec for schema constraints and synthetic examples.

| Endpoint | Purpose |
| --- | --- |
| POST /v1/assessments | Stateless assessment and up to three feasible actions |
| POST /v1/questions/next | Current confirmed facts → next gate/question or complete |
| GET /v1/entitlements | Core and explicitly labelled secondary catalogue |
| GET /v1/rules/{id} | Dated predicates and provenance |
| GET /v1/sources/health | Public source/provider status only |

Money is integer GBP pence. GET endpoints never accept household facts. HTTP 200 may be partial; 422 means invalid facts, 404 unknown rule, 503 no usable assessment. No authentication is proposed for a private demo; public exposure requires review and abuse controls.

Decision-changing data sources are postcodes.io (jurisdiction), Scottish Government council-tax-by-band data (bill size), Ofcom offers (tariff comparison), and the curated official rules dataset (eligibility and interactions). **PE is a calculation provider, listed separately**, not counted as an independent data source. GOV.UK Content API supplies only a “last updated” badge; its page edit date is not a rule effective date. No runtime scraping or bot bypass; Glasgow rules are hand-curated.

## 8. Decision and interaction model

[Decision engine](decision-engine.md) specifies combination enumeration. Council-tax exemption and SPD are exclusive liability routes; CTR may reduce the residual after SPD and is zero after full exemption. Combined relief never exceeds the bill. Recalculate UC-dependent CTR/SCP/tariff conditions jointly; applying for UC is not proof of an award. Count prerequisites within the three action slots unless already satisfied; show a conditional sequence, never a guaranteed downstream award.

Rank expected incremental value during the next 12 months, with transparent scenario assumptions and bounds. Do not turn “likely” labels into arbitrary probability multipliers. With no defensible probabilities, identify expected-value ranking as uncalibrated, compare explicit plausible scenarios and display ordering uncertainty. Effort estimates are unvalidated ranges, never a denominator. Enumerate combinations rather than greedily adding unlock value. Keep the runner-ups: the response explains each left-out candidate's reason and margin rather than only the winner ([ADR 0012](adr/0012-explain-trade-offs.md)). Conditional savings products and unknown discretionary awards never enter the £ headline. Show sensitivity to amount, qualification, processing delay and effort assumptions.

Student rules become **inputs**: a confirmed excluded FT student without exceptions maps to is_uc_eligible:false and an explicit CTR exclusion gate, with liability settled first. Do not zero UC after calculation and leave increased CTR behind. Full-time students are generally excluded from Scottish CTR too; lone-parent and other verified exceptions must be assessed. Student lone parents may access UC/CTR subject to the remaining tests; a zero liability still caps CTR at zero.

The review reproduced ~£6,163/year UC for a 20-year-old FT student with £6,000 earnings and £5,400 rent, correcting the earlier £763 claim. is_uc_eligible:false alone moves value into ~£787 CTR. These are model regressions, not awards. region selects Scotland's CTR scheme; local_authority does not. Jamie's £0 CTR is income-driven in the supplied run, not fixed by changing MAIDSTONE to GLASGOW_CITY. Both fields must still be explicit.

## 9. Liability and financial-information policy

Every result, headline and copied plan must say **“Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.”** Show assumptions, obligations, change-reporting duties and potential overpayment debt or wrongly claimed council-tax discount consequences. Complex, conflicting, immigration/disability or student-income cases receive a referral rather than a confident claim instruction.

Referral routes: [Citizens Advice Scotland](https://www.cas.org.uk/) and [UofG Money Advice / financial advice](https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/). Official agencies decide awards. LISA and Help to Save are information, not advice: no product ranking, provider endorsement or “free money” framing; show required personal contributions, bonus timing, access/withdrawal risks and policy-change uncertainty separately.

[Responsible AI](responsible-ai.md): AI assisted this documentation; human reviewers own policy and release decisions. Manual facts and templates form the full core product. Future optional explanation/extraction must be verified, consented and privacy-reviewed; no LLM decides eligibility, value or ranking.

## 10. Testing and release gates

[Testing strategy](testing-strategy.md) is an acceptance plan, not passing software. Required golden cases: all-student flat → £0 liability/no CTR; student lone parent → UC and CTR gates allowed (amount remains means-tested/liability-capped); invalid region → rejected before provider; status:ok + null → adapter failure; exemption/SPD/CTR no double counting; dependency-aware top three. Verify each of the six core groups end to end, and at least one combined offline Jamie integration path and one provider-off failure path.

Release needs clean-checkout one-command offline startup, source and licence review, core unit/integration tests, accessible journey, validated contract and measured cold/warm timings. Proposed build tooling: Ruff/Black for Python, ESLint/Prettier for web code if chosen, and a pinned OpenAPI 3.1 validator. None is installed or executed as application tooling here.

## 11. Milestones and ownership

| Phase | Deliverable / exit gate | Owner |
| --- | --- | --- |
| 0: contract/review | This revised design, API-first review, day-1 questions | Marcus, Kay, Abdu and Sophina technical review; Pedro PM/personas, PRDs and organiser answers |
| 1: Jamie vertical slice | Six core groups, reviewed sources, interactions and manual intake | Marcus API/PE/orchestration; Kay non-PE sources/rules data; Abdu and Sophina frontend design/engineering. Shared engine split suggested: Marcus ranking/interactions, Kay rule loading/entries; confirm at kickoff |
| 2: coherent experience | Action cards, why trace, accessibility, failure states | Abdu and Sophina jointly; suggested workstreams in frontend PRD, internal split confirmed at kickoff |
| 3: correctness/demo | Golden cases, offline integration, source freeze; Alex second run | Marcus and Kay backend evidence; Abdu and Sophina consumer/accessibility and usability fixes; Pedro user testing/demo/pitch; independent teammate review |
| 4: stretch only | Upload, change detection, coalescing, earnings chart, advanced adaptive questions/AI | Pedro decides scope with capacity/owner input from Marcus, Kay, Abdu and Sophina only after core gates; privacy gates still apply |

Every backend/frontend milestone requires Pedro’s recorded persona sign-off and submission-checklist review; see the [PM track](prd/README.md#milestone-level-pm-track). Pedro makes final scope-cut decisions under time pressure with owner input, documenting rationale, persona impact and any compliance conflict; verification gates remain in force.

### Day-1 organiser checklist (answers pending)

Pedro owns this checklist, asks organisers and records dated answers here and in the compliance matrix, including pending questions and affected gates. No organiser approval is implied.

- Ask whether one-off attributed collection/scraping is allowed and curated static datasets satisfy the source requirement. Glasgow remains hand-curated regardless.
- Ask what AI assistance must be disclosed in the app, documentation and submission, and in what format; keep the current disclosure while awaiting an answer.
- Ask about featuring a sponsor-adjacent product such as LISA in a recommendation; our baseline keeps it unranked information.
- Ask whether a single-persona Jamie demo is acceptable, with Alex optional as a second run.

## 12. Remaining open questions / risks

Pedro owns this list, triages questions and assigns owners/next actions; technical owners remain responsible for evidence. Conflicts are recorded explicitly before resolution.

Resolved by this revision: Pedro is PM across both teams; Jamie leads; six groups chosen; rail spend is self-reported; financial products are excluded; PE licences are AGPL-3.0; Scottish scheme selection and student general exclusions are known. Do not reopen these as unverified basics.

1. Kay owns student exception/student-income rule entries and Glasgow residual CTR comparison; Marcus owns their PE-facing gates/reconciliation and second review. Test lone-parent cases. Supplied Jamie result is a model regression, not legal validation.
2. Marcus: pin local PE/package/metadata versions, capture exact success/axes shapes, measure packaging/startup and local/hosted parity; determine hosted rate limits/retention. AGPL is verified; distribution obligations still need to be met.
3. Kay, with Marcus as second reviewer: populate exact reviewed rule dates, Glasgow application links, band-bill components (water/sewerage separately), current provider offers/availability and snapshot redistribution terms. No snapshot exists yet.
4. Abdu and Sophina own secondary signposting presentation; Kay reviews current SAAS/UofG eligibility/deadlines and WHD supplier terms; Marcus tests CSP PE education mapping before any secondary quantification. Internal frontend split is a kickoff question.
5. Pedro: run quick student tests and five Jamie-like parent proxy sessions on effort ranges, value scenarios, obligations and sensitivity wording, with Abdu/Sophina supporting and implementing findings; seek a money adviser’s review of Jamie and feed findings into the PRDs. No measured award probabilities or completed user tests yet.
6. Pedro: obtain/record day-one organiser answers and own demo/pitch and scope decisions. Marcus/Kay and Abdu/Sophina confirm suggested work splits; Marcus records demo hardware and measured startup/performance. External AI retention/provider review is needed only if uploads are pursued as stretch.
7. Marcus: deliver [ADR 0012](adr/0012-explain-trade-offs.md) (`trade_offs[]`, `feasible_portfolio_count`, decision-impact questions); Abdu and Sophina design the “Why not …?” and question impact presentation; Pedro tests the three-action limit and trade-off wording in proxy sessions. Do not pitch “shows what it beat” until merged.
8. Marcus with Kay and frontend: resolve the [documented contract gaps](prd/interfaces.md#open-contract-questions), including postcode transport, freshness date and evaluated rule traces, before affected features are built. **Unverified — check before build**; do not invent fields or silently change behaviour.

## 13. Brief traceability

Pedro owns [the compliance matrix](brief-compliance.md) and checks its submission checklist before each milestone. It maps the brief to design and missing build evidence. The repository is documentation, not a completed entitlement service.
