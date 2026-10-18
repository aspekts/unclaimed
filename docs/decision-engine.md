# Decision engine

Proposed design only. [PRD](PRD.md) fixes Jamie as primary and six core entitlement groups; Alex is a “same engine, different answer” second run.

The initial hackathon direction in [ADR 0007](adr/0007-hackathon-contract-decisions.md) supersedes requirements for a new public evaluated-predicate trace and quick-wins control in this slice. Keep internal gates/reconciliation and the existing public evidence fields. Use the [shared minimum-facts contract](prd/facts-contract.md) as Q5's common design baseline; adopt it in OpenAPI before dependent implementation.

## Evaluation pipeline

1. Validate confirmed facts, units, period, entities and jurisdiction; preserve unknowns.
2. Select dated reviewed rules. Resolve UK → Scotland → Glasgow; disclose unsupported areas.
3. Establish council-tax liability **before CTR**: full exemption first; otherwise count non-disregarded adults (students disregarded), apply any 25% SPD, then expose only the residual bill to CTR. Separate water/sewerage components rather than assuming they follow council-tax rules.
4. Determine student UC/CTR exclusion and exception predicates before the calculation. For a confirmed excluded FT student without exceptions, send **is_uc_eligible:false** and enforce the Scottish CTR exclusion in the decision input plan. Use a metadata-supported eligibility input if available; otherwise omit the CTR request and mark it ineligible before PE runs. Do not invent an upstream CTR variable.
5. Validate the complete mapped PE request against the pinned metadata snapshot: enum values, entity placement, membership, period and variable types. Set region=SCOTLAND and local_authority=GLASGOW_CITY explicitly, and applicable would_claim_* flags. Reject null requested calculation outputs even when status:ok and no upstream errors.
6. Reconcile supported model outputs with reviewed rules, recalculate interactions for each feasible combination, deduct already-received amounts and costs, then select up to three actions.
7. Ask missing eligibility gates before uncertain exclusions; permit edits/reassessment. No confident legal rule means uncertainty/referral, not a fabricated result.

## Interaction model

Each rule declares exclusive_group, prerequisite_ids, award predicates, affected amounts and its bill/benefit base. Validate an acyclic dependency graph. A prerequisite is an actual condition (for example an award plus child/residency tests), not merely an application. UC can enable SCP and some broadband tariffs; provider-specific terms and timing remain mandatory. Warm Home Discount is not an automatic UC edge. Financial products are outside this action graph.

Full exemption and SPD are alternative liability routes in one exclusive group. CTR is a residual reduction, compatible with SPD where eligible, and zero when liability is zero. Compute one combined bill delta, capped at the baseline bill. UC changes can alter CTR and other means-tested amounts: recompute the joint outcome, never add standalone model awards. Do not treat all three council-tax labels as independent savings.

## Value objective and combination enumeration

Money is integer GBP pence. First year means the 12 months after assessment; a calendar-year PE amount is only a labelled proxy until conversion is justified. Account for waiting time, payment dates, purchase/exit costs, already-claimed awards and displaced spend. Unknown grants stay unquantified. Display ongoing obligations and overpayment/downside risks beside value.

For the six groups, enumerate the empty set and **all subsets of at most three application actions**. Expand exemption/SPD alternative routes without creating extra double-counted group value. Reject exclusive conflicts and unsatisfied dependencies; a new prerequisite consumes a slot, an already-satisfied prerequisite does not. For a feasible conditional sequence, model award/timing branches; downstream amounts only occur in branches where its prerequisites succeed. If dependency closure needs more than three slots, do not attribute the later fourth claim's value to this week's portfolio. Recalculate the complete household/bill delta in every branch and sum each incremental amount once.

Objective: maximise expected net first-year portfolio value, **not £ per minute**. Where defensible branch probabilities exist, expected value is the sum of branch probability × portfolio delta, with source/assumption recorded. “Certain/likely/possible” are evidence labels, not numerical probabilities. No measured probability means expected_first_year_value_pence=null: compare explicit low/base/high scenarios, provisionally use the base scenario, and flag uncalibrated ordering. Never silently use 1/0.7/0.3 weights. Unknown-valued awards cannot win a numeric comparison and are signposted separately.

