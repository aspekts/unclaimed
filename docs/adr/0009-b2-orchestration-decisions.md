# 0009: B2 orchestration, valuation and contract decisions

Status: accepted by Marcus, 17 October 2026 (B2 plan decisions 1–10). Refines ADRs 0005 and 0007 for the B2 slice. The shared-engine split (decision 11) is resolved by [ADR 0010](0010-shared-engine-split.md). Superseded in part by [ADR 0013](0013-question-decision-impact.md): decision 6's question order.

## Decisions

1. **Batched PE runs.** Every take-up and liability scenario becomes a separate household, using suffixed entity IDs. Scenarios are batched only with others that set the same inputs, so an assessment sends at most two requests: UC gated and ungated. The local provider reuses one `CountryTaxBenefitSystem` instead of constructing a fresh `policyengine_uk.Simulation` per request. This reuse is the default only because the opt-in parity test (`tests/test_pe_parity.py`) passes; see the evidence below. `UNCLAIMED_PE_REUSE_SYSTEM=0` restores the fresh-simulation path. Fixtures are always recorded with the fresh `policyengine_uk.Simulation` path.
2. **First-year value.** The model's 2026 annual rate is a labelled proxy for the next 12 months. It is reduced by the rule pack's waiting time before the first payment or bill change: `annual × (52 − weeks) / 52`, floored to the penny. Waits are cumulative through prerequisites, so SCP waits for UC first. No day-weighted 2026/2027 blend in this slice.
3. **Scenario bounds.**
   - Low: unknown facts resolved against the household, plus the longest waits.
   - Base: unknown facts resolved against the household, plus typical waits.
   - High: unknown facts resolved for the household, plus the shortest waits.

   A confirmed-eligible model estimate is never refused in the low bound. Disputed amounts (for example, an excepted student whose student income is unmodelled) count only in the high bound.
4. **Unknown-valued actions** may fill slots left after valued actions. They never displace a valued action and never count in the headline.
5. **Pending prerequisite.** A pending application, or a claimed ID without an award record, uses no slot and is never re-recommended. Actions that depend on it stay `conditional`.
6. **The student "responsible for a child" exception** is asked explicitly (`student-dependent-child`). It is never inferred from `people[]`. *Superseded in part by [ADR 0013](0013-question-decision-impact.md):* it is no longer always the first gate question; questions are ordered by decision impact, with rule-pack order breaking ties. The never-inferred rule stands.
7. **Gross bill precedence.** When the band is known and a band-bill snapshot exists, the snapshot's gross council-tax charge is the baseline. A differing user figure is disclosed as an assumption. Otherwise the user's `council_tax_annual_pence` is used. With neither, bill amounts stay unknown.
8. **Q1 transport.** A separate `POST /v1/councils/resolve` takes the postcode in the body, returns only the council and coverage, and never echoes or logs the postcode.
9. **CTR exclusion** is enforced in the input plan by `would_claim_council_tax_reduction=false` with no CTR output requested. A zero residual liability is treated the same way. `household_net_income` is not used, because it would include CTR.
10. **Consumer fixtures** in `data/fixtures` are generated from the pipeline (`scripts/build_consumer_fixtures.py`), and CI fails if they are stale. The hand-written Jamie full-plan amounts are retired.

Contract: OpenAPI 0.3.0 adds the optional Q5 objects (`benefit_awards`, `council_tax`, `broadband`, `bus_travel`) and the Q4 question types (`integer` with `unit`/`minimum`/`maximum`, `date`, `id`), plus the Q1 route. All additions are optional, so existing requests stay valid.

## Evidence

Measured on 17 October 2026 (M2 MacBook Air, 8 GB) before adoption. PE treats `council_tax` as the liability that CTR reduces: Alex with the UC gate gets CTR of £986.76, £636.76, £86.76 and £0 at bills of £1,400, £1,050, £500 and £0. So exemption and SPD must be applied before the residual is sent. Five Jamie scenarios batched in one simulation gave bit-identical outputs to single runs, at about one construction's cost (1.65 s against 1.5–1.8 s each).

Parity (`tests/test_pe_parity.py`, opt-in, 53 synthetic households, exact equality): the reused system matched a fresh `policyengine_uk.Simulation` on 53/53 households and on every recorded fixture. Batches grouped by input signature also matched on 53/53. A batch that mixes signatures did **not** match (36/53 differ): once any entity sets a formula variable such as `is_uc_eligible`, PE gives every entity that leaves it unset the variable's default, not its formula. Those 36 cases stay as strict xfails documenting the behaviour, and `batch_request` refuses mixed signatures. The reused path skips the UK `Simulation`'s UC health-element rebalancing, structural reforms, labour-supply input move and baseline clone. None of these changes an allowlisted output at this pin, so the parity test must be rerun after any re-pin. Simulations are serialised under a lock because the shared system is mutable.

Timing (`scripts/measure_pe.py`, 30 runs): fresh single household p50 1.76 s / p95 2.33 s (over budget); reused p50 0.055 s; reused batch of 30 × 10-person households (300 people) p95 0.085 s. End to end through `decision.assessment`, 100 synthetic 10-person households took p50 0.057 s, p95 0.071 s and max 0.347 s after a 3.4 s cold warm-up.

## Consequences

Any change to the planner changes the batched request key. The affected recordings must then be re-recorded (`scripts/record_pe_fixtures.py`), and an unrecorded household fails honestly as `ADAPTER_ERROR`. Ranking stays uncalibrated, so `expected_first_year_value_pence` is always null. The stand-in rule pack and source adapters are labelled synthetic, so every B2 assessment is `degraded=true` until Kay's reviewed versions replace them behind `decision/rules/types.py` and `integration/sources/types.py`.
