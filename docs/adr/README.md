# docs/adr

Accepted architectural decisions for the planned build. Change decisions through a new superseding ADR.

Status: the backend implementation of these decisions is in [`services/`](../../services/README.md), with its datasets in [`data/`](../../data/README.md), and the frontend is in [`apps/web/`](../../apps/web/README.md). Older ADRs' "implementation pending" status lines record their state when accepted.

[ADR 0006](0006-review-correctness-and-scope.md) records the review corrections and refines earlier decisions.

[ADR 0007](0007-hackathon-contract-decisions.md) records Marcus's initial hackathon contract direction and approved local PolicyEngine pin. It narrows the public trace/freshness/quick-wins scope and points to the shared minimum-facts design baseline.

[ADR 0008](0008-python-backend.md) makes Python 3.13 the single backend language and toolchain; the frontend depends only on the OpenAPI contract.

[ADR 0009](0009-b2-orchestration-decisions.md) records the B2 orchestration decisions: one batched PE run, first-year conversion, scenario bounds, slot rules, gate and bill precedence, the Q1 route and generated consumer fixtures.

[ADR 0010](0010-shared-engine-split.md) records the agreed shared-engine split between Marcus and Kay and the hybrid rule pack (hashed JSON data plus reviewed Python predicates).

[ADR 0011](0011-q3-trace-contract.md) records which existing response fields carry the Q3 explanation for the frontend; no public trace API is added.

[ADR 0012](0012-explain-trade-offs.md) keeps the single value objective but makes the engine show its working: runner-up plans with reasons (`trade_offs[]`), the number of portfolios compared, no silent omissions and questions ordered by decision impact.

[ADR 0013](0013-question-decision-impact.md) orders missing questions by structural decision impact (`changes_plan`, `changes_amount`, `completes_evidence`) without additional PolicyEngine calculations, implementing ADR 0012's question ordering; it supersedes ADR 0009 decision 6's unconditional student-question priority.

[ADR 0014](0014-engine-pruned-follow-up-dialogue.md) makes the engine the judge of which follow-up answers still apply: each request replays the dialogue, and `NextQuestion` reports `settled_question_ids` and `stale_question_ids` (OpenAPI 0.6.0), retiring the frontend's clear-and-truncate pruning.