Select the highest-value feasible portfolio. Order its actions topologically; among available actions use marginal first-year value with interactions recalculated. For equal rounded value in pence, prefer stronger evidence, then lower active-effort range, then stable entitlement ID. Effort is an editorial, unvalidated range and only a tie-breaker or optional user-selected **quick-wins filter**; it never divides the value. A quick-wins filter applies to feasible portfolios, so dependencies are not lost. Active effort, waiting time and recurring duties are separate.

The headline describes the **selected portfolio**, with a joint low/high scenario range (not summed independent upper bounds or a statistical confidence interval). Exclude disputed amounts from the lower bound, disclose omissions, and cap bill relief at liability. LISA/Help to Save and unknown discretionary awards are excluded from both headline bounds and the ranked three; display them only in an unranked information section with required contributions, timing and risks.

Sensitivity: recompute ordering under declared value/award/timing scenarios and doubled/halved effort ranges. A 2× effort change must not change value ordering except a value tie or quick-wins filter; show that explicitly. If a qualification or amount assumption changes the winning portfolio, name the assumption and ask the question that resolves it. Example copy: “UC comes first only if your student-parent exception applies; effort estimates do not change the value ordering.” Example trade-off copy: “Single Person Discount can't be combined with the full exemption, which is worth £X more.” These are design examples, not calibrated forecasts.

## Explaining trade-offs and question order

Resolving trade-offs is not enough; the response must show them ([ADR 0012](adr/0012-explain-trade-offs.md)). Retain the scored portfolios from enumeration. For every candidate left out of the selected plan, report exactly one reason:

| Reason | Meaning |
| --- | --- |
| `exclusive_route` | Shares an exclusive group with a selected action, e.g. SPD against full exemption |
| `prerequisite_slot` | Its unsatisfied prerequisite costs a slot worth more elsewhere, or the closure needs more than three slots |
| `lower_value` | The best feasible plan containing it is worth less in the base scenario, including value lost to interactions such as UC reducing CTR |
| `adds_nothing` | Adds £0 in every scenario on top of the plan and no other action needs it, or adds nothing in any feasible plan that contains it |
| `unknown_value` | Its value is unknown and it did not win a slot |

Each item names the selected actions it lost to, the best feasible plan containing it, the non-negative base-scenario difference in pence (null when unknown) and a deterministic template explanation. Every left-out candidate appears in exactly one of `trade_offs[]` or `omitted_entitlement_ids[]`. Financial products never appear. Explanation never changes the selected plan or tie-breaks. Also report how many feasible portfolios were compared. `trade_offs[]` and `ranking.feasible_portfolio_count` are required from OpenAPI 0.5.0.

Questions are ordered by decision impact: `changes_plan` (the plan set or order depends on the answer), then `changes_amount`, then `completes_evidence`, with rule-pack order as the tie-break. Classify without new PE calls in the common path, reusing the unanswered-gate scenario worlds and rule structure; where only a structural approximation is possible, prefer the conservative label and record the method in an ADR. [ADR 0013](adr/0013-question-decision-impact.md) records the structural method and its limits. It supersedes [ADR 0009](adr/0009-b2-orchestration-decisions.md) decision 6's rule that the student exception question is always asked first: student exceptions lead only when they could change the plan, and otherwise fall to their impact tier. A gate on a settled action (excluded, already awarded, or an uncovered council) is not asked. Each request replays the dialogue from no answers in this order; answers and skips the replay no longer reaches are ignored and reported as `stale_question_ids`, and those it used as `settled_question_ids` (required from OpenAPI 0.6.0, [ADR 0014](adr/0014-engine-pruned-follow-up-dialogue.md)).

## Reconciliation and golden cases

Reviewed jurisdiction-specific eligibility/liability rules constrain inputs before model estimates. Preserve the input gate, rule version, raw diagnostic result (if one exists), adjusted result and reason. Never average disagreements. An unresolved rule or malformed provider result is an error/unknown, with disputed money omitted; independent reviewed rules may still produce a degraded plan.

