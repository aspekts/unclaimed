# Backend–frontend handoff contract

17 October 2026 · Shared by the [backend](backend.md) and [frontend](frontend.md) PRDs. [OpenAPI 3.1](../../api/openapi.yaml) is the exact wire contract; this document maps consumer dependencies to accountable people and records gaps without extending the API.

Marcus's initial B0 direction is recorded in [ADR 0007](../adr/0007-hackathon-contract-decisions.md). Use the [shared minimum-facts contract](facts-contract.md) for Q5 field names and semantics across the team; those additions require OpenAPI adoption before wire use. Marcus owns Q4's schema extension. The existing wire examples below are unchanged.

## Ownership and compatibility rules

Marcus guarantees HTTP routes, validation, envelopes and schema compatibility for every operation. Kay guarantees non-PE rule/source/catalogue/health content and provenance; Marcus guarantees PE metadata/results, input gates, orchestration and computed portfolio/reconciliation semantics. Abdu and Sophina own the consumer and review breaking changes together; their internal split is a kickoff decision. A row with a content owner does not transfer Marcus's public API responsibility.

No new field, endpoint, question ID or query flag is implied by a mockup. Marcus changes OpenAPI before consumer wiring, with Kay and frontend review. Consumer fixtures must validate against it. No household GET parameters, stored assessment IDs, upstream PE wrappers or runtime provider calls from the browser.

## Request fields relied on by frontend

