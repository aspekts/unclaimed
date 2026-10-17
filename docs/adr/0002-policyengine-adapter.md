# 0002: PolicyEngine through a calculation adapter

Status: accepted design, 17 October 2026; implementation pending.

## Decision

Prefer pinned local policyengine-uk; use hosted calculate only as an explicit consented fallback with compatible versions.

## Context and rationale

Core assessment should not depend on a network call; an adapter isolates model and entity details.

## Consequences and alternatives

Both upstream repositories are AGPL-3.0 (review-verified); meet source/distribution obligations. Packaging and parity remain Unverified — check before build. If blocked, use labelled fixtures for demo and partial verified rules; never silently treat fixture output as a real calculation.

Alternative: delegate this responsibility directly to the UI or a live external service. Rejected because it weakens separation, auditability or failure isolation. Revisit through a superseding ADR after build evidence.
