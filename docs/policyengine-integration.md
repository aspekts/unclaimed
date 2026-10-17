# PolicyEngine adapter

Current kickoff direction: Marcus approved local `policyengine-uk==2.135.3` / `policyengine-core==3.33.4` after a Python 3.13.13 packaging and network-disabled Jamie smoke test. See [ADR 0007](adr/0007-hackathon-contract-decisions.md) for measured results and scope. The captured hosted API remains 3.38.1 and metadata model 2.130.1; do not pair that metadata with the local model or enable hosted fallback until compatibility is established. Matching local metadata/dependency pinning remains B1 work. The paragraph below preserves the earlier supplied observations.

B1 evidence, 17 October 2026: the adapter lives in [`services/integration/policyengine`](../services/README.md#policyengine-adapter), with the pinned snapshot, synthetic fixtures and hashed manifest in [`data/policyengine`](../data/policyengine/README.md). The resolved dependency set is locked in `services/uv.lock` as an optional extra, so CI never installs the model. Findings:

- Interface compatibility, not calculation parity: all 20 allowlisted variables have identical entity, type, period and enum values in hosted metadata 2.130.1 and local 2.135.3. Across the whole model, 24 variables exist only locally and 6 only in hosted metadata. Hosted fallback stays disabled.
- The pinned model has **no CTR eligibility input**, and `would_claim_council_tax_reduction` is formula-derived. CTR student exclusion must therefore be enforced in the input plan, as specified above.
- Through the adapter, the local model reproduces Jamie exactly and Alex's spurious ~£6,163 UC. With only `is_uc_eligible:false`, Alex still receives CTR of £986.76. That uses the illustrative £1,400 band-B bill; the supplied ~£787 came from an unrecorded bill.
- `policyengine_uk.Simulation` construction costs ~1.5s per household, against 0.12s for the calculation itself. Reusing one `CountryTaxBenefitSystem` through `policyengine_core` gave identical outputs for all three fixtures in ~0.04s. That is a B2 candidate, but needs broader parity evidence before adoption.

Baseline: supplied live checks, 17 October 2026. Not independently repeated here. Runtime API https://api.policyengine.org; specification reports 3.38.1 and model metadata 2.130.1. PyPI policyengine-uk was 2.135.1: do not assume parity. Both policyengine-uk and policyengine-api are **AGPL-3.0** (verified in the supplied review). Meet source/distribution obligations; local invocation, packaging and parity remain build gates. Pin package and metadata together.

| Endpoint | Purpose | Observed / limitation |
| --- | --- | --- |
| GET /specification | Build-time contract | 21 operations across 19 paths; no authentication defined in supplied spec, not an uptime or unlimited-use promise |
| GET /uk/metadata | Build-time variable/parameter snapshot | 1,163 variables, 2,306 parameters with dated values and enums |
| POST /uk/calculate | Runtime stateless calculation | Nested household entities, year-keyed values, null asks model to calculate; no storage endpoint used |
| GET /liveness-check | Provider health | Present/tested in context; exact body not supplied |
| GET /readiness-check | Provider readiness | Present/tested in context; exact body not supplied |
| POST /uk/calculate-full | Development inspection only | Avoid returning large/debug outputs to clients |

Never call /uk/household or other storage, report, economy or policy endpoints. No upstream response schema is invented here: capture fixtures and validate against /specification before adapter implementation. Own API envelopes are separate from upstream shapes.

## Request shape and gotchas

Observed wrapper: `{"household":{"people":{},"benunits":{},"households":{},"axes":[]}}`. Entity bodies use variable values keyed by year, e.g. `"employment_income":{"2026":14000}` and `"universal_credit":{"2026":null}`. This is a shape illustration, **not a complete executable household request**: membership fields, output entity placement and every required variable must be taken from captured metadata/specification before build.

Always set **region=SCOTLAND** and **local_authority=GLASGOW_CITY**, using the enum/entity mappings in the pinned metadata. region selects Scotland's CTR scheme; local_authority identifies the council and avoids the MAIDSTONE default, but is not the scheme selector. Set applicable benunit would_claim_uc, would_claim_child_benefit and would_claim_council_tax_reduction, and person would_claim_scp, to true for potential take-up only after legal eligibility gates. Do not use a claim flag to bypass an exclusion.

**Validate every request before dispatch** against that metadata snapshot: variable existence, enum values, types, periods, entity placement and entity membership/references. Invalid region=ENGLAND was observed to return status:ok with null outputs and no error. Reject invalid enums locally; validate response shape, numeric/scalar/series types and series lengths; **any null requested calculation output is an adapter error**, never zero or a successful estimate. A request's null output placeholder is valid; a response's null calculated value is not. Map failures to errors[] with degraded=true if independent results survive, or 503 when none do.

Upstream structured entity errors contain status, message and errors entries with type, name, path, message, expected_entity_plural and actual_entity_plural. Redact/normalise before exposing our contract. Capture complete success wrappers and exact axes syntax before implementation; no runnable upstream request is supplied here.

Before PE runs, evaluate full-time-student exceptions and council-tax liability. A confirmed excluded student maps to **is_uc_eligible:false**, plus an explicit CTR exclusion gate. Only use an upstream CTR eligibility variable if present in captured metadata; otherwise omit that output request and enforce exclusion in the input plan. Apply all-student exemption or SPD before passing residual liability to CTR. PE has **no student exemption or SPD variables**. A student lone parent can pass UC/CTR gates, subject to remaining rules and liability.

Axes varying employment_income from 0 to £30,000 over seven points returned arrays in one call. Normalise all points to the same household, year and currency; reapply own-rule reconciliation at every point. Observed net income example £24.9k at £10k earnings → £31.7k at £30k is a supplied model observation, not advice or an acceptance oracle.

## Coverage map

| Coverage | Programmes | Adapter action |
| --- | --- | --- |
| Modelled in supplied metadata | UC, Child Benefit, Scottish Child Payment, Carer Support Payment, Housing Benefit, Tax-Free Childcare, Marriage Allowance, Scottish funded early learning, Scottish CTR | Validate each mapping and jurisdiction before enabling |
| Partial | Lifetime ISA balance/withdrawal parameters, no bonus calculation | Own verified bonus rule required |
| Absent | Student council-tax exemption, 25% discount, railcards, Help to Save, HC2, Warm Home Discount, broadband tariffs, SAAS/hardship, Best Start Grants/Foods, Adult Disability Payment | Own curated rules or explicit unsupported status |
| Wrong scope | Student finance modelled for England | Disable for Scottish student support |

## Regression observations and reconciliation

Jamie fixture: age 24, £14k employment earnings, child 3, Glasgow, annual rent £7,200, council tax £1,400 band B, claim flags true → UC £10,241/year, Child Benefit £1,407/year, Scottish Child Payment £1,466/year, CTR £0 despite scheme_supported=true. These are **unverified model estimates**; compare CTR with Glasgow's calculator before build.

Student rent-inclusive fixture: age 20, current_education=TERTIARY, £6k earnings and £5,400 rent → **~£6,163 UC/year**, correcting the earlier £763 figure. Setting is_uc_eligible:false alone moves the output to **~£787 CTR**. Full-time students are generally excluded from Scottish CTR too. This requires the pre-calculation UC/CTR eligibility gates and exemption-first liability pipeline, not post-hoc UC suppression. Student exception mapping must be independently tested. See [decision engine](decision-engine.md).

The review reproduced Jamie's amounts. Jamie's £0 CTR is income-driven in that run, not caused by MAIDSTONE. Independent residual-liability validation against Glasgow remains pending. The supplied run's £1,400 illustrative bill is not a current band-B official bill.

Normalised adapter result must carry model version, source ID, effective period, scalar/series outputs, warnings and degraded state. For local/hosted disagreement never silently switch models: report mismatch and use partial assessment. Consent, timeouts and fallbacks follow [architecture](architecture.md).
