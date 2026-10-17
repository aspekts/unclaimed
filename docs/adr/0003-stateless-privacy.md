# 0003: Stateless and no PII storage

Status: accepted design, 17 October 2026; implementation pending.

## Decision

Keep confirmed facts in request memory; no accounts, profile database, body logs or persistent household cache.

## Context and rationale

Financial and household data are sensitive; storage is unnecessary for the hackathon decision.

## Consequences and alternatives

Clients resend facts. Public metadata/geography may be cached. Hosted fallback needs consent and a retention review; stateless calculate does not prove provider logs are absent.

Alternative: delegate this responsibility directly to the UI or a live external service. Rejected because it weakens separation, auditability or failure isolation. Revisit through a superseding ADR after build evidence.
