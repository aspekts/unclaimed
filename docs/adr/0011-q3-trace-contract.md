# 0011: Q3 — trace contract (no new public trace API)

Status: Accepted, 17 October 2026. Owners: Marcus (orchestration) + Kay (rule/source semantics).

## Context

ADR 0007 left Q3 open: does B2 need a new `trace` field on `AssessmentAction` to expose
per-predicate evaluation results? Frontend (F2) needs to show why an action is ranked and
what evidence is missing.

## Decision

No new `trace` field is added to the public API.

The existing fields on `AssessmentAction` are sufficient for F2:

| Field                      | Frontend use                                      |
| -------------------------- | ------------------------------------------------- |
| `rule_ids[]`               | link to `GET /v1/rules/{id}` for predicate detail |
| `source_ids[]`             | show which evidence sources informed the action   |
| `assumptions[]`            | disclose unverified or self-reported inputs       |
| `prerequisite_ids[]`       | surface dependency graph in plan builder          |
| `exclusive_group`          | show conflict reason (e.g. exemption vs SPD)      |
| `reconciliations[].reason` | display conflict narrative                        |

Internal correctness gates (per-predicate evaluation logs) are not public API and must
never be serialised into API responses. Household values must not appear in log output
(ADR 0003).

## Consequences

- No schema change required in `api/openapi.yaml` for Q3.
- Rule-pack loader exposes predicate evaluation results only to internal orchestration,
  not to response serialisers.
- If F2 later requires richer trace output, a separate ADR must be raised; this decision
  is intentionally narrow.