| Path / schema | Exact fields and constraints | Backend guarantor |
| --- | --- | --- |
| `AssessmentRequest` | Required `assessment_date` (ISO date), `mode` (`live` or `offline_demo`), `facts`; optional `consent_hosted_calculation` (false by default), `earnings_scenarios_annual_pence` (2–7 non-negative integer pence, stretch only; unsupported → 422) | Marcus |
| `QuestionRequest` | Required `assessment_date`, `mode`, `facts`; optional `skipped_question_ids[]`. It has no hosted-consent or earnings-scenario field | Marcus; Kay question/rule selection inputs |
| `facts` / `Facts` | Required `council` (`GLASGOW_CITY`, `OTHER`, `UNKNOWN`) and `people[]` (1–10); optional `rent_annual_pence`, `council_tax_annual_pence` (council-tax baseline excluding water/sewerage), `capital_pence`, `already_claimed_ids[]` (≤50), `answers[]` (≤100). Monetary integers 0–100,000,000 | Marcus validation; Kay council/rule/bill semantics |
| `facts.people[]` / `Person` | Required `id`, `age` (0–120), `relationship_to_applicant` (`self`, `partner`, `child`, `other`); optional `full_time_student` (boolean/null), `employment_income_annual_pence` (0–100,000,000 integer). Unique IDs, exactly one self and consistent relationships required at runtime | Marcus |
| `facts.answers[]` / `Answer` | Required `question_id`, `value` (string/number/boolean/null structurally). Runtime ID/type/choice/unit rules from [typed registry](../decision-engine.md#typed-answer-registry-for-the-draft-api); no duplicates/unknown IDs; integer pence/counts where required, null means unknown | Marcus validation/evaluation; Kay reviewed registry-backed rules |
| Rule lookup | `GET /v1/rules/{id}` path `id`: `^[a-z0-9-]{1,80}$`; GET catalogue/health have no parameters | Marcus routes; Kay public data |

Unknown optional facts are omitted if their field disallows null; do not substitute zero, false or empty string. API money is integer GBP pence; unit conversion for display is the consumer's job. `capital_pence` is a stock, not annual income. Confirmed already-claimed IDs are not evidence of a newly submitted claim being awarded. Current contract limitations for amounts/award status are below.

## Response envelope: every route and status

| Exact path | Consumer use and invariant | Backend guarantor |
| --- | --- | --- |
| `data` | Typed success payload, including partial success; null on fatal `ErrorEnvelope`. Inspect HTTP status too | Marcus |
| `errors[].code` | One of `INVALID_REQUEST`, `NOT_FOUND`, `UNSUPPORTED_MEDIA_TYPE`, `PAYLOAD_TOO_LARGE`, `RATE_LIMITED`, `UNAVAILABLE`, `INTERNAL_ERROR`, `ADAPTER_ERROR`, `SOURCE_UNAVAILABLE`, `RULE_CONFLICT` | Marcus; Kay supplies non-PE failure classification |
| `errors[].message`, `errors[].details[].path`, `errors[].details[].message` | Safe explanation and field error binding; no raw provider errors or household values. Fatal errors array nonempty; complete success errors empty | Marcus |
| `degraded` | True for omitted/uncertain required evidence, synthetic design examples or provider failure; not an eligibility label. Partial output remains useful; synthetic design example can have no errors | Marcus propagation; Kay source evidence flags |
| `provenance[]` | Used evidence, same `Source` shape below. Join by ID, do not infer eligibility from badge | Kay non-PE; Marcus PE and envelope composition |
| `engine_version` | Nullable decision-engine build version, never PE version | Marcus |
| `snapshot_id` | Nullable immutable combined rule/data/PE-metadata manifest ID; null if unavailable | Kay manifest format/content; Marcus combined-manifest ID emission |
| HTTP headers | All responses `Cache-Control: no-store`; 429 `Retry-After` integer seconds; use JSON content type | Marcus |

For 200 partial results, render usable `data`, errors and omissions together. For `data=null`, show failure recovery, not an empty successful assessment. A provider failure does not wipe independent reviewed rules. Source health can list an optional freshness source unavailable without preventing assessment. A local network error is a frontend transport state, not a fabricated server response.

## Assessment field guarantees

All paths below are under assessment `data`. Objects and arrays listed as required remain present even when empty; optional source fields may be absent. Array ID references must resolve to the corresponding catalogue/rules/evidence or be reported as a backend contract defect; the frontend must not manufacture records.

| Exact paths | Consumer and semantic guarantee | Backend guarantor |
| --- | --- | --- |
| `headline.lower_pence`, `headline.upper_pence`, `headline.value_basis` | Joint selected-portfolio range, not sum of cards; bounds nullable, known bounds ordered. Bases: `first_year_cash`, `first_year_bill_saving`, `restricted_savings`, `unknown`, `first_year_portfolio`. Headline excludes financial products/unknown discretionary awards and disputed lower-bound amounts | Marcus ranking/interactions; Kay bill/rule evidence |
| `actions[].entitlement_id`, `actions[].rank`, `actions[].eligibility` | ≤3 actions; rank 1–3 in prerequisite-first order; eligibility `eligible`, `conditional`, `unknown`; catalogue name by entitlement ID | Marcus decision; Kay catalogue IDs |
| `actions[].value.lower_pence`, `.upper_pence`, `.value_basis` | Incremental action value with labelled basis, not independently additive portfolio savings; null ≠ zero | Marcus |
| `actions[].likelihood`, `actions[].expected_first_year_value_pence`, `actions[].base_scenario_first_year_value_pence` | `certain/likely/possible` are qualitative, never probability weights. Expected value nullable without defensible probabilities; base nullable too; no invented numbers | Marcus; Kay evidence for labels |
| `actions[].rule_ids[]`, `actions[].source_ids[]`, `actions[].prerequisite_ids[]`, `actions[].exclusive_group` | Stable links for why/dependency/exclusive-route views; prerequisites already satisfied or earlier in plan. Applying alone is not an awarded condition; exclusive group nullable | Kay rule/ID integrity; Marcus feasible-plan semantics |
| `actions[].effort_minutes_range.lower`, `.upper`, `.basis` | Positive integer active minutes, ordered lower≤upper; editorial/unvalidated basis visible. Effort only tie-break/filter | Marcus ranking consumption; Kay curated basis |
| `actions[].apply_url`, `actions[].assumptions[]`, `actions[].ongoing_obligations[]`, `actions[].waiting_time_note`, `actions[].risks[]` | Nullable official link; disclose conditions, elapsed waits, duties and downside separately; no guess when link absent | Kay reviewed routes/content; Marcus interaction/award/timing assumptions |
| `sources[]` | Assessment source register using `Source` shape; joins action IDs, traces and provenance | Kay non-PE; Marcus PE/composition |
| `reconciliations[].entitlement_id`, `.model_annual_pence`, `.adjusted_annual_pence`, `.status`, `.reason`, `.rule_ids[]` | Model/adjusted values nullable; `overridden` or `unresolved`; explanation before relying on money. No averaging; reviewed gates constrain PE before calculation | Marcus; Kay constraining rules |
| `earnings_scenarios[].employment_income_annual_pence`, `.net_household_income_annual_pence`, `.reconciled` | ≤7 points, annual same-household/year values; net nullable. Plot only known reconciled points; empty array when absent. Stretch | Marcus |
| `omitted_entitlement_ids[]` | Explicit missing-coverage list, not evidence of ineligibility | Marcus with Kay source failure/coverage inputs |
| `trade_offs[].entitlement_id`, `.reason`, `.versus_entitlement_ids[]`, `.best_plan_with_it[]`, `.base_difference_first_year_pence`, `.explanation` | [ADR 0012](../adr/0012-explain-trade-offs.md). Required array from OpenAPI 0.5.0, may be empty. Each left-out candidate appears once here or in `omitted_entitlement_ids[]`, never both. Reason `exclusive_route`, `prerequisite_slot`, `lower_value`, `adds_nothing` or `unknown_value`; `versus` IDs are in `actions[]`; best plan nullable; difference non-negative or null; explanation is a backend template shown verbatim. Ordered closest alternative first. Never financial products | Marcus; Kay exclusive-group/prerequisite semantics |
| `rule_pack_version`, `model_version` | Rule pack string; PE model nullable. Do not substitute `engine_version` or imply a pin when unavailable | Kay rule version; Marcus model version |
| `ranking.objective`, `.calibrated`, `.assumptions[]`, `.sensitivity_note`, `.quick_wins_max_minutes`, `.feasible_portfolio_count` | Objective fixed `expected_first_year_incremental_value`; uncalibrated/base-scenario ranking disclosed; no arbitrary likelihood weights; quick-wins nullable and request transport unresolved. Portfolio count (required from OpenAPI 0.5.0, ADR 0012) is a non-negative integer for “compared N combinations” copy | Marcus |
| `council_tax_liability.baseline_annual_pence`, `.route`, `.residual_before_ctr_annual_pence`, `.ctr_annual_pence` | Nullable monetary fields; route `exempt`, `single_person_discount`, `none`, `unknown`; exemption/SPD before residual CTR, cap combined relief at baseline excluding water/sewerage | Marcus sequencing/calculation; Kay baseline/rules |
| `financial_information[].id`, `.information`, `.required_contribution_note`, `.risks[]`, `.source_ids[]` | Separate unranked information, never actions/headline; show required contributions and access/bonus risks | Kay reviewed data/text; Marcus exclusion/composition |
| `estimate_notice`, `referral_urls[]` | Exact estimate-only notice; official advice routes; included in result/headline/copied plan | Marcus presence/constant; Kay reviewed referral links |

## Evidence and other endpoint payloads

| Payload / exact fields | Consumer guarantee | Backend guarantor |
| --- | --- | --- |
| `Source` required: `id`, `url`, `last_checked_at`, `verification`, `badge` | Checked timestamp nullable; `verification=verified` or `unverified_check_before_build`; badge `model_estimate`, `curated_official_rule`, `stale`, `synthetic`, `conflict`. Verification is evidence status, not an award | Kay non-PE; Marcus PE |
| `Source` optional: `effective_from`, `effective_to`, `licence`, `role` | Dates/licence nullable when supplied; role `calculation_provider`, `decision_data`, `freshness_only`. Absent dates remain unknown; never infer legal freshness from page edits | Kay non-PE; Marcus PE |
| `NextQuestion`: `complete`, `question`, `settled_question_ids[]`, `stale_question_ids[]`; `question` non-null fields `id`, `prompt`, `why`, `answer_type`, `choices[]`, `can_skip`, `decision_impact`, `impact_note` | Complete iff question null; answer types per Q4. Explain why gate matters; skippability controls unknown flow; validate choices. Highest-impact question first ([ADR 0013](../adr/0013-question-decision-impact.md)). `decision_impact` (`changes_plan`, `changes_amount` or `completes_evidence`) and `impact_note` (a backend template shown under `why`) are **required** from OpenAPI 0.4.0: a breaking change for consumers that validate `Question` strictly. `settled_question_ids` (answered and skipped questions the engine used, in asking order) and `stale_question_ids` (supplied answers or skips that no longer apply; ignored, clients drop them) are required from OpenAPI 0.6.0 ([ADR 0014](../adr/0014-engine-pruned-follow-up-dialogue.md)) | Marcus API/selection; Kay reviewed prompt/conditions |
| `Catalogue`: `entitlements[]`, `sources[]`; each entitlement `id`, `name`, `method`, `required_inputs[]`, `rule_ids[]`, `source_ids[]`, `verification`, `scope` | Methods `policyengine`, `own_rule`, `curated`, `signpost`; core/secondary scope distinct; not personalised eligibility. Child Benefit not a seventh core action | Kay content; Marcus route |
| `Rule`: `id`, `version`, `jurisdiction`, `effective_from`, `effective_to`, `predicates[]`, `explanation_template`, `sources[]`, `verification`, `exclusive_group`, `prerequisite_ids[]`, `affected_amounts[]`, `value_base` | Public rule definitions, not per-household predicate outcomes. Effective dates/exclusive group nullable; CTR value base describes residual sequencing | Kay; Marcus reviews PE-facing gates |
| `SourceHealth`: `sources[].source_id`, `.status`, `.checked_at`, `.version` | Status `available`, `stale`, `unavailable`, `unknown`; timestamps/version nullable; public dependency status only. Readiness is not policy correctness | Kay aggregation; Marcus PE contribution/route |

The internal manifest additionally records publisher, retrieval time, hash, jurisdiction, owner/reviewer and asset terms per [sources](../data-sources.md#manifest-manual-refresh-and-fallback). Those are not public `Source` properties. Preserve the distinction until an API change is approved.

## Open contract questions

Marcus has supplied the initial decisions below. Implementation details and policy/source verification remain **Unverified — check before build** where called out. Pedro records scope/persona decisions; technical owners resolve the remaining wire details before affected implementation. The six-group scope and ranking objective are unchanged.

| ID | Existing-doc tension / missing field | Owner and decision needed | Safe current-contract baseline |
| --- | --- | --- | --- |
| Q1 | Postcode transport absent from the current wire contract | Decided: resolve through our API. Declared in OpenAPI 0.3.0 as `POST /v1/councils/resolve` ([ADR 0009](../adr/0009-b2-orchestration-decisions.md)); the default resolver is the postcodes.io adapter (`integration/sources/postcodes_io.py`), still **Unverified — check before build**, with a synthetic resolver for CI; frontend uses no direct provider calls | Manual `facts.council` remains the recovery path (`manual_selection_required`); the postcode is never echoed or stored |
| Q2 | Publisher freshness has no timestamp field | Decided: omit badge and freshness implementation from this hackathon slice | Keep decision-source evidence dates; no freshness schema addition |
| Q3 | No evaluated-predicate/versioned lookup interface | Decided: no new public trace interface required for the hackathon | Use current facts, evidence, assumptions, rule definitions and reconciliation reasons; retain internal correctness gates |
| Q4 | Questions lack date/string-ID types | Done in OpenAPI 0.3.0: `answer_type` adds `integer` (with `unit`, `minimum`, `maximum`), `date` and `id` | `number` remains valid for older consumers |
| Q5 | Minimum award, bill, offer and card facts absent | Adopted in OpenAPI 0.3.0 as optional `benefit_awards`, `council_tax`, `broadband` and `bus_travel`, with cross-field validation; Kay reviews rule/source semantics | Unknown stays unknown; no duplicate claims/savings or application-as-award inference |
| Q6 | No quick-wins request input | Decided: defer | Keep response field null; no control, local rerank or hidden query parameter |
| Q7 | Evidence-only degradation can have no operational error | Decided: evidence-based degradation; add typed errors for operational failures only | Preserve synthetic examples; usable independent data survives failures; complete-action fixtures still required |
| Q8 | Runner-up portfolios and question impact absent; trade-offs resolved but not shown | Decided in [ADR 0012](../adr/0012-explain-trade-offs.md): add `trade_offs[]`, `ranking.feasible_portfolio_count`, `Question.decision_impact`/`impact_note`. The question fields are required from OpenAPI 0.4.0 ([ADR 0013](../adr/0013-question-decision-impact.md)); `trade_offs[]` and the portfolio count from 0.5.0 | Frontend shows backend trade-offs verbatim, or nothing, and never computes them locally |

Non-contract open questions: the Marcus/Kay shared-engine split is agreed in [ADR 0010](../adr/0010-shared-engine-split.md); Abdu/Sophina confirm the frontend split; Abdu/Sophina choose tooling and screen-reader/browser; Marcus records demo hardware. Pedro triages remaining questions, assigns owners, obtains and records organiser answers, and decides scope/persona escalations with owner input. Source effective dates, Glasgow CTR comparison, provider terms and PE compatible pin/retention remain the backend release gates. See the team PRDs for owners.

## Synthetic Jamie example payloads

These are copied from OpenAPI, not calculated awards. The complete request/200 pair deliberately has unknown totals and no actions because reviewed snapshots/model outputs do not exist. It is the baseline for honest empty/degraded rendering. The £1,400 council-tax amount is illustrative and excludes water/sewerage; it is not verified current band B. Build-time full-action fixtures must be separately reviewed and labelled synthetic; never infer a winning top three from the supplied PE regression numbers.

### Request: labelled offline Jamie

```json
{
  "assessment_date": "2026-10-17",
  "mode": "offline_demo",
  "facts": {
    "council": "GLASGOW_CITY",
    "people": [
      {
        "id": "jamie",
        "age": 24,
        "full_time_student": false,
        "employment_income_annual_pence": 1400000,
        "relationship_to_applicant": "self"
      },
      {
        "id": "child",
        "age": 3,
        "relationship_to_applicant": "child"
      }
    ],
    "rent_annual_pence": 720000,
    "council_tax_annual_pence": 140000
  },
  "consent_hosted_calculation": false
}
```

### HTTP 200: design-only unknown portfolio

```json
{
  "data": {
    "headline": {
      "lower_pence": null,
      "upper_pence": null,
      "value_basis": "unknown"
    },
    "actions": [],
    "sources": [
      {
        "id": "gcc-council-tax",
        "url": "https://www.glasgow.gov.uk/",
        "last_checked_at": null,
        "verification": "unverified_check_before_build",
        "badge": "synthetic"
      }
    ],
    "reconciliations": [],
    "earnings_scenarios": [],
    "omitted_entitlement_ids": [
      "universal-credit",
      "scottish-child-payment",
      "council-tax-reduction",
      "council-tax-relief",
      "broadband-social-tariff",
      "young-persons-free-bus"
    ],
    "rule_pack_version": "design-only",
    "model_version": null,
    "financial_information": [],
    "ranking": {
      "objective": "expected_first_year_incremental_value",
      "calibrated": false,
      "assumptions": [
        "Synthetic Jamie contract illustration; no calculations, reviewed snapshots or probability calibration exist."
      ],
      "sensitivity_note": "No ordered actions until sources and facts are verified. Compare qualification, value and timing scenarios; effort only changes ties/quick-wins filtering.",
      "quick_wins_max_minutes": null
    },
    "council_tax_liability": {
      "baseline_annual_pence": 140000,
      "route": "unknown",
      "residual_before_ctr_annual_pence": null,
      "ctr_annual_pence": null
    },
    "estimate_notice": "Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.",
    "referral_urls": [
      "https://www.cas.org.uk/",
      "https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/"
    ]
  },
  "errors": [],
  "degraded": true,
  "provenance": [
    {
      "id": "gcc-council-tax",
      "url": "https://www.glasgow.gov.uk/",
      "last_checked_at": null,
      "verification": "unverified_check_before_build",
      "badge": "synthetic"
    }
  ],
  "engine_version": null,
  "snapshot_id": null
}
```

### HTTP 200: null provider output, independent data retained

```json
{
  "data": {
    "headline": {
      "lower_pence": null,
      "upper_pence": null,
      "value_basis": "unknown"
    },
    "actions": [],
    "sources": [
      {
        "id": "gcc-council-tax",
        "url": "https://www.glasgow.gov.uk/",
        "last_checked_at": null,
        "verification": "unverified_check_before_build",
        "badge": "synthetic"
      }
    ],
    "reconciliations": [],
    "earnings_scenarios": [],
    "omitted_entitlement_ids": [
      "universal-credit",
      "scottish-child-payment",
      "council-tax-reduction",
      "council-tax-relief",
      "broadband-social-tariff",
      "young-persons-free-bus"
    ],
    "rule_pack_version": "design-only",
    "model_version": null,
    "financial_information": [],
    "ranking": {
      "objective": "expected_first_year_incremental_value",
      "calibrated": false,
      "assumptions": [
        "Synthetic partial-response illustration; independent rules may survive a model failure."
      ],
      "sensitivity_note": "No ordered actions until sources and facts are verified. Compare qualification, value and timing scenarios; effort only changes ties/quick-wins filtering.",
      "quick_wins_max_minutes": null
    },
    "council_tax_liability": {
      "baseline_annual_pence": 140000,
      "route": "unknown",
      "residual_before_ctr_annual_pence": null,
      "ctr_annual_pence": null
    },
    "estimate_notice": "Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.",
    "referral_urls": [
      "https://www.cas.org.uk/",
      "https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/"
    ]
  },
  "errors": [
    {
      "code": "ADAPTER_ERROR",
      "message": "A requested PolicyEngine output was null; model amounts omitted.",
      "details": []
    }
  ],
  "degraded": true,
  "provenance": [
    {
      "id": "gcc-council-tax",
      "url": "https://www.glasgow.gov.uk/",
      "last_checked_at": null,
      "verification": "unverified_check_before_build",
      "badge": "synthetic"
    }
  ],
  "engine_version": null,
  "snapshot_id": null
}
```

### HTTP 503: no usable assessment

```json
{
  "data": null,
  "errors": [
    {
      "code": "UNAVAILABLE",
      "message": "Request could not be completed.",
      "details": []
    }
  ],
  "degraded": true,
  "provenance": [],
  "engine_version": null,
  "snapshot_id": null
}
```

The request and all three responses above are exact embedded OpenAPI examples. `engine_version` and `snapshot_id` stay null when unavailable. The provider-error example does not licence returning an empty plan for every outage: implemented independent reviewed rules must survive when usable.
