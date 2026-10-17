# PolicyEngine adapter

Baseline: supplied live checks, 17 October 2026. Not independently repeated here. Runtime API https://api.policyengine.org; specification reports 3.38.1 and model metadata 2.130.1. PyPI policyengine-uk was 2.135.1: do not assume parity. Local package integration method, packaging and licence are **Unverified — check before build**. Pin only after parity/licence review.

| Endpoint | Purpose | Observed / limitation |
| --- | --- | --- |
| GET /specification | Build-time contract | 21 endpoints; no authentication defined in supplied spec, not an uptime or unlimited-use promise |
| GET /uk/metadata | Build-time variable/parameter snapshot | 1,163 variables, 2,306 parameters with dated values and enums |
| POST /uk/calculate | Runtime stateless calculation | Nested household entities, year-keyed values, null asks model to calculate; no storage endpoint used |
| GET /liveness-check | Provider health | Present/tested in context; exact body not supplied |
| GET /readiness-check | Provider readiness | Present/tested in context; exact body not supplied |
| POST /uk/calculate-full | Development inspection only | Avoid returning large/debug outputs to clients |

Never call /uk/household or other storage, report, economy or policy endpoints. No upstream response schema is invented here: capture fixtures and validate against /specification before adapter implementation. Own API envelopes are separate from upstream shapes.

## Request shape and gotchas

Observed wrapper: `{"household":{"people":{},"benunits":{},"households":{},"axes":[]}}`. Entity bodies use variable values keyed by year, e.g. `"employment_income":{"2026":14000}` and `"universal_credit":{"2026":null}`. This is a shape illustration, **not a complete executable household request**: membership fields, output entity placement and every required variable must be taken from captured metadata/specification before build.

Always set household local_authority to GLASGOW_CITY: default observed was MAIDSTONE. Set benunit would_claim_uc, would_claim_child_benefit and would_claim_council_tax_reduction, and person would_claim_scp, to true to calculate full potential take-up. Explicitly model Scotland, relationships and periods using verified metadata, not UI labels. Correct entity is mandatory: upstream structured errors observed have status, message and errors entries with type, name, path, message, expected_entity_plural and actual_entity_plural. Exact success wrappers and axes syntax were not recorded in the handoff: **Unverified — check before build**; do not infer them.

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

Student fixture: age 20, current_education=TERTIARY, £6k earnings → UC £763/year and CTR £734/year. Full-time UC exclusion is not captured by that input alone. Own exception-aware rules take precedence only when verified; unresolved disagreement remains unknown, with both estimates shown in the trace and disputed money excluded from the headline lower bound. See [decision engine](decision-engine.md).

Normalised adapter result must carry model version, source ID, effective period, scalar/series outputs, warnings and degraded state. For local/hosted disagreement never silently switch models: report mismatch and use partial assessment. Consent, timeouts and fallbacks follow [architecture](architecture.md).
