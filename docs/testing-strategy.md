# Testing strategy

Status: acceptance plan only. No executable tests, lint jobs or application exist. Documentation checks do not fulfil the brief's software test requirements.

| Level | Cases | Pass condition / owner |
| --- | --- | --- |
| Core unit | Rule boundaries, unknown versus zero, dates, geography, student exceptions, mutual exclusions, annualisation, first-year bonus timing | Deterministic expected fixtures; SWE 2 |
| Ranking unit | Ties, likelihood sensitivity, positive effort, graph cycles, duplicate unlocks, already-claimed amounts | Stable top three and no double counting; SWE 2 |
| Adapter contract | Entity errors, GLASGOW_CITY, claim flags, scalar/axis output, version mismatch | Recorded responses normalise to typed results; SWE 3 |
| API contract | Every success/error envelope, unknown fields, bounds, invalid IDs, 422 and 503 | Requests and responses validate against OpenAPI; SWE 1 |
| Integration (required) | UI/API → decision → local model fixture + independent curated council-tax rule → ranked plan | Alex's full path, provenance and reconciliation asserted offline; all SWEs |
| Failure integration | Local model unavailable, hosted timeout or declined consent, stale rule, postcode failure, malformed provider data | Partial results, degraded=true, no invented amounts, manual council path |
| Earnings scenarios | Seven points, benefit taper transitions, same household/year, reconciled student outcome | Chart and table agree; disputed points omitted |
| Accessibility | Keyboard-only, visible focus, screen-reader labels/errors, 200% zoom, narrow viewport, reduced motion, contrast | WCAG 2.2 AA target; no colour-only graph meaning; designers |
| Privacy/security | No body logs or browser persistence, no-store, secret scan, injection payload, reset | No household facts retained; external calls consent-gated |
| AI optional | Wrong numbers, fabricated conditions, OCR ambiguity, unavailable provider | Reject or require confirmation; template/manual path remains usable |

Fixtures must be synthetic, labelled and versioned with rule/model/source manifests. CI uses recorded fixtures only, no live network. External source verification and local/hosted parity are separate opt-in maintainer checks; do not refresh snapshots implicitly in CI. Jamie's reported amounts are regressions of a supplied model run, not ground-truth eligibility assertions.

Build gate: pinned formatter/linter and contract validator; all core tests and at least one offline integration test pass; one-command offline startup works from a clean checkout; two-person source review complete. Performance target: p95 local assessment <2s for a 10-person household over 100 synthetic requests on the documented demo laptop; verify rather than assume. Resilience deadline is 5s. Record hardware and cold/warm timings.

Usability gate: five student/parent proxy sessions, at least four identify three next actions and explain one condition without help within three minutes. Compare against opening the underlying sources; ask which uncertainty remains. Treat this as a target, not a completed study.

## Documentation validation on 17 October 2026

The contract parses as JSON (valid YAML 1.2 syntax). A standard-library inspection resolved all schema references and checked 34 embedded request/response examples for types, required fields, additional fields, bounds, enums and oneOf constraints. All 18 local Markdown links resolved, no scaffold placeholder text remained, and git diff --check passed before staging. This is a limited structural check, not a certified OpenAPI 3.1 validation or an application test. No full OpenAPI validator was available and none was installed. Formal specification validation, formats and cross-field invariants remain build checks.
