# 0012: Explain trade-offs, not just resolve them

Status: Proposed, 18 October 2026; accepted on merge after teammate review. Owners: Marcus (decision/API) with Kay (rule semantics), Abdu and Sophina (presentation), Pedro (pitch and user testing). Extends [ADR 0011](0011-q3-trace-contract.md); supersedes its statement that OpenAPI needs no change for the explanation story.

## Context

The brief asks for an app that will "reconcile information, explain trade-offs and make the next action clearer", with "a clear recommendation supported by evidence, trade-offs". Its example decisions all name the dimensions being traded (risk, cost and interests; time, cost, accessibility and carbon), so judges will look for trade-offs they can see.

Unclaimed has one objective: expected first-year incremental value. Its trade-offs are structural rather than preferences: exclusive council-tax routes, prerequisites that consume one of three slots, interactions such as UC changing CTR, net value after costs and already-received awards, and timing. The engine resolves all of them by scoring every feasible portfolio (`services/decision/portfolio.py`), but it discards the runners-up. The response says what to do, not what it beat or why. That leaves the trade-offs resolved but invisible.

Two related gaps undermine the same story:

- `POST /v1/questions/next` asks in rule-pack order, not the order that most affects the plan, so the "answer one question → plan reorders" moment depends on luck.
- An unknown-valued candidate that loses a slot is left out silently, contradicting "we tell you what we left out".

## Decision

1. **Keep the single value objective and no user weighting control.** For entitlements the trade-offs are facts, not tastes; asking Jamie to weigh them pushes the hard part back onto the user. Quick-wins stays deferred ([ADR 0007](0007-hackathon-contract-decisions.md) Q6). Effort remains a tie-breaker, never a denominator.
2. **Show the working.** Add `Assessment.trade_offs[]`: each candidate left out of the plan, with a reason (`exclusive_route`, `prerequisite_slot`, `lower_value`, `adds_nothing`, `unknown_value`), the selected actions it lost to, the best feasible plan containing it, the base-scenario difference in pence and a deterministic template explanation. Add `Assessment.ranking.feasible_portfolio_count`. Explanation only: the winning plan is unchanged.
3. **Disclose every omission.** Every candidate outside the plan appears in exactly one of `trade_offs[]` or `omitted_entitlement_ids[]`.
4. **Ask the question that matters most.** Add `Question.decision_impact` (`changes_plan`, `changes_amount`, `completes_evidence`) and `Question.impact_note`; return the highest-impact missing question, with rule-pack order as the tie-break. The classification method and its limits are recorded in a follow-up ADR with the implementation.
5. **Why three.** Three is a deliberate product constraint, not an engine limit: a working single parent's realistic capacity for new claims in a week, and a limit that forces prioritisation instead of a list. This rationale is a design assumption until Pedro's proxy sessions test it.

Contract: OpenAPI 0.5.0 adds `Assessment.trade_offs[]` and `ranking.feasible_portfolio_count` as required, and `TradeOff` bounds its lists (`uniqueItems`; `best_plan_with_it` at most three). Requests are unchanged, but `Assessment` and `ranking` reject unknown properties, so this is a breaking response change for any consumer that validates them strictly and the minor version is bumped, as for 0.4.0 ([ADR 0013](0013-question-decision-impact.md)).

## Consequences

- OpenAPI, invariants, consumer fixtures and golden tests change. Backend work is split across `feat/trade-off-explanations` (items 2–3) and `feat/decision-impact-questions` (item 4).
- The frontend adds a "Why not …?" line per relevant action or a "What we compared" panel, and an impact note under each question. Copy stays estimates-only and comes from backend templates; the frontend never computes a trade-off itself.
- The pitch claim becomes: "We compare every feasible combination, pick the best, and show what it beat and why." Do not make that claim until item 2 is merged.
- No AI is involved in any explanation; templates are deterministic and testable.

Alternative: user-weighted priorities (for example value versus effort sliders). Rejected because it reintroduces £-per-minute ranking, invites local reranking and moves factual trade-offs onto the user. Revisit only if user testing shows people need a control rather than an explanation.
