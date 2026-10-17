# Backend PRD

17 October 2026 · Owners: Marcus (`aspekts`) and Kay (`naykakashima`) · Design and acceptance plan; implementation pending.

## Outcome, scope and boundaries

For Jamie, a 24-year-old single parent in Glasgow working about 20 hours/week, answer **“Which three should I claim first?”** with a feasible, evidenced sequence and incremental first-year portfolio range. Support fewer than three actions. Alex, 20, in an all-student flat, is the labelled second run. The [technical PRD](../PRD.md), [engine](../decision-engine.md), [architecture](../architecture.md), [adapter](../policyengine-integration.md), [sources](../data-sources.md), [tests](../testing-strategy.md), [ADRs](../adr/README.md) and [OpenAPI](../../api/openapi.yaml) are normative.

Core: UC, Scottish Child Payment, CTR, council-tax exemption/SPD as one alternative-route group, broadband social tariff and Young Persons' Free Bus Travel. Separate experience, decision and integration modules in one initial deployable. PE calculates; geography, band bills, offers and curated rules supply independent decision data. GOV.UK freshness does not satisfy the decision-source requirement.

Non-goals: claim submission, legal award determinations, all councils, broad immigration/disability advice, accounts/profile storage, runtime scraping, bot bypass or product recommendations. Child Benefit is a regression diagnostic, not a seventh core claim. LISA/Help to Save stay unranked information outside both headline bounds. Uploads, change detection, coalescing, earnings scenarios and advanced adaptive optimisation are stretch, gated after the core path.

## Ownership and working boundaries

| Component | Accountable owner | Review / handoff |
| --- | --- | --- |
| `api/openapi.yaml`, all public routes, validation and six-field envelope | Marcus | Abdu/Sophina review consumers; Kay reviews evidence and health fields |
| PE local/hosted adapters, metadata validation, enum/entity mapping and full-take-up flags | Marcus | Kay reviews source/manifest references and captured regressions |
| Request orchestration, PE-facing student gates and reconciliation | Marcus | Kay supplies reviewed predicates; both approve exceptions before enabling |
| GOV.UK freshness; postcodes.io; Scottish band bills; Ofcom offers | Kay | Marcus reviews adapter boundary and failure integration |
| Curated rules, Glasgow routes, rule-pack loading and snapshot/provenance manifest format | Kay | Marcus is second policy/contract reviewer; effective-date verification remains required |
| `/v1/sources/health` aggregation, statuses and fixtures | Kay | Marcus supplies route/envelope and PE health contribution |
| Shared decision engine | Marcus + Kay | Suggested default: Marcus owns evaluation/ranking/interactions; Kay owns rule loading/entries and data validation. Confirm at kickoff |
| End-to-end API/UI contract and offline demo | Marcus + Kay with Abdu + Sophina | Named evidence owner per milestone below; no assumed frontend role titles |

Kay starts with GOV.UK freshness because it is bounded and useful for learning the adapter, fixture and test pattern. It only adds an optional badge and must never block assessment, so it is too small to be Kay's whole engineering scope. Kay then takes the decision-changing non-PE sources and rules data. Marcus retains the calculation/API layer and the gates that change PE inputs/results. This divides substantial work while keeping policy interpretation under two-person review.

