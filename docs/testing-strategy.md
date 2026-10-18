# Testing strategy

Status: acceptance plan, partly implemented. `services/tests/` holds offline backend tests, run in CI by [`services.yml`](../.github/workflows/services.yml) with `ruff check`, `ruff format --check` and `pytest` on recorded synthetic fixtures. Opt-in local PolicyEngine parity tests (`-m policyengine`) are not run in CI. [`web.yml`](../.github/workflows/web.yml) runs the frontend's lint, type checks, unit and contract tests (`apps/web/lib/*.test.ts`) and build, and [`secret-scan.yml`](../.github/workflows/secret-scan.yml) runs gitleaks over all history. One performance run of `scripts/measure_api.py` is recorded in [services/README.md](../services/README.md#privacy-and-performance-checks), not yet confirmed as the demo laptop. There are no automated accessibility or browser end-to-end tests and no usability sessions yet, and the build gate below is unmet. Documentation checks do not fulfil the brief's software test requirements.

| Level | Cases | Pass condition / owner |
| --- | --- | --- |
| Core unit | Rule boundaries, unknown versus zero, dates, geography, student exceptions, mutual exclusions, annualisation, first-year bonus timing | Deterministic expected fixtures; Kay rule/data cases, Marcus evaluation/interactions; mutual review |
| Ranking unit | Exhaustive subsets versus greedy counterexample, value/scenario sensitivity, effort-only ties/quick-wins, graph cycles, duplicate unlocks, already-claimed amounts | Stable top three and no double counting; Marcus, Kay reviews (suggested shared-engine split; confirm at kickoff) |
| Adapter contract | Metadata entity/enum validation, region=SCOTLAND + GLASGOW_CITY, claim flags, status:ok/null-output failure, scalar/axis output, version mismatch | Recorded responses normalise to typed results; Marcus PE, Kay non-PE adapters |
| API contract | Every success/error envelope, unknown fields, bounds, invalid IDs, 422 and 503 | Requests and responses validate against OpenAPI; Marcus with Abdu and Sophina as consumers |
| Integration (required) | UI/API → decision → local model fixture + band bill, curated council-tax rule and Ofcom offers → ranked plan | Jamie's primary full path, provenance and reconciliation asserted offline; Marcus, Kay, Abdu and Sophina |
| Failure integration | Local model unavailable, hosted timeout or declined consent, stale rule, postcode failure, malformed provider data | Partial results, degraded=true, no invented amounts, manual council path |
| Earnings scenarios (stretch) | Seven points, benefit taper transitions, same household/year, reconciled student outcome | Chart and table agree; disputed points omitted |
| Accessibility | Keyboard-only, visible focus, screen-reader labels/errors, 200% zoom, narrow viewport, reduced motion, contrast | WCAG 2.2 AA target; no colour-only graph meaning; Abdu and Sophina (internal split to confirm at kickoff) |
| Privacy/security | No body logs or browser persistence, no-store, secret scan, injection payload, reset | No household facts retained; external calls consent-gated |
| AI optional | Wrong numbers, fabricated conditions, OCR ambiguity, unavailable provider | Reject or require confirmation; template/manual path remains usable |

Fixtures must be synthetic, labelled and versioned with rule/model/source manifests. CI uses recorded fixtures only, no live network. External source verification and local/hosted parity are separate opt-in maintainer checks; do not refresh snapshots implicitly in CI. Jamie's reported amounts are regressions of a supplied model run, not ground-truth eligibility assertions.

Build gate: pinned formatter/linter and contract validator; all core tests and at least one offline integration test pass; one-command offline startup works from a clean checkout; two-person source review complete. Performance target: p95 local assessment <2s for a 10-person household over 100 synthetic requests on the documented demo laptop; verify rather than assume. Resilience deadline is 5s. Record hardware and cold/warm timings.

Pedro owns user testing: run quick student tests, seek a money adviser’s review of Jamie and feed findings into the PRDs; Abdu/Sophina support sessions and implement frontend changes, Marcus/Kay review policy findings. Record unavailable adviser review explicitly; it does not replace technical verification.

