# Unclaimed: technical product requirements

Version 0.1 · 17 October 2026 · Status: decision-ready design; documentation-only repository. Product: **Unclaimed — Money left on the table**. Challenge: BlackRock / GUTS, “One app. Every source. One clear decision.”

## 1. Problem and decision

Entitlement information is scattered across benefits calculators, Scottish guidance, council pages, university support and commercial discounts. A list makes the user do the comparison. Unclaimed converts confirmed household facts into a short, evidenced action plan answering **“Which three should I claim first?”**

Primary story: **Alex, 20, a full-time University of Glasgow student**, rents in an all-student Glasgow flat and earns approximately £6,000/year. Alex wants three worthwhile next actions, their effort and the conditions that could change the answer. We must establish liability, student status, finances and travel rather than assume a student qualifies for every scheme. **Jamie, 24, a single parent working about 20 hours/week**, demonstrates benefits, childcare and work trade-offs through the same engine. See [personas](personas.md).

The judging proposition is a clearer decision than the underlying sources alone: normalise first-year value and effort, reconcile conflicting eligibility outputs, and sequence prerequisite claims. The product explains why an action ranks, why a tempting claim does not, and what fact would change the plan.

## 2. Goals, non-goals and measures

| Goal | Proposed success measure / evidence |
| --- | --- |
| Make three next actions understandable | In five proxy sessions, at least four users identify their next actions and one condition within three minutes |
| Reduce unnecessary questions | No question without an eligibility gate or plausible effect on the top three; report count versus full questionnaire |
| Explain comparisons | Every ranked action has value basis, effort, likelihood, provenance and dated rule trace |
| Avoid misleading certainty | Every conflict/stale/unknown source visibly labelled; zero disputed amounts in lower-bound totals |
| Meet engineering brief | Contract-first review; separated layers; core unit tests and at least one passing offline integration test during build |
| Demonstrate synthesis | One named-person end-to-end demo combining PE and an independent official council-tax rule, including a failure and a reconciliation |
| Keep service responsive | Proposed p95 local <2s, overall deadline 5s; benchmark on documented demo hardware |

These are targets, not measured outcomes. No unsupported national unclaimed-benefits headline will appear. Non-goals: submitting claims, guaranteed awards, investment recommendations, all councils, comprehensive immigration/disability advice, account storage, production document processing, live scraping or replacing official advisers. Lifetime ISA is an informational comparison with liquidity/withdrawal caveats, not a personalised recommendation to open an investment account.

## 3. Scope and catalogue

Glasgow City first; jurisdiction resolves UK → Scotland → council. Known outside-area users receive explicit partial coverage, never Glasgow rules. Every row is in the discovery catalogue; only verified, effective and sufficiently specified rows can become quantified recommendations. Build a complete vertical slice before broadening coverage. Empty or unsupported categories remain visible as coverage gaps, not fabricated awards.

Verification key: **Context-tested** means supplied 17 October live API evidence, not verified legal eligibility. **U** means **Unverified — check before build** for current legal rules, amounts, exceptions and application links. Own rules require two-person review.

