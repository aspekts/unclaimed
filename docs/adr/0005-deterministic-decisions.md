# 0005: Deterministic decisions, optional LLM assistance

Status: accepted design, 17 October 2026; implementation pending.

## Decision

Use rules and model adapters for eligibility, amounts, ranking and unlocks; LLM only for optional extraction and explanation.

## Context and rationale

Reproducible evidence and a complete non-AI path answer the brief and reduce unsupported claims.

## Consequences and alternatives

Manual facts and templates ship first. User confirms extraction, claim verifier checks explanations, and optional uploads wait for a privacy review.

Alternative: delegate this responsibility directly to the UI or a live external service. Rejected because it weakens separation, auditability or failure isolation. Revisit through a superseding ADR after build evidence.
