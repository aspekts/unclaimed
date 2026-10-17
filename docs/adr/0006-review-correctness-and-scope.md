# 0006: Review corrections, interaction ranking and six-group scope

Status: accepted revised design, 17 October 2026; implementation pending. Refines [0002](0002-policyengine-adapter.md), [0004](0004-curated-rules.md) and [0005](0005-deterministic-decisions.md); preserves three layers and stateless privacy.

## Decision

Jamie is the named primary user; Alex is a “same engine, different answer” second run. Limit core to UC, SCP, CTR, council-tax exemption/SPD, broadband tariffs and free bus travel. Move uploads, automated change detection and request coalescing to stretch.

Use reviewed student eligibility as PE inputs; apply exemption/SPD before CTR; validate every PE request against pinned metadata and reject null outputs. Set region and local_authority; region selects the Scottish CTR scheme. No post-hoc UC-only suppression.

Replace greedy £/minute ranking with exhaustive feasible combinations of up to three actions ranked by expected incremental first-year value and transparent scenarios. Effort only breaks ties or supports a quick-wins filter. Model exclusive routes, residual liability and award dependencies explicitly. Keep financial products unranked and outside the headline. Every result is an estimate with referral routes.

Use one API envelope: {data, errors[], degraded, provenance[], engine_version, snapshot_id}. Independent decision-data sources are geography, band bills, Ofcom offers and curated official rules; PE is a separate calculation provider. GOV.UK Content API is a freshness badge only.

## Consequences and alternatives

Fewer features leave time for six end-to-end cases and the Jamie demo. More explicit interactions and provenance require human review. Unknown probabilities remain uncalibrated, not invented from labels. Reject the old greedy ratio: guessed effort dominates value and can double-count relief/unlocks. No implementation or passing software is claimed. See [PRD](../PRD.md), [engine](../decision-engine.md) and [tests](../testing-strategy.md).