| Entitlement | Source / method | Minimum additional inputs | Verification and release scope |
| --- | --- | --- | --- |
| Council tax student exemption | Own Glasgow/Scottish rule; curated council guidance | Full-time course evidence/dates, all occupants and disregards, liable person, bill | U; primary Alex slice; confirm liability before valuing |
| 25% single-person discount | Own rule; council guidance | Count of non-disregarded adults, bill, occupancy dates | U; mutually exclusive full exemption route |
| Council Tax Reduction | PE estimate + Glasgow validation | Income/capital, household, liable amount after discounts, student exceptions | Context-tested model; U Glasgow correctness; Jamie CTR discrepancy unresolved |
| Railcard break-even | Own arithmetic + curated railcard terms | Age/student route, eligible annual fares, travel times, price, existing card | U; net savings after cost, restrictions and minimum fares; no unverified £35/£105 claim |
| Lifetime ISA bonus | Own rule + official GOV guidance; PE only partial parameters | Age, residency, account/opening history, affordable contribution, savings goal, access needs | U; proposed 25% bonus must be checked; conditional restricted savings, separate from cash |
| Help to Save | Own eligibility/timing rule + GOV guidance | Qualifying award/earnings, account history, affordable savings, bonus dates | U; recent rules require check; no bonus assumed inside first year |
| NHS Low Income Scheme / HC2 | Own Scottish rule + NHS guidance | Income/capital, household/student funding, costs and qualifying award route | U; assess dental/optical/travel support, not prescription savings; context notes Scottish prescriptions already free |
| Energy support/social tariffs | Curated named schemes incl. Warm Home Discount, own predicates | Supplier, account holder, benefits, country, scheme year | U; do not imply a universal energy social tariff or automatic UC qualification |
| Broadband social tariffs | Curated provider catalogue + own comparison | Provider/availability, qualifying benefits, current cost, contract/exit costs, required service | U; avoid double counting existing discount; provider-specific conditions |
| Student hardship funds | Curated University of Glasgow funds + own routing | Enrolment, residency, hardship evidence, funding received, deadlines | U; discretionary awards unknown until confirmed, no guaranteed sum |
| SAAS | Curated Scottish student support rules | Course, residency history, study history, age/dependants, household income | U; no use of PE England student-finance model |
| Universal Credit | PE + exception-aware student override | Household/partner, age, earnings, rent, capital, students/funding, children and exceptions | Context-tested; U legal exclusions/exception list; suppress only verified excluded cases |
| Child Benefit / Scottish Child Payment | PE + curated application/qualifying conditions | Child age/responsibility, existing awards, residency and qualifying benefit | Context-tested model; U legal/rate validation; conditional unlock |
| Carer Support Payment | PE + Scottish guidance | Caring hours, recipient award, education/earnings and interactions | Metadata coverage context-tested; U mapping/current policy; expand after core slice |
| Housing Benefit / Tax-Free Childcare / Marriage Allowance / funded early learning | PE-supported discovery, own routing/interaction rules | Scheme-specific housing, ages, childcare, partner and tax facts | Metadata coverage context-tested; U mapping; secondary slice only |
| Best Start Grants/Foods / Adult Disability Payment | Curated signposting only initially | User interest and broad routing facts | Context says PE absent; U; no quantified recommendation in MVP |

Source ownership, licences, effective dates and fallbacks: [data sources](data-sources.md). Metadata coverage alone does not demonstrate accurate implementation. Current under-26 Scottish NHS dental rules remain U; do not quantify dental savings until checked.

## 4. Journeys and screens

1. **Start and confirm scope:** Glasgow-first, no account, estimates not awards; choose manual facts or labelled synthetic demo. Explain privacy and coverage before collecting financial inputs.
2. **Short adaptive intake:** age, council, household, full-time status and broad finances; show why each follow-up matters. “I don't know” preserves uncertainty. Ask student exceptions before excluding UC.
3. **Headline range:** first-year incremental support/savings range, date, missing coverage and separate restricted-savings subtotal. Do not combine unknown discretionary awards or double count bill reductions.
4. **Top three:** ordered actions with net first-year range, likelihood label, effort minutes, application link, documents needed and prerequisite status. If fewer than three have evidence, say so; never fill slots with speculative awards.
5. **Effort map:** value versus active minutes, with textual sortable list and separate processing-time labels. This explains the ranking rather than presenting another dashboard widget.
6. **Unlock graph:** prerequisite → conditional opportunity; “check” nodes distinguish potential qualification from an award. Accessible list presents the same dependencies.
7. **Why card:** evaluated facts, passed/failed/unknown predicates, rule ID, source URL, checked/effective dates and badges for model estimate, curated official rule, stale, synthetic or conflict.
8. **Extra work chart:** user-controlled earnings scenarios, seven points, net household income and marginal change; table equivalent. Keep household/period fixed and reapply exclusions; describe omitted childcare/travel costs. Never promise that extra work always pays more.
9. **Reconciliation notice:** e.g. “The model returned a UC estimate; your student circumstances may exclude it. We need to check exceptions.” Show raw and adjusted result, omission from total and next question.
10. **Take action/reset:** official application route and checklist; user may copy their plan. Do not submit a claim. Reset clears transient facts. Lost state on refresh is explained.

Alex and Jamie use the same screens, API and rule engine. A controlled demo follows Alex to the top-three plan, opens a source trace and student conflict, then switches to Jamie for unlocks/earnings; disconnect providers to demonstrate partial mode.

## 5. Functional requirements

| ID | Requirement / acceptance |
| --- | --- |
| F1 | Validate explicit GBP annual inputs, household entities, dates and jurisdiction; unknown is not zero; reject inconsistent data with field errors |
| F2 | Serve a versioned entitlement catalogue and rule traces with provenance and effective periods |
| F3 | Calculate eligibility states and model estimates without storing a household; use Glasgow and full-take-up flags explicitly |
| F4 | Produce up to three marginal actions and explain the score, dependencies, exclusions and already-claimed adjustments |
| F5 | Return a next question based on value of information or complete; allow skip/edit and full reassessment |
| F6 | Preserve source conflicts and reconcile before headline, ranking, graph and earnings chart |
| F7 | Return degraded state and warnings on partial results; independent verified rules remain available |
| F8 | Support offline labelled demo fixtures; arbitrary inputs must not receive canned live-looking results |
| F9 | Provide official claim links/checklists; source availability does not imply user eligibility |
| F10 | Optional AI only after deterministic path; extraction confirmation and explanation verification required |

