# 0001: Three separated layers

Status: accepted design, 17 October 2026; implementation pending.

## Decision

Keep apps/web, services/decision and services/integration as separate logical modules in one initial deployable.

## Context and rationale

The extended brief explicitly requires these boundaries; the suggested directory layout already makes them reviewable.

## Consequences and alternatives

No layout deviation. UI cannot import provider adapters; integration cannot rank. Modular deployment is quicker but boundaries need review.

Alternative: delegate this responsibility directly to the UI or a live external service. Rejected because it weakens separation, auditability or failure isolation. Revisit through a superseding ADR after build evidence.
