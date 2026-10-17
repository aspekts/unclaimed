# Architecture

Design status: three logical layers in one deployable demo initially; no application is implemented. This follows the suggested layout unchanged ([ADR 0001](adr/0001-three-layer-architecture.md)).

```mermaid
flowchart TD
  U[User] --> W[Experience: apps/web]
  W -->|Own OpenAPI contract| D[Decision: services/decision]
  D --> R[Versioned rules and combination ranking]
  D --> I[Integration: services/integration]
  I --> P[Local pinned PolicyEngine]
  I -. permissioned fallback .-> H[Hosted PolicyEngine]
  I --> S[Band bills, Ofcom offers and curated rules]
  I --> G[Cached postcode geography]
  D -->|Envelope, evidence, degraded state| W
```

```mermaid
sequenceDiagram
  participant UI as Experience
  participant D as Decision
  participant I as Integration
  UI->>D: POST assessment with confirmed facts
  D->>I: Resolve jurisdiction and fetch bill/rule/offer evidence
  I-->>D: Dated independent data
  D->>D: Student gates and exemption/SPD before CTR
  D->>I: Calculate with validated metadata inputs
  I-->>D: Normalised results, versions and source status
  D->>D: Reconcile and enumerate feasible up-to-three portfolios
  D-->>UI: Range, up to three actions, trace and next questions
  UI->>D: POST next-question request with current facts
  D-->>UI: Highest-value question or complete
```

## Boundaries and data flow

UI holds transient form state, presents editable facts and accessible textual alternatives. Decision owns validation, jurisdiction (UK → Scotland → Glasgow City), rule evaluation, conflicts, value normalisation and combination enumeration. Integration translates annual GBP/entity facts to provider formats, validates every request against pinned metadata enums/entities, rejects null requested outputs and never decides priorities. Decision supplies student eligibility gates and exemption/SPD-adjusted liability before calculation. Both region=SCOTLAND and local_authority=GLASGOW_CITY are explicit; region selects the Scottish CTR scheme. Provider errors are mapped into the own API envelope, never leaked raw. No UI calls to third parties.

Every response uses {data, errors[], degraded, provenance[], engine_version, snapshot_id}, including failures. A source manifest and rule pack version travel through every result. PE is the calculation provider; postcode jurisdiction, band bills, Ofcom offers and the curated rules dataset are independent decision-data sources. GOV.UK Content API is a freshness badge only. Profile inputs live only in request memory; repeated calls resend facts. Cache public metadata and geography only. Hosted fallback transmits sensitive financial facts: require explicit consent, omit direct identifiers and offer local/offline continuation. A stateless upstream calculation is not proof of upstream log deletion.

## Trade-offs

| Choice | Benefit | Cost / control |
| --- | --- | --- |
| Modular monolith, logical layers | Fast integrated demo, clear boundaries | Import boundary review; split deployment only when justified |
| Local PolicyEngine, hosted alternative | Avoid routine network dependence | AGPL-3.0 obligations, packaging and parity tests; no silent version mixing |
| Versioned curated rules | Auditable, no bot bypass | Human update burden; expiry blocks numeric claims |
| Stateless requests | Minimal retained data | Repeat payloads; memory reset and no request logging |
| Deterministic decisions | Reproducible evidence | More explicit rules and exception handling |

## Resilience design targets

Total assessment deadline 5s; local calculation budget 2s; hosted attempt 1.5s only if budget remains. At most one retry for transient idempotent calculations, exponential backoff with jitter, honour Retry-After; do not retry validation errors. Optional stretch circuit breaker: open after five consecutive transient failures, half-open after 30s. Bound payload to 64 KiB, household to 10 people and earnings axes to 7 points. Advanced circuit breaking/token-bucket limiting are optional hardening after the six-group core path. **Request coalescing, automated change detection and document upload are stretch goals**; any future coalescing uses transient keys and never persists household hashes.

Public data uses stale-while-revalidate; effective-date expiry always wins over cache freshness. Missing financial inputs are unknown, never zero. On failure retain independent verified rules, label omitted estimates and set degraded=true. Offline mode uses bundled public rules and explicitly synthetic persona fixtures; it must not present a fixture as a live calculation for arbitrary user facts.