## 6. Non-functional requirements

| Area | Target and boundary |
| --- | --- |
| Accessibility | WCAG 2.2 AA; keyboard, screen-reader labels/errors, focus, contrast, 200% zoom, touch targets and reduced motion; chart/graph text alternatives |
| Privacy | Stateless, no PII storage, no body logs, no persistent browser profile; no-store responses; manual council option; consent before hosted financial-data processing |
| Performance | Local p95 <2s on specified laptop; 5s end-to-end deadline, bounded payloads and seven scenario points |
| Resilience | Per-adapter timeouts, bounded retries, Retry-After, jitter, circuit breaker, public-data cache and partial results; no infinite loading |
| Security | Validate allowlisted fields, bounds and links; no secrets committed; redact errors; no document instructions executed; future dependency lockfiles and secret scan |
| Reproducibility | Pin model/rule/data versions; fixtures only in CI; later one command/container starts complete offline demo |
| Observability | Source health, version and coarse timings only; no household dimensions or identifiable traces |
| Maintainability | Layer boundaries, reviewed ADRs, formatter/linter and tests during build; no app tooling installed in this stage |

## 7. Architecture, API and data

[Architecture](architecture.md) defines the three-layer flow: UI → own API/decision engine → integration adapters. [OpenAPI 3.1](../api/openapi.yaml) is design-only, reviewed before implementation. All responses share `{data, error, meta}` with `meta.degraded`, warning list, request ID and mode; success has error=null, failure data=null. Request IDs are ephemeral correlation IDs, never stored assessment IDs.

| Endpoint | Purpose |
| --- | --- |
| POST /v1/assessments | Full stateless assessment; optional earnings scenarios |
| POST /v1/questions/next | Resend current facts; next useful question or complete |
| GET /v1/entitlements | Catalogue, inputs and source/rule links |
| GET /v1/rules/{id} | Dated predicates and provenance |
| GET /v1/sources/health | Public source status/version; no credentials or internal host details |

Requests carry confirmed facts and consent, not raw documents. Monetary values are integer pence; PE uses its verified units only inside the adapter. GET endpoints never accept household data. HTTP 200 may contain degraded partial results; 422 means invalid facts, 404 missing rule, 503 no usable assessment. Other documented failures use the same envelope. No authentication is proposed for the initial private demo; public exposure requires abuse controls and review.

At least two independent sources support the demo: PE and curated official council-tax guidance. [Data strategy](data-sources.md) requires reviewed snapshots, exact URLs, licences, hashes, retrieval and effective dates. No runtime scraping, no bot bypass. [PolicyEngine integration](policyengine-integration.md) records only supplied observed behaviour and flags missing upstream schemas.

## 8. Decision engine

See [detailed design](decision-engine.md). Base ranking is **expected incremental first-year value ÷ active effort minutes**, weighted by declared likelihood assumptions and adjusted for marginal unlock effects. Rank a feasible portfolio, not independent items: council-tax relief routes interact, UC-dependent edges require confirmed conditions, savings bonuses are not immediate cash, and money already received is not newly claimable.

Adaptive questions maximise plausible improvement in the top-three decision per answering effort. Missing exception inputs trigger questions rather than automatic exclusion. Reconciliation never averages conflicts: verified specific rules may override model outputs; unverified conflict remains uncertain. Student UC override propagates to dependent unlocks and earnings scenarios. Headline ranges are transparent scenario bounds, not statistical confidence intervals.

## 9. Responsible AI

[Responsible AI](responsible-ai.md) answers all four brief questions:

- **Where used:** AI helped draft documentation; future optional extraction and explanation only.
- **Human decisions:** user confirms every fact and chooses applications; team approves policy rules, assumptions and release.
- **Checks:** typed extraction, explicit confirmation, deterministic traces and verification of amounts, conditions and source references; human review of rules.
- **Unavailable/wrong:** manual entry and templates provide the complete product; reject unsupported output. No LLM eligibility, amount or ranking decisions.

External upload processing is deferred until retention/consent/legal review; the initial API contains no upload endpoint.

## 10. Testing and release gates

[Testing strategy](testing-strategy.md) assigns unit, adapter, integration, failure, privacy, accessibility and usability checks. Critical regressions: student UC exceptions; Glasgow geography default; full take-up flags; Jamie CTR mismatch; no duplicated unlock values; annual versus one-off timing; stale rules; AI hallucination; and no household retention.

