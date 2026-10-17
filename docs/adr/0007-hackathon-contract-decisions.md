# 0007: Hackathon contract decisions and local PolicyEngine pin

Status: Marcus's initial direction, 17 October 2026; contract/runtime implementation pending. Refines ADRs 0002 and 0006 for B0/B1 scope.

## Decisions

- Q1: resolve postcodes through Unclaimed's own API. Define the transport in OpenAPI before frontend wiring; discard transient postcode inputs after resolution. Manual council selection remains the recovery path. The exact endpoint is not selected yet.
- Q2: omit the GOV.UK freshness badge and its implementation from this hackathon slice. Retain evidence/source dates for decision data; do not substitute page freshness for policy validity.
- Q3: no new public evaluated-predicate trace or immutable rule-version lookup interface in this hackathon slice. Keep the existing evidence, assumptions, public rule definitions and reconciliation explanations; internal correctness gates and rule versions remain necessary.
- Q4: extend the question-type schema before validation/consumer changes. Marcus owns this work.
- Q5: use the [shared minimum-facts contract](../prd/facts-contract.md) as the team's design baseline. It requires OpenAPI adoption before wire use; it is not an implicit schema extension.
- Q6: defer the quick-wins control. Keep the existing response field null; no hidden request parameter or frontend reranking.
- Q7: degradation is evidence-based. Missing, unverified, synthetic or conflicting required evidence may produce `degraded=true` with `errors=[]`. Operational failures add redacted typed errors; preserve usable independent results. The flag is not an eligibility state. Fatal failures retain declared status/envelope semantics.
- PE: approve tested local `policyengine-uk==2.135.3` with `policyengine-core==3.33.4`. Capture matching local metadata and pin the resolved dependency set during B1. Hosted metadata is still 2.130.1, so hosted fallback must remain disabled until compatibility and consent requirements are met.

## Evidence and consequences

The local Python 3.13.13 packaging check passed. Network-disabled Jamie 2026 calculations produced UC £10,240.796875, Child Benefit £1,406.5999755859375, SCP £1,466.4000244140625 and CTR £0. These match the supplied rounded model observations, not legal award determinations or comprehensive parity evidence. Cold import plus first calculation was 23.583s; subsequent fresh simulations were 1.787s and 1.450s on an M2 MacBook Air with 8 GB RAM. Preload the local model; the p95 performance gate is not yet demonstrated.

The public API specification captured successfully at 3.38.1 and hosted metadata at 2.130.1. Local package and hosted metadata must not be paired as if compatible. Scratch captures and measurements remain gitignored and uncommitted; reproducible fixture/manifest packaging is B1 work.

These decisions narrow the earlier PRD requirements. Shared-engine ownership remains the proposed Marcus evaluation/ranking/interactions and Kay rules/loading/data-validation split, pending explicit team confirmation. They do not approve unverified rules, remove student gates or complete the B0 persona/sign-off gate. No application implementation is delivered by this decision record.