Usability gate: in five Jamie-like parent proxy sessions, at least four identify their next actions and explain one condition without help within three minutes. Alex is a secondary same-engine check. Compare against opening the underlying sources; ask which uncertainty remains. Treat this as a target, not a completed study.

## Mandatory golden and end-to-end cases

Backend status, 18 October 2026: most cases below are encoded as offline tests in `services/tests/test_golden_cases.py` (through the real orchestration), `test_portfolio.py` (subsets, slots, exclusive groups, effort ties) and `test_policyengine_adapter.py` (metadata and null-output checks). `test_six_groups.py` drives each of the six groups through the public API on an eligible, an ineligible and an unknown path, against both the stand-in and the Glasgow 2026/27 pack. The tests replay recorded synthetic fixtures; they do not resolve the rule-review items still open (#34–#36), and there is no automated end-to-end test through the frontend. The CTR comparison is recorded in the [independent CTR check](validation/ctr-independent-check.md).

| Case | Expected assertion |
| --- | --- |
| All-student flat | Apply exemption before CTR: £0 council-tax liability, £0 CTR; no additive SPD; UC excluded absent exception |
| Student lone parent | UC and Scottish CTR student-exception gates **allowed**, not blanket-excluded; means tests/student income still apply; any exemption/zero liability caps CTR at zero |
| Mixed students plus one counted adult | Students disregarded; 25% SPD if otherwise eligible, then CTR only on residual; combined relief ≤ baseline bill |
| Rent-inclusive student regression | Supplied PE diagnostic ~£6,163 UC with £5,400 rent; UC-only false input leaves ~£787 CTR. New input plan must prevent both spurious awards, not merely zero UC afterwards |
| Invalid region / entity | Reject region=ENGLAND and wrong entity locally against metadata, before dispatch |
| Silent provider failure | status:ok with any null requested output becomes ADAPTER_ERROR; preserve independent data with degraded=true, otherwise 503 |
| Scottish scheme selection | SCOTLAND with alternate LA diagnostic confirms region selects scheme; production still sets GLASGOW_CITY. Jamie £0 CTR is not blamed on MAIDSTONE |
| Dependencies / exclusive groups | Enumerate feasible ≤3-action portfolios; prerequisite counts as a slot unless satisfied; apply-for is not awarded; no fourth-action unlock value or duplicate bill savings |
| Effort / financial products | Doubling effort cannot change value ordering except ties/quick-wins; LISA/Help to Save absent from actions/headline |
| Six-group coverage | Separate intake → rules/provider fixtures → trace/output checks for UC, SCP, CTR, exemption/SPD, broadband tariff and free bus travel, including ineligible and unknown paths |

Recorded fixtures need model/metadata/source hashes. Supplied observations are not legal award oracles. Independently compare Glasgow residual CTR with the council calculator/adviser. Abdu and Sophina own keyboard, axe and screen-reader checks; choose and record the actual screen reader/browser during build.

Pedro signs off the persona check for every B0–B5/F0–F5 milestone and reviews the submission checklist; [the PM track](prd/README.md#milestone-level-pm-track) defines evidence and scope decisions. All sign-offs remain pending.

## Documentation validation

On 17 October 2026, the revised contract passed OpenAPI 3.1 validation with openapi-spec-validator 0.9.0. jsonschema 4.26.0 validated all **35 embedded request/response examples**, including formats. All **65 internal schema references** and the six required fields of every response envelope were checked. All **44 local Markdown links** (including supplied anchors) resolved, and git diff --check passed. Validation tools ran in a temporary environment outside the repository; no application dependencies or code were added.

Pedro PM follow-up, 17 October 2026: OpenAPI 3.1, all 35 embedded examples with formats, all 65 internal references and the six required envelope fields across all 32 operation/status responses passed again. All four handoff payloads validate and exactly match the existing OpenAPI examples; all 119 local Markdown links/anchors resolve. All 12 B0–B5/F0–F5 milestones have a distinct pending Pedro persona check. Whitespace checks passed. The existing temporary validation environment was reused; no packages were installed.

These are structural documentation checks, not software unit/integration tests or proof of eligibility correctness. Cross-field policy, ranking and golden-case invariants remain implementation gates. No provider/model calculations were run for this revision.