Pedro is PM across both teams and the escalation point for scope and persona questions. He owns persona sign-off, PRD/open-question upkeep, compliance, organiser answers, demo/pitch and user testing; see the [PM track](README.md#milestone-level-pm-track). Engineering ownership above is unchanged. Pedro makes final scope-cut decisions with owner input; technical verification gates still apply.

## Endpoint specification

Exact schemas, bounds and examples live in [OpenAPI](../../api/openapi.yaml). Do not expose upstream PE paths as public Unclaimed endpoints. All routes return `application/json`, the common envelope and `Cache-Control: no-store`, including errors. GETs accept no household facts. No stored assessment ID or authentication is proposed for the private demo; public exposure needs separate review.

| Public operation / operationId | Purpose and inputs | Output / invariants | Errors declared in OpenAPI | Degraded behaviour | Owner |
| --- | --- | --- | --- | --- | --- |
| `POST /v1/assessments` / `assess` | `AssessmentRequest`: required `assessment_date`, `mode`, `facts`; optional `consent_hosted_calculation` (default false), 2–7 `earnings_scenarios_annual_pence` | `AssessmentEnvelope` → `Assessment`: joint headline, ≤3 actions, traces/evidence, reconciliations, omissions, ranking, liability, notices; no canned values for arbitrary inputs | 400, 413, 415, 422, 429, 500, 503 | 200 with independent results, omitted IDs, errors and `degraded=true`; no usable assessment → 503; unsupported stretch/offline profile → 422 | Marcus; Kay guarantees input evidence |
| `POST /v1/questions/next` / `nextQuestion` | `QuestionRequest`: required date/mode/facts; optional `skipped_question_ids`; resend current confirmed facts | `NextQuestionEnvelope` → `complete`, `question`; complete iff question is null; gate before exclusion, explain `why`; skippable unknown remains unknown | 400, 413, 415, 422, 429, 500, 503 | Retain usable question from supported rules with degraded evidence; no usable result → 503. Do not infer exclusion from skipped/unknown facts | Marcus; Kay supplies question/rule inputs |
| `GET /v1/entitlements` / `listEntitlements` | No parameters; catalogue only | `CatalogueEnvelope` → `entitlements`, `sources`; `scope=core` or `secondary_information`; methods and required inputs; no personalised eligibility | 400, 429, 500, 503 | Return usable reviewed catalogue with missing/stale evidence flagged; 503 if unavailable; never enable an expired numeric rule | Marcus route; Kay catalogue |
| `GET /v1/rules/{id}` / `getRule` | Required `id`, pattern `^[a-z0-9-]{1,80}$` | `RuleEnvelope` → dated predicates/template, jurisdiction, provenance, interactions and value base; public rule only, no household result | 400, 404, 429, 500, 503 | A readable unverified/stale rule is disclosed as such, not eligibility proof; absent ID → 404; unavailable rule store → 503 | Marcus route; Kay rule payload |
| `GET /v1/sources/health` / `sourceHealth` | No parameters; public status only | `SourceHealthEnvelope` → sources with `source_id`, `status`, `checked_at`, `version`; no payloads, identifiers, secrets or stack traces | 400, 429, 500, 503 | 200 can report unavailable/stale dependencies; usable snapshots can sustain decisions. Global flag reflects assessment-relevant evidence gaps, not an optional freshness outage alone. No usable health result → 503 | Kay semantics/aggregation; Marcus route/PE status |

Common error mapping: 400 `INVALID_REQUEST` for malformed requests; 413 `PAYLOAD_TOO_LARGE`; 415 `UNSUPPORTED_MEDIA_TYPE`; 422 `INVALID_REQUEST` for facts/schema/unsupported mode capability; 404 `NOT_FOUND`; 429 `RATE_LIMITED` with integer-seconds `Retry-After`; 500 `INTERNAL_ERROR`; 503 `UNAVAILABLE`. Partial assessment evidence failures use `ADAPTER_ERROR`, `SOURCE_UNAVAILABLE` or `RULE_CONFLICT` as appropriate. Redact all messages and `details[].path/message`; never echo household values or raw provider errors. Only return statuses declared for that route.

### Validation and orchestration acceptance

- [ ] Bound requests at 64 KiB, 1–10 people and specified monetary limits; reject unknown properties. Integer GBP pence on our API, explicit unit conversion only inside adapters.
- [ ] Validate exactly one self, unique person IDs, membership/age/relationship consistency, dates, answer types and known IDs, no duplicate answers, choices and cross-field contradictions. Use the [typed answer registry](../decision-engine.md#typed-answer-registry-for-the-draft-api); a broad JSON `number` is not permission to accept fractional pence/counts.
- [ ] Omitted facts and allowed nulls mean unknown; do not send null in fields that disallow it. `already_claimed_ids` prevents double counting; the missing already-received-amount contract is tracked below.
- [ ] Select reviewed effective rule packs; establish exemption first, otherwise count disregarded adults and apply SPD before CTR. Separate water/sewerage; cap combined relief at the baseline council-tax component.
- [ ] Kay supplies complete student predicates; Marcus applies UC/CTR gates before PE. Confirmed exclusion maps to `is_uc_eligible:false`. Only use a CTR eligibility input found in pinned metadata; otherwise omit that requested output and enforce the exclusion in the input plan. Never patch UC alone after calculation. Student lone parents pass exception gates subject to means tests/student income and liability.
- [ ] Validate PE enums, variable names, types, entities, membership and periods locally. Explicit `region=SCOTLAND`, `local_authority=GLASGOW_CITY`; region selects the scheme. Set applicable benunit `would_claim_uc`, `would_claim_child_benefit`, `would_claim_council_tax_reduction` and person `would_claim_scp` only after gates. A claim flag cannot bypass an exclusion.
- [ ] Reject any null requested PE response output, even `status:ok`; null request placeholders are valid. Check finite numeric values, scalar/series shape and requested length. Local/hosted version mismatch produces partial output, never silent mixing.
- [ ] Marcus enumerates every feasible subset of ≤3 actions, including empty; rejects exclusive conflicts/cycles, counts a new prerequisite as a slot and models actual award branches. Recompute UC/CTR/SCP/tariff interactions and count each delta once. No fourth-action unlock value.
- [ ] Rank expected first-year value only with defensible probabilities. Otherwise expected values are null, base scenarios are provisional and `ranking.calibrated=false`. Qualitative likelihood never becomes an arbitrary weight; effort only breaks value ties or filters quick wins. Follow evidence → effort → stable ID tie-breaks in the engine spec.
- [ ] Reconcile before totals/ranking; retain reasons/rule versions, never average conflicts. Omit disputed lower-bound amounts and unknown discretionary awards. Calendar-year PE outputs need a labelled, justified conversion to the next 12 months.

## Adapter and source specifications

The [source register](../data-sources.md) holds exact known URLs, licences and dated evidence. No snapshots exist. The fixtures below are build obligations, not delivered artefacts. Shared adapter boundary: normalised data or typed failure, source ID, effective period, version/hash, warnings and evidence status. Integration never chooses priorities.

| Source / owner | Access method | Cache / snapshot | Failure and recovery | Required fixtures |
| --- | --- | --- | --- | --- |
| PolicyEngine / Marcus | Pinned local `policyengine-uk` first. Capture `/specification` and `/uk/metadata` at build time; hosted `POST /uk/calculate` only with explicit consent, retention review and compatible pin. Health endpoints public; `calculate-full` dev only; never storage endpoints | Pin package + metadata together; manifest hashes. Never persist household requests/results. API 3.38.1 / metadata 2.130.1 and PyPI 2.135.1 are supplied observations, not an agreed compatible pin | Invalid enums/entities rejected before dispatch; null/malformed output, timeout or version mismatch → adapter failure. Local failure → consented compatible hosted attempt only within deadline → independent reviewed partial results or 503 | Exact success wrapper, entity error, invalid enum/null success, claim flags, region/LA, scalar/7-point axes, mismatch, timeout and consent declined; Jamie/Alex/student-parent regressions |
| GOV.UK Content API / Kay, first task | Keyless `https://www.gov.uk/api/content/universal-credit`; use `public_updated_at` only as page freshness; does not cover mygov.scot | Cache public response/last successful timestamp with retrieval/hash; retain a clearly dated badge or omit it. No auto-rule updates | Timeout/429/missing timestamp/invalid JSON: hide or mark badge unavailable. Never alter eligibility, totals, availability or block assessment; no assessment degradation solely for this optional display failure | Valid timestamp, absent/malformed date, unchanged/cached response, timeout/429; demonstrate identical assessment with adapter on/off |
| postcodes.io / Kay | Keyless postcode-to-council adapter; supplied G12 8QQ → Glasgow City. Public API transport gap is Q1 below | Cache public geography only with terms/attribution; discard postcode from transient household flow after resolution; never store postcode linked to household facts | Bad/no match/timeout → manual council selection; unknown jurisdiction remains unknown. Outside Glasgow show explicit coverage limits | Glasgow, other council, invalid/no match, timeout, cache hit and manual selection |
| Scottish Government band-bill dataset / Kay | Build-time download from council-tax datasets page; manually identify exact 2026/27 workbook and Glasgow band rows | Reviewed immutable workbook + normalised table + exact URL/hash/licence/period; preserve separate water/sewerage and applied relief. Frozen demo snapshot | Missing/malformed/wrong-year row → no guessed bill; ask for confirmed council-tax-only baseline or omit affected amounts. Public outage may use effective reviewed snapshot; expired evidence cannot enable numbers | Glasgow band B row, missing band, new schema, mixed water/sewerage total, prior relief, expired period; £1,400 Jamie example is illustrative, not official band B |
| Ofcom social tariffs / Kay | Build-time curated offers from Ofcom plus exact provider links; manually check qualification, price, availability, service and exit terms | Original summaries and permitted reviewed offer snapshot; IDs, date, provider conditions and licence/terms; no runtime page scraping | Expired/unverified offer or unknown availability/bill/exit cost → unknown saving/signpost; no advertised saving substituted for net displaced bill value | Eligible awarded benefit, application-only prerequisite, unavailable provider, current bill below offer, exit fee, stale offer and missing price |
| Curated rules / Kay; Marcus second reviewer | Official UC/SCP, Scottish student CTR legislation, council-tax relief and Transport Scotland guidance from source register; Glasgow routes manually captured | Versioned rule packs/manifest; jurisdiction, effective dates, owner/reviewer, verification. No legal effective date inferred from a page edit or retrieval | Missing exception/effective date → uncertain/referral; expired numeric rule omitted; broken graph/references rejected. Never scrape Glasgow or bypass challenge | Six groups eligible/ineligible/unknown, student exceptions, exemption/SPD residual CTR, bus card/age 5/21/22 boundaries, cyclic dependencies, expired dates and bad references |
| Glasgow official routes / Kay | Human review of application/calculator pages; exact links still pending | Dated permitted original summaries/URLs; capture reviewer and verification | Bot challenge or inaccessible page → no bypass, unresolved numeric correctness gate; use known referral rather than invented application URL | Missing/verified link, unavailable calculator, reviewed comparison evidence |

### Snapshot, provenance and resilience

Kay owns the internal manifest format: `source_id`, exact URL/publisher, jurisdiction, `retrieved_at`, `last_checked_at`, `effective_from/to`, hash/version, licence/asset exceptions, owner/reviewer and verification status. Marcus supplies PE package/metadata hashes and maps the combined manifest to public `snapshot_id`; it is not a PE model version. Public `Source` fields are a subset, enumerated in the [handoff](interfaces.md). Do not invent publisher/hash/owner fields in API responses. Record immutable reviewed changes and freeze the demo snapshot; unknown effective dates stay null and cannot certify a numeric rule.

Cache only public metadata/geography/source data with stale-while-revalidate; legal expiry wins over cache freshness. Honour the architecture's 5s total deadline, 2s local budget, hosted attempt ≤1.5s if time remains, at most one transient idempotent retry with backoff/jitter and `Retry-After`; no validation-error retry. Advanced circuit breaker/token bucket are optional after core gates. No request-body logs, profiles, analytics household dimensions or persistent household cache. No browser-to-provider calls.

## Frontend handoff and dependencies

The [shared handoff contract](interfaces.md) defines every consumed field and backend guarantor, including full synthetic Jamie payloads. Marcus guarantees the envelope/schema, Kay guarantees non-PE provenance/rule/health content, and Marcus guarantees computed amounts/interactions. Abdu and Sophina must not derive eligibility, rank, fill null money with zero or sum action cards into a headline.

Frontend dependencies: agree supported manual intake controls and typed question IDs; confirm hosted-consent copy; deliver unknown/skipped-answer semantics; review trace/provenance wording and degraded states; exercise fixtures through the same API client used for live integration. Abdu/Sophina report required fields against OpenAPI before implementing unavailable controls. Shared endpoint examples currently contain no ranked Jamie actions; add reviewed complete-action consumer fixtures during build, labelled synthetic rather than award oracles.

## Testing obligations and evidence

All obligations extend the [testing strategy](../testing-strategy.md). CI must use recorded synthetic fixtures only, with model/metadata/source hashes; opt-in live parity/source checks are separate. Documentation validation is not software testing.

| Level | Accountable owner | Acceptance evidence |
| --- | --- | --- |
| Rule/data unit | Kay, Marcus reviews | Boundaries, missing versus zero, jurisdiction/effective dates, student predicates, bill decomposition, offers, manifest/reference/graph validation |
| Decision/ranking unit | Marcus, Kay reviews | Exhaustive-vs-greedy counterexample, all ≤3 feasible combinations, already-claimed deltas, conditional award branches, no duplicate/4th-slot value, scenarios, stable ties and 2× effort invariance except tie/filter |
| Adapter contracts | Marcus PE; Kay non-PE | Exact recorded wrappers normalise to typed results; reject invalid metadata mappings/nulls; failure/cache/expiry fixtures for each source above |
| API/consumer contract | Marcus with Abdu/Sophina | Every declared success/error shape and synthetic example validates; unknown fields, bounds, IDs, 422/503, no-store, redaction and Retry-After; consumer renders nulls/empty results honestly |
| Required offline integration | Marcus orchestrates; Kay supplies reviewed fixtures; Abdu/Sophina wire UI | Intake → own API → decision → local-model fixture + official band-bill snapshot + reviewed council-tax rules + Ofcom comparison → reconciled ranked plan with matching provenance |
| Failure integration | Marcus + Kay | Turn PE off, decline hosted consent, timeout, expired rules and manual council path; independent results survive with errors/degraded, no invented money; arbitrary offline facts rejected |
| Privacy/performance/reproducibility | Marcus API/PE; Kay public snapshots | No household logging/persistence, no-store and secret scan; clean-checkout one-command offline startup; measured cold start and p95 local <2s over 100 synthetic 10-person requests on named demo hardware; 5s deadline |

Mandatory PE/correctness cases:

- [ ] Jamie supplied regression: £14k earnings, child 3, £7,200 rent, illustrative £1,400 bill/B; UC ~£10,241, Child Benefit ~£1,407, SCP ~£1,466, CTR £0. Record exact captured precision/version, never claim these rounded observations are legal entitlements. Independently compare residual CTR with Glasgow calculator/adviser before enabling it.
- [ ] Rent-inclusive Alex diagnostic: raw PE ~£6,163 UC; UC-only false input still ~£787 CTR. New input plan prevents both spurious awards; all-student exemption gives zero liability and zero CTR without additive SPD.
- [ ] Student lone parent: UC and CTR exception gates allowed, not blanket exclusion; remaining means/student-income rules and liability still apply.
- [ ] Mixed household: disregard students, 25% SPD if one counted adult, then CTR only on residual; combined relief ≤ baseline bill.
- [ ] Invalid `region=ENGLAND`, wrong entity/membership/period rejected locally; `status:ok` plus any null requested output becomes `ADAPTER_ERROR`, preserving independent results or returning 503.
- [ ] Region diagnostic confirms Scotland's scheme selection across alternate LA inputs; production explicitly sends Glasgow. Do not blame Jamie's £0 CTR on MAIDSTONE.
- [ ] Applicable take-up flags true after gates; local/hosted pin mismatch, declined consent, unsupported scalar/axis lengths and per-point reconciliation handled.
- [ ] Each of six groups has intake → rules/provider → trace/output tests for eligible, ineligible and unknown paths; LISA/Help to Save absent from actions/headline.

## Milestones and acceptance

Sequence by exit gate rather than assumed hackathon hours. No milestone is already passed by this documentation PR.

| Gate | Marcus tasks | Kay tasks | Exit criteria / frontend dependency | Persona-check acceptance criterion |
| --- | --- | --- | --- | --- |
| B0: kickoff/contract | Confirm engine split, HTTP ownership and API gaps with frontend; select compatible PE pin/capture plan | Confirm rule split, manifest design and second-review workflow; scope freshness fixture | Marcus, Kay, Abdu and Sophina agree field/state matrix and technical gap decisions; Pedro records scope/persona decisions | Persona check: the field/state matrix supports Jamie’s decision and student exceptions — Pedro signs off (pending). |
| B1: adapter pattern and parallel mocks | Envelope/validation skeleton and PE metadata/fixture capture; measure local packaging feasibility | First implement/test optional GOV.UK freshness adapter, then public snapshot interface | Freshness on/off leaves assessment unchanged; frontend can consume schema-valid deterministic mock responses; no live-provider dependency in CI | Persona check: honest mocks and optional freshness keep Jamie’s decision usable — Pedro signs off (pending). |
| B2: decision-changing data and Jamie slice | PE input gates, orchestration, reconciliation, ranking/interactions and API contracts | Geography/manual-council support, bill/offer adapters, reviewed six-group rule pack, source-health aggregation | Combined Jamie integration passes with dated evidence; unknowns and award prerequisites handled; frontend sees field-complete plan and trace fixtures | Persona check: the evidenced feasible sequence answers Jamie’s “Which three should I claim first?” and handles student gates — Pedro signs off (pending). |
| B3: correctness and freeze | Golden PE cases, contract/failure tests, consent/no-store checks and startup/performance record | Source/terms/date review, expired/malformed fixtures, Glasgow CTR comparison and immutable manifest freeze | Two-person rule review, six-group checks, offline Jamie + PE-off path pass; unresolved affected claims remain disabled/referrals | Persona check: Jamie and students receive no misleading awards when evidence or providers fail — Pedro signs off (pending). |
| B4: release rehearsal | Clean-checkout command, demo laptop timings, API/UI integration with frontend | Frozen public-data licences/attribution, health and omission walkthrough | Jamie → action → evidence → degraded run is reproducible; Alex second run correct; frontend usability/accessibility gates met | Persona check: the rehearsed Jamie decision and Alex second run remain understandable when a source is disabled — Pedro signs off (pending). |
| B5: optional stretch | Earnings axes after core, reconciled each point | Additional data only with reviewed provenance; no auto-publication | Pedro approves scope after B4/F4 with engineering owner input; unsupported scenario requests still return 422 | Persona check: any approved stretch serves Jamie/student needs after the core gates — Pedro signs off (pending). |

## Risks and open questions

Pedro owns this list: triage, assign owners/next actions and record resolutions or explicit contradictions with the technical PRD. Technical owners below supply evidence.

| Risk / unresolved item | Owner / next action | Build consequence |
| --- | --- | --- |
| PE package/API metadata version divergence, startup cost and hosted retention/rate limits | Marcus: capture compatible pins, parity/licensing evidence and measured setup | **Unverified — check before build**; no silent hosted fallback or fixture-as-live behaviour |
| Full student exceptions/student-income treatment and independent residual CTR validation incomplete | Kay rules + Marcus input/reconciliation; obtain second review/calculator or adviser evidence | **Unverified — check before build**; affected confident exclusions/amounts blocked |
| Exact workbook/period/components, provider offers, Glasgow links and redistribution terms absent | Kay captures dated evidence; Marcus second review | **Unverified — check before build**; omit affected amounts, not guessed prices |
| Public API lacks postcode transport, freshness timestamp, predicate outcomes and several intake details | Marcus leads Q1–Q7 in [shared contract](interfaces.md#open-contract-questions); Kay and frontend review | Resolve before affected feature wiring; keep manual council and text trace baseline |
| Suggested engine split or frontend workstreams may not fit skills/capacity | Four assigned teammates confirm at kickoff | Suggestions are not assertions about historic SWE/designer identities |
| Day-1 organiser answers and demo hardware not recorded | Pedro obtains and records answers from the technical PRD checklist; Marcus records hardware | **Unverified — check before build**; no claimed organiser approval |
| Secondary support is easy to over-quantify | Kay verifies current SAAS/UofG/WHD terms; Marcus tests CSP PE mapping; Abdu/Sophina own signposting presentation | Keep secondary items unranked/unquantified as specified; no scope expansion by accident |

API contradictions and missing fields are recorded in the handoff questions; this PR changes no behaviour or OpenAPI schema. The source register also says all secondary-table items are outside core while repeating free bus travel as core; follow the technical PRD's explicit core scope and ask Kay to clarify that heading in a later source-register edit.
