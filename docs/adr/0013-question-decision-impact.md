# 0013: Order missing questions by decision impact

Status: accepted implementation, 18 October 2026. Implements decision 4 of [ADR 0012](0012-explain-trade-offs.md); supersedes in part [ADR 0009](0009-b2-orchestration-decisions.md) decision 6's unconditional student-question priority.

## Decision

`Question` requires `decision_impact` and a short deterministic `impact_note`. Ask `changes_plan` before `changes_amount` before `completes_evidence`; preserve rule-pack order for ties. Answered and skipped questions, and the complete/null envelope, keep their existing semantics.

Reuse the assessment's pre-calculation context, including candidate eligibility, prerequisite graph and adverse/favourable liability routes. Never calculate PolicyEngine values for question selection. Assessment outcomes and its calculation budget are unchanged.

- An unanswered eligibility gate on an available candidate is structurally `changes_plan`: it can remove that action or prevent a dependent action. This includes Alex's student exceptions even when his all-student home already rules out CTR: UC remains a candidate.
- The liability route is relief's gate, and its bracket says what an answer can change. Either end at no discount (relief may vanish), or at exemption while CTR is an available candidate (zero liability leaves nothing to reduce), is `changes_plan`. A bracket between two discounts with CTR unavailable only sizes relief, so it is `changes_amount`. A route the rule cannot bracket at all is an open gate like any other: `changes_plan`.
- Missing amounts for a passing candidate, student funding on an active disputed action, and an unknown bill are `changes_amount`. When every action they affect is unvalued, for example because the liability route is outside its dates, they only `completes_evidence`.
- A gate on an action already claimed or pending but not awarded, or on a candidate disabled by its rule's dates, only `completes_evidence`: the claimed action's open gate still brackets its modelled amount. When several evaluations name the same question, take the highest supported impact.
- A gate on a settled action is not asked at all: excluded by another known condition, already awarded, or outside the covered council. No answer can change it. An uncovered council (every core entitlement omitted) asks nothing, including student funding and the band. (Amended 18 October 2026, product decision Q1. A claimed but not awarded UC or CTR is still asked, following Kay's review of the CTR student-exception sign-off, #42.)

Contract: OpenAPI 0.4.0 adds both fields to `Question` as required. Requests are unchanged, but this is a breaking response change for any consumer that validates `Question` strictly, so the minor version is bumped (0.3.0 was additive).

## Exactness and limits

The context's candidate membership, gate status and liability brackets are exact outputs of the existing dated rules. The impact labels are a **structural approximation**, not an exact comparison of selected portfolios for each individual answer. An open candidate gate supplies a concrete route to a plan change, but other unanswered facts, zero awards or stronger competing actions can leave the final three unchanged. Notes therefore say “could”, never promise a reorder.

The existing assessment worlds and sensitivity comparison resolve several gates together and also vary waits. They cannot attribute a reorder to one question. The questions endpoint has no model outcomes, and offline fixtures reject unrecorded households. We therefore do not invoke assessment sensitivity or invent counterfactual amounts. An amount refinement might in fact reorder the plan; without calculated evidence it keeps the conservative `changes_amount` label. Unknown future rule effects without a candidate gate or differing route do not justify `changes_plan`.

No additional PE calls or portfolio enumeration enter this route. Its extra work is a scan of the six core evaluations and a stable sort of the question list, within the existing 5 s request deadline and 2 s local calculation budget. A focused HTTP timing script records latency with PE forbidden.

## Alternatives

Running an assessment for every possible answer could establish exact changes, but would require unrecorded offline calculations, multiply latency and conflate several open gates. A hand-maintained priority list would preserve today's irrelevant-question problem and drift from the rules.