The review's rent-inclusive Alex regression (£6,000 earnings, £5,400 rent, age 20) returns **~£6,163 UC/year**, correcting the earlier £763 account. is_uc_eligible:false alone yields **~£787 CTR**: an input-only UC fix without CTR/liability gates is insufficient. An all-student flat must produce **£0 council-tax liability and £0 CTR**, no additive SPD. A **student lone parent must pass the UC/CTR student-exception gates**, subject to means tests, student income and liable amount; an exempt household still receives no CTR on a zero bill.

region chooses Scotland's CTR scheme; local_authority does not. The supplied Jamie run's £0 CTR is income-driven, not a MAIDSTONE-default bug. Keep the independent Glasgow calculator/adviser comparison as a correctness gate. See [adapter design](policyengine-integration.md) and [golden-test plan](testing-strategy.md).

## Typed answer registry for the draft API

`facts.answers` holds known question IDs with typed values, not arbitrary policy flags. These design IDs let the contract cover catalogue facts without pretending upstream variable names are known. The decision layer maps IDs to rules; the integration layer separately maps confirmed facts to verified PE metadata. Reject duplicate IDs, unknown IDs, wrong types and inconsistent answers with 422. Missing/null means unknown. Validate `choices` at runtime. No free-text document contents are accepted.

| IDs | Value type / units or choices |
| --- | --- |
| student-dependent-child, student-disability-exception, other-student-uc-exception, student-limited-capability-before-course, scp-income-based-jsa-held, scp-claimant-sole-named-benefit | Boolean; incomplete legal exception mapping blocks confident exclusion |
| student-ctr-other-exception | Single choice, optional: one choice per remaining CTR student exception (SSI 2021/249 reg 20(3)(c)-(j)) plus "None of these"; the choice strings are the copy and live in `answers.CTR_OTHER_EXCEPTIONS` and the pack. Any listed exception excepts; "None of these" excludes; unanswered or skipped leaves CTR unknown, never excluded. Asked only while CTR is open for a student with no other exception, or claimed but not yet awarded |
| student-course-start, student-course-end | ISO date string |
| student-funding-annual-pence, household-other-income-annual-pence | Non-negative integer GBP pence |
| non-disregarded-adult-count, caring-hours-weekly | Non-negative integer; adults ≤10; caring hours ≤168 |
| council-tax-liable, all-occupants-full-time-students | Boolean |
| council-tax-band | A–H string; verify jurisdiction mapping |
| rail-eligible-fares-annual-pence, railcard-price-pence, bus-eligible-spend-annual-pence | Non-negative integer GBP pence; self-reported eligible spend; provider price must also be verified |
| railcard-already-held | Boolean |
| lisa-contribution-annual-pence, help-to-save-monthly-pence | Non-negative integer GBP pence; legal limits checked against dated rules |
| lisa-opened-date | ISO date string |
| savings-purpose | first-home, retirement, emergency, other |
| qualifying-benefit-awarded, hc2-already-held, hardship-evidence-available | Boolean; individual award type still required |
| qualifying-benefit-id | Allowlisted entitlement ID, not free text |
| energy-supplier-id, broadband-provider-id | Curated catalogue ID |
| broadband-current-monthly-pence, broadband-exit-cost-pence | Non-negative integer GBP pence |
| university-id, course-id, residency-category | Curated registry IDs; unknown supported |

This registry is intentionally a first-slice design. Full benefit/SAAS residency and exception questionnaires require verified rules before expansion; no unmapped answer implies eligibility. Link partner/child facts through `people` and validate exactly one self, unique IDs and age/relationship consistency. Money ranges must have lower ≤ upper; `complete=true` requires question=null and `complete=false` requires a question. A question carries `id`, `prompt`, `why`, `answer_type`, `choices`, `can_skip` and, from OpenAPI 0.4.0, the required `decision_impact` and `impact_note` ([ADR 0013](adr/0013-question-decision-impact.md)).

Q5's structured award, council-tax, broadband and per-person bus records supersede overlapping registry entries for new intake once adopted in OpenAPI. Do not accept competing sources of truth or invent aliases during implementation. Marcus owns the Q4 question-type schema extension and validation.
