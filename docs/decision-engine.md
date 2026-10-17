# Decision engine

All algorithms here are proposed design, not implemented or empirically calibrated.

## Evaluation pipeline

1. Validate types, units, period and entity membership; reject impossible ages, negative monetary inputs where prohibited and inconsistent household relationships.
2. Resolve Glasgow City explicitly; outside Glasgow retain UK/Scottish coverage only where supported and disclose missing local coverage.
3. Select rules effective on assessment date. Evaluate each as eligible, ineligible, conditional or unknown; retain input predicates and source references.
4. Obtain model estimates through the adapter; reconcile with own rules before totals or ranking.
5. Normalise amounts, remove already-claimed incremental value and apply exclusions/interactions.
6. Build an acyclic conditional unlock graph and greedily select up to three marginal actions; show dependencies before downstream applications.
7. Ask the next high-value missing question and permit recalculation.

## Values and ranking

Money is integer GBP pence; effort is active application minutes (minimum 1), separate from elapsed processing days. First-year means the next 12 months from assessment; model calendar-year values are provisional proxies unless period conversion is justified. Recurring benefits, one-off grants, bill reductions and conditional savings bonuses retain separate value_basis labels. Missing amounts remain null; never rank an unknown grant as £0 or as a made-up award.

Base score = incremental expected first-year value / effort minutes. Expected value = lower/upper value × likelihood weight; proposed weights certain=1, likely=0.7, possible=0.3 are editorial scenario assumptions, not measured award probabilities. Show unweighted range and category alongside the score. Eligibility uncertainty is distinct from source quality and amount uncertainty.

Unlock-adjusted score = (own expected value + marginal reachable downstream expected value) / (own effort + additional downstream effort). Count each reachable benefit once, discount by conditional path likelihood, and recompute marginal gain after each selection. Mutually exclusive council tax routes and benefit interactions require joint recalculation; totals are portfolio deltas, not a sum of isolated awards. Ties: stronger evidence, lower effort, stable entitlement ID. Prevent cycles at rule-pack validation. Permit user sorting by cash value or effort and show how ranking changes.

Illustrative synthetic calculation: £120 first-year net saving × 0.7 / 10 minutes = £8.40 expected per minute. These numbers are not a real scheme estimate. A railcard's net saving subtracts purchase cost and uses eligible fares, restrictions and actual travel; break-even = price / eligible discount fraction. Lifetime ISA bonus requires affordable contributions and must not be treated as spendable cash; Help to Save bonuses paid beyond year one are excluded from first-year cash totals and shown separately.

## Unlock graph

```mermaid
flowchart LR
  UC[UC award and qualifying circumstances] --> HS[Help to Save: check current rules]
  UC --> BB[Provider-specific broadband tariff]
  UC --> HC[HC2: assess qualifying route]
  UC --> SCP[Scottish Child Payment: child and other conditions]
```

Every edge needs its own dated predicate. UC alone is never a guarantee. All edge rules above are **Unverified — check before build**. Energy eligibility is scheme/supplier-specific, not a universal UC unlock.

## Adaptive questions

For each unknown fact, simulate plausible answers and estimate the change in the top-three portfolio's expected value; divide expected improvement by answering effort. Prefer the highest score, with necessary safety/eligibility gates first. Use declared scenario weights, not invented population probabilities. Stop when no plausible answer changes the top three materially (proposed threshold £10/year), or user skips. Expose “why we ask”, allow all facts to be edited and retain unknown results if skipped. Ask student exceptions before applying any blanket UC exclusion.

## Reconciliation

Do not average disagreeing sources. Precedence: verified jurisdiction-specific legal rule and explicit exception predicates → model estimate within supported scope → unknown. Preserve raw model result, adjusted result, reason, rule version and both source dates in the trace. If a rule is not verified, show conflict as uncertain and exclude disputed value from the headline lower bound.

Context regression: a 20-year-old tertiary student with £6,000 earnings produced model UC £763/year and CTR £734/year. Tertiary education alone does not establish full-time exclusion or its exceptions. Ask full-time status, dependent children, disability-related exceptions and other qualifying circumstances; the complete exception list is **Unverified — check before build**. For a verified excluded case suppress UC before computing UC-dependent unlocks. Do not blanket-suppress every student's UC or CTR. Glasgow CTR £0 for Jamie despite supported scheme is a separate unresolved calculator comparison.

Headline lower bound includes supported non-overlapping values only; upper bound adds explicitly conditional quantified values, never unknown amounts. Exclude disputed values and explain the omission. Savings bonuses and future awards have separate subtotals. Range is a scenario range, not a statistical confidence interval.

## Typed answer registry for the draft API

`facts.answers` holds known question IDs with typed values, not arbitrary policy flags. These design IDs let the contract cover catalogue facts without pretending upstream variable names are known. The decision layer maps IDs to rules; the integration layer separately maps confirmed facts to verified PE metadata. Reject duplicate IDs, unknown IDs, wrong types and inconsistent answers with 422. Missing/null means unknown. Validate `choices` at runtime. No free-text document contents are accepted.

| IDs | Value type / units or choices |
| --- | --- |
| student-dependent-child, student-disability-exception, other-student-uc-exception | Boolean; incomplete legal exception mapping blocks confident exclusion |
| student-course-start, student-course-end | ISO date string |
| student-funding-annual-pence, household-other-income-annual-pence | Non-negative integer GBP pence |
| non-disregarded-adult-count, caring-hours-weekly | Non-negative integer; adults ≤10; caring hours ≤168 |
| council-tax-liable, all-occupants-full-time-students | Boolean |
| council-tax-band | A–H string; verify jurisdiction mapping |
| rail-eligible-fares-annual-pence, railcard-price-pence | Non-negative integer GBP pence; provider price must also be verified |
| railcard-already-held | Boolean |
| lisa-contribution-annual-pence, help-to-save-monthly-pence | Non-negative integer GBP pence; legal limits checked against dated rules |
| lisa-opened-date | ISO date string |
| savings-purpose | first-home, retirement, emergency, other |
| qualifying-benefit-awarded, hc2-already-held, hardship-evidence-available | Boolean; individual award type still required |
| qualifying-benefit-id | Allowlisted entitlement ID, not free text |
| energy-supplier-id, broadband-provider-id | Curated catalogue ID |
| broadband-current-monthly-pence, broadband-exit-cost-pence | Non-negative integer GBP pence |
| university-id, course-id, residency-category | Curated registry IDs; unknown supported |

This registry is intentionally a first-slice design. Full benefit/SAAS residency and exception questionnaires require verified rules before expansion; no unmapped answer implies eligibility. Link partner/child facts through `people` and validate exactly one self, unique IDs and age/relationship consistency. Money ranges must have lower ≤ upper; `complete=true` requires question=null and `complete=false` requires a question.
