# 0004: Curated rules over scraping

Status: accepted design, 17 October 2026; implementation pending.

## Decision

Maintain versioned, human-reviewed official-source rule packs and permitted snapshots; no runtime scraping.

## Context and rationale

Glasgow pages present a bot challenge; opaque scraping is fragile and difficult to audit.

## Consequences and alternatives

Updates require human time, effective dates and expiry. Automated change detection is stretch only and, if built, only flags human review; source licensing and organiser collection rules remain gates.

Alternative: delegate this responsibility directly to the UI or a live external service. Rejected because it weakens separation, auditability or failure isolation. Revisit through a superseding ADR after build evidence.
