# Questions and sources browser verification

18 October 2026, T3 collaborative browser. Frontend on port 3104; backend on 8104. Screenshots are captured at CSS viewports 1440×1000 and 390×844 (the browser capture service can scale image pixels).

| Screen | 1440px viewport | 390px viewport | Observed |
| --- | --- | --- | --- |
| Questions | [Desktop](questions-1440.png) | [Mobile](questions-390.png) | Actual PR #22 response: `completes_evidence`, verbatim impact note, existing why text, all answer choices. No horizontal overflow. |
| Checking, PolicyEngine off | [Desktop](checking-provider-off-1440.png) | [Mobile](checking-provider-off-390.png) | Partial plan remains available. Calculation-provider explanation, original `ADAPTER_ERROR` message and exact estimate notice displayed. |
| Sources | [Desktop](sources-1440.png) | [Mobile](sources-390.png) | Assessment, health and catalogue evidence joined; all 11 reported IDs visible. Degraded notices and backend errors retained. |
| Unavailable provider row | [Desktop](source-down-1440.png) | [Mobile](source-down-390.png) | PolicyEngine “Unavailable”; unknown dates/version explicitly missing, licence attribution retained. |

The baseline backend was first run from this worktree with synthetic geography and recorded calculations. The pending question API was then exercised from an archive of `origin/feat/decision-impact-questions` at `20763019f3b086dde3ee40192f6418b5844924ae`, extracted outside the worktree; no backend/schema files were changed. The same archived backend with `UNCLAIMED_PE_PROVIDER=off` produced the genuine degraded response and unavailable health observation. Rate limits were disabled on this isolated QA instance; client bucket handling and all three failure explanations are covered by tests.

Interactions checked:

- Entered manual household facts through council, household, money and support screens; the backend's complete response advanced to review.
- Changed student status to Yes; the real question endpoint supplied its first question and impact fields.
- Submitting without an answer focused the validation summary; choosing “Not sure” advanced to the next backend question (limited capability for work), preserving skip semantics.
- Opened sources from the plan. The native dialog focused its close button; Escape closed it and restored focus to `sources-link`.
- Provider-off sample retained the independent council-tax result. Sources reported 11 IDs, including the unavailable PolicyEngine row and health-only Scottish Government/Ofcom/geography rows.
- No new motion is added; existing reduced-motion behaviour remains in the shared components.

Remaining integration boundaries: postcode client/guard and council UI are owned by thread 2; assessment/trade-off guard and why presentation are owned by thread 3. URI/date format assertions and cross-field response invariants remain backend validation responsibilities; frontend guards check structural fields, nullability, enums and unknown properties for this slice. Source schemas have no retrieved timestamp or per-source failure reason; the UI does not invent either.