This repository supplies a design, not passing software checks. Release requires a reproducible clean-checkout demo, core unit tests, at least one full offline integration test, accessibility review, source/licence gates and a measured failure demonstration. See [brief mapping](brief-compliance.md) for each required item and its current status.

## 11. Milestones and team

Phases are ordered gates rather than invented event deadlines; agree timeboxes at kick-off.

| Phase | Deliverable / exit gate | Owner |
| --- | --- | --- |
| 0: specification (this repo) | Scaffold, PRD, API, ADRs and evidence gaps reviewed | All five |
| 1: verified vertical slice | Confirm legal/source gates; Alex manual facts → independent sources → reconciled top-three plan | SWE 1 API/UI integration; SWE 2 decision; SWE 3 adapters |
| 2: coherent experience | Accessible intake, action cards, why trace and failure states | Designer 1 journeys/copy; Designer 2 visual system/accessibility; SWE 1 |
| 3: depth | Jamie, conditional unlocks, adaptive questions and earnings chart with text alternatives | SWE 2 + SWE 3; both designers |
| 4: hardening/demo | Offline startup, tests, benchmark, source freeze and judged walkthrough | All; one teammate cross-reviews each critical change |
| 5: optional stretch | Document extraction/plain-English AI only after deterministic gates | SWE 3 + Designer 1; privacy gate first |

If time contracts, cut uploads, secondary catalogue quantification and animation before cutting provenance, tests or graceful failure. Designers validate comprehension against the decision rather than maximising screen count.

## 12. Risks and mitigations

| Risk | Mitigation / owner |
| --- | --- |
| Wrong policy harms trust | Official evidence, two-person rule review, uncertainty and expiry; SWE 2 |
| Student exclusion oversimplified | Verify full exception list; explicit predicates; conflict notices; SWE 2 |
| PE default or version drift | Explicit Glasgow/claim flags, pinning, parity fixtures; SWE 3 |
| Licence blocks local distribution | Verify AGPL obligations before packaging; hosted consented or labelled fixture demo; SWE 3 |
| Misleading ranking | Show assumptions/sensitivity, net incremental amounts and separate savings; SWE 2 + Designer 1 |
| Discretionary/incomplete support overstated | Unknown awards unquantified, coverage gaps visible; Designer 1 |
| Scope overwhelms team | One complete slice first, expansion gates; all |
| Provider/network failure | Local-first, reviewed snapshots, partial results/offline mode; SWE 3 |
| Financial facts leak | Stateless memory, no logs/storage, consent gates; SWE 1 |
| Dense graphs exclude users | Equivalent lists/tables, keyboard and screen-reader review; Designer 2 |

## 13. Open questions and facts to verify before build

Every entry below is **Unverified — check before build** unless explicitly described as a product choice. Owners must record evidence in the source manifest before enabling affected rules.

1. Current full-time-student UC exclusion and all exceptions; student income treatment and Scottish CTR student conditions (SWE 2).
2. Glasgow exemption/discount interaction with CTR; compare Jamie's £0 CTR model output against the council calculator (SWE 2).
3. PolicyEngine licence/redistribution obligations, local invocation, package pin, metadata entity membership, complete success schema and exact axes request syntax; hosted rate limits/retention and version compatibility (SWE 3).
4. Current railcard price, restrictions and break-even inputs; Help to Save changed eligibility and bonus timing; LISA bonus, limits and withdrawal restrictions (SWE 2).
5. HC2 Scottish criteria and under-26 dental rules; current Warm Home Discount/other energy eligibility; named broadband tariffs and availability (SWE 3).
6. University hardship deadlines/criteria, SAAS residency/funding rules and discretionary award treatment (Designer 1 + SWE 2).
7. Licence/attribution for every source including postcode datasets; organiser position on collection, permitted snapshots and guidance excerpts (SWE 3).
8. Any national unclaimed-benefits headline figure: omit until attributable, dated and verified (Designer 1).
9. Product choice: how users want to balance restricted savings versus cash, active effort versus waiting time, and likelihood assumptions; test rather than infer (designers).
10. Exact offline packaging/one-command tooling, target demo hardware and performance baseline; pick during implementation (SWEs).
11. External AI/hosted processing retention, consent wording and data-protection requirements; no upload launch until reviewed (SWE 1).

## 14. Brief traceability

The extended brief is grading source of truth; slides add branded cohesion and one-command/container demonstration. [Compliance matrix](brief-compliance.md) maps all six requirements and every checklist item to design evidence and build acceptance. Documentation marks planned implementation honestly; it does not claim the challenge is already satisfied by prose.
