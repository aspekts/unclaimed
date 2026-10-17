# 0011: Q3 — trace contract (no new public trace API)

Status: Accepted, 17 October 2026. Owners: Marcus (orchestration) + Kay (rule/source semantics). Records how the frontend meets Q3 under [ADR 0007](0007-hackathon-contract-decisions.md); adds no new decision beyond it.

## Context

ADR 0007 Q3 decided against a new public evaluated-predicate trace or rule-version lookup
for the hackathon slice. Frontend (F2) still needs to show why an action is ranked and what
evidence is missing, so this ADR records which existing fields carry that.

## Decision

No new `trace` field is added to the public API (OpenAPI 0.3.0 is unchanged).

These existing fields are sufficient for F2:

| Field (OpenAPI schema)                     | Frontend use                                         |
| ------------------------------------------ | ---------------------------------------------------- |
| `Action.rule_ids[]`                        | link to `GET /v1/rules/{id}` for the rule definition |
| `Action.source_ids[]`                      | show which evidence sources informed the action      |
| `Action.assumptions[]`                     | disclose unverified, self-reported or unknown inputs |
| `Action.prerequisite_ids[]`                | show the dependency order in the plan                |
| `Action.exclusive_group`                   | explain alternative routes (e.g. exemption vs SPD)   |
| `Action.eligibility`, `Action.likelihood`  | show how settled the conclusion is                   |
| `Assessment.reconciliations[].reason`      | explain a gate that overrode or withheld a model value |
| `Assessment.ranking.sensitivity_note`      | name the unanswered question that could change the plan |

Internal correctness gates (per-predicate evaluation logs) are not public API and must
never be serialised into API responses. Household values must not appear in log output
(ADR 0003).

## Consequences

- No schema change required in `api/openapi.yaml` for Q3.
- Predicate results (`Evaluation` in `decision/rules/types.py`) are consumed only by
  internal orchestration (`decision/assessment.py`); their fixed `reason` text may surface
  through `assumptions[]` and `reconciliations[].reason`, never as a per-predicate log.
- If F2 later requires richer trace output, a separate ADR must be raised; this decision
  is intentionally narrow.
