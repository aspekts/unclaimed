# Frontend design and API review: landing page and core loop

18 October 2026 · Branch `feat/frontend-design-review` (Abdu's `feat/brand-guidelines` plus `main`) · Reviewed at commit `7e0c753`

This review covers the landing page and the core loop: intake (`/check/*`), checking, plan, "why this?" and source status. It checks visual design, UX, accessibility, brand fidelity and conformance to the API contract.

The source of truth is Abdu's design system in [DESIGN.md](../../DESIGN.md), [PRODUCT.md](../../PRODUCT.md) and [`.impeccable/design.json`](../../.impeccable/design.json). We fix deviations from it. Where we disagree with it, we raise a recommendation instead of rewriting the system. PRODUCT.md pins the prototype layout, so nothing here moves sections without the team's agreement.

## How it was reviewed

Five independent passes ran, with each judgement coming from two model families:

| Pass | Model | Method |
| --- | --- | --- |
| Design critique A | Claude Opus 5.5 | `critique`, `audit`, `high-end-visual-design`, `design-taste-frontend` and `impeccable` skills, with DESIGN.md as context. Live app at 320, 390 and 1440 px, plus 200% zoom, a keyboard walk and contrast computed from the tokens. |
| Design critique B | GPT-6.1-Sol | Same rubric and screens, run blind to critique A. |
| Reference research | Claude Opus 5.5 | Mobbin flows, screens and sections. Used for inspiration only. |
| API validation | GPT-6.1-Sol | `lib/types.ts`, `lib/api.ts` and `lib/facts.ts` diffed against `api/openapi.yaml` 0.3.0. All `data/fixtures` validated. The live app was run for Jamie, Alex, a manual Jamie-like intake and provider-off. Every error status was checked with curl, as was the postcode flow and the network origin. |
| Synthesis | Claude Opus 5.5 | Findings deduplicated, re-graded against DESIGN.md, PRODUCT.md, ADR 0011 and `docs/prd/frontend.md`, and assigned to work packages. |

Scores before fixes:

| Measure | Critique A | Critique B |
| --- | --- | --- |
| Nielsen heuristics | 28/40 | 26/40 |
| Technical audit | 16/20 | 13/20 |
| `impeccable` detector | 0 findings | 0 findings |

Both critiques reached the same verdict. The token system is applied faithfully, every measured text and control pair passes contrast (the lowest is blue on Tint at 5.34:1), and there's no AI-slop aesthetic. The weaknesses are in *meaning*: backend wording reaches users, some status words overclaim, Jamie's first action sits below the fold, and a few named colour rules are broken.

What already works well, and should be kept:
- The GOV.UK-style error summary, which takes focus and links to each field.
- Honest unknowns: "Not enough verified information to estimate", and "Not sure" is never shown as £0.
- The dependency box ("Applying isn't the same as being awarded").
- The partial-result notice that names omitted support.
- Backend rank order is preserved, and nothing is summed locally.
- Requests only go to the app's own origin.
- State lives only in memory: nothing in the URL or localStorage, and `cache: no-store`.

## Prioritised findings

Severity:
- **P0**: a contract or correctness bug, an accessibility blocker, or a clear DESIGN.md violation.
- **P1**: significant UX, accessibility or brand impact.
- **P2**: cheap polish.
- **P3**: nice to have.

Source codes:
- **A·F**: critique A.
- **G·R**: critique B.
- **API·F**: API validation.

Package codes:
- **D**: data, API and intake work (GPT-6.1-Sol).
- **P**: plan, why, sources, shell and landing work (Claude Opus 5.5).

### P0

| # | Finding | Where | Source | Fix | Pkg |
| --- | --- | --- | --- | --- | --- |
| P0-1 | A `degraded: true` response with an empty `errors[]` shows no warning. The real Jamie and Alex responses are degraded because their evidence isn't verified yet. | `components/PlanView.tsx:299,327` | API·F01 | Show an evidence and coverage notice whenever `envelope.degraded` is true, separate from the operational-error notice. Never change money or eligibility. | P |
| P0-2 | The intake asks for "the yearly amount on your bill" but sends it as `council_tax_annual_pence`, which the contract defines as the **gross charge before discounts and CTR**. A net bill makes the API recommend relief the household already gets. | `app/check/money/page.tsx:64-68`, `lib/facts.ts:134` | API·F02 | Relabel the field as the full yearly council-tax charge before any discount or reduction, excluding water and sewerage. Never reconstruct a gross figure from a net one. The structured `council_tax` facts are deferred (see below). | D |
| P0-3 | Monthly amounts aren't checked against the 100,000,000p bound after annualising. £100,000 a month passes the form and then fails with a 422. | `lib/facts.ts:103,148,178,195` | API·F03 | Validate the converted annual integer pence (`Number.isSafeInteger`, 0 to 100,000,000) for rent and every adult's earnings. | D |
| P0-4 | The "Why this?" drawer shows money and an Apply link without the exact estimate notice or the SAMPLE DATA label. The modal covers the page notices. | `app/plan/why/[id]/page.tsx:63-85` | G·R01 | Put the exact notice in the drawer before the amount. In sample mode, show the slate SAMPLE DATA tag and the persona, and call the facts "Sample household". | P |
| P0-5 | Raw engine text reaches users, for example "(is_uc_eligible=false)", "enforced in the input plan", and "model omits the child applicable amount…". | `components/PlanView.tsx:449-455` | A·F01, G·R09 | Lead with plain words built from the entitlement name and status. Add the rule's `explanation_template` from `GET /v1/rules/{reconciliation.rule_ids[0]}`. Put the raw `reason` behind a "Technical detail" disclosure. Don't write any frontend policy prose (ADR 0011). | P |
| P0-6 | Focus is lost when the route-based overlays close. Close in "Why" and footer Close in Sources leave focus on `<body>`. | `components/Dialog.tsx:27`, `app/plan/why/[id]/page.tsx:55`, `app/plan/sources/page.tsx:26` | G·R02 | Return focus to the invoking control on every close path (X, footer, Escape, backdrop) and keep the scroll position. | P |
| P0-7 | Radio-group errors (student status, shared `RadioCards`) have no `aria-invalid` and no error description. | `app/check/household/page.tsx:41-57`, `components/Form.tsx:208`, `app/check/questions/page.tsx:136` | G·R03 | Pass the error id through `RadioCards`. Associate the error with the fieldset and set the invalid state. | D |
| P0-8 | Red is used outside validation: the Start again dialog's wash and button, and household "Remove". This breaks the Meaning-Only Hue Rule. | `ResetDialog.tsx:33-48`, `shell.module.css:227`, `globals.css:162`, `intake.module.css:497` | A·F02–F03, G·R05 | Reset: a neutral `surface-alt` box, "Clear and start again" as primary and "Keep my answers" as secondary, and delete `.btn-danger`. Remove: a text-link action. | P (reset), D (remove) |
| P0-9 | The blue uppercase kickers ("YOUR PLAN FOR THIS WEEK", "WHY THIS? · STEP 1", the intake eyebrow) break the One Blue Rule. DESIGN.md also lists eyebrows as a known open issue. | `plan.module.css:42`, `intake.module.css:163`, `why/[id]/page.tsx:67` | A·F04, G·R05 | Keep the text, since the layout is pinned, but render it in `--text-muted` at 15px without uppercase or tracking. | P, D |
| P0-10 | Text renders at 700 weight (UA `strong`/`b`) on the sample name, the estimate notice and the dependency and reconciliation lead-ins. The Three-Weight Rule allows only 400, 500 and 600. | `globals.css:62` and others | G·R04 | Set a global `strong, b { font-weight: 600 }`. | P |

### P1

| # | Finding | Where | Source | Fix | Pkg |
| --- | --- | --- | --- | --- | --- |
| P1-1 | API field errors lose their JSON-pointer path. 400, 413 and 415 are shown as "service isn't responding". | `app/checking/page.tsx:44`, `app/check/questions/page.tsx:69` | API·F04 | Keep `details[].path`, map known paths to their step and field, and link to them. Give 400, 413 and 415 their own request-error copy. | D |
| P1-2 | The `Retry-After` header on a 429 is discarded, and the UI offers an immediate retry. | `lib/api.ts:5,19` | API·F05 | Parse the integer seconds into `Result`, show a rate-limited state, and block resubmission until the wait ends. Don't invent a delay. | D |
| P1-3 | The only envelope check is `Array.isArray(errors)`. | `lib/api.ts:17` | API·F06 | Guard all six fields. Treat a malformed body as an invalid-response state and never fabricate an envelope. | D |
| P1-4 | Student status has no "Not sure" option, so users must assert a boolean for other occupants. | `check/household/page.tsx:169`, `lib/facts.ts:172` | API·F08 | Add "Not sure" and send it as `null`. | D |
| P1-5 | "Use my own answers" on a sample plan lands on `/` instead of `/check/council`. | `PlanView.tsx:310`, `app/plan/layout.tsx:13` | API·F12 | Separate an intentional exit from a reloaded visit to the plan. | P |
| P1-6 | Errors stay on screen after the field is corrected. | `components/Form.tsx:9-40`, step pages | A·F10 | Clear a field's error, and its summary entry, when the field changes. | D |
| P1-7 | Progress is inconsistent: a 6-node stepper next to "Step N of 4", then follow-ups after "Step 4 of 4". The phone track is `aria-hidden` and shows no count. | `Stepper.tsx:17-33`, `Form.tsx:75` | A·F11, G·R11 | Use one truthful model (for example "Step 4 of 6") with a visible text equivalent on phones. | D |
| P1-8 | Every route has the title "Unclaimed" (WCAG 2.4.2). | `app/layout.tsx:9` | A·F09 | `useDocumentTitle()` on every page, with an "Error: " prefix when errors are showing. | D, P |
| P1-9 | The £ inputs' `aria-label` overrides their visible label (WCAG 2.5.3). | `Form.tsx:137-143` | A·F12 | `aria-labelledby` pointing to the visible label, plus a visually hidden "in pounds". | D |
| P1-10 | Editing the follow-up questions deletes every answer, and Back deletes the last one. | `check/review/page.tsx:59,97`, `check/questions/page.tsx:75`, `lib/store.tsx:53` | A·F19, G·R10 | Reopen answers pre-filled and commit them on Continue. Clear answers only when the facts change. | D |
| P1-11 | On a phone, Jamie's step 1 starts about 1,600 px down because the council-tax working comes first. | `PlanView.tsx:322-417` | A·F06, G·R08 | Within the pinned layout, add a "Start with: <step 1 name>" line and jump link under the headline. Whether the panel can move is an open question. | P |
| P1-12 | "Likelihood: Certain" overclaims next to the estimate notice. | `PlanView.tsx:121`, `lib/copy.ts:65` | A·F05 | Plain qualitative wording for `likelihood` that is never a probability. The prescribed "Eligible" chip stays (see Open questions). | P |
| P1-13 | Sources show raw IDs as link text, and "Official rule" appears next to "Not yet verified". The source table is clipped at 390px. | `why/[id]/page.tsx:143-160`, `plan/sources/page.tsx:69-99` | A·F07, A·F23, G·R09 | Fallback human titles in `lib/copy.ts` with the ID secondary. Show one caution tag when unverified. Use stacked rows below 560px. *Backend gap: `Source` has no title.* | P |
| P1-14 | The "What you told us" list in the Why drawer is the same for every action and leaves out the council-tax bill on the council-tax action. | `why/[id]/page.tsx:19-31` | A·F08 | Show the facts relevant to each action. These are the user's own inputs, not an evaluated trace. | P |
| P1-15 | Source links in the drawer are 24.8px tall, below the 36px minimum in DESIGN.md. | `plan.module.css:644` | G·R07 | Make them at least 44px tall, with wrapping. | P |
| P1-16 | The council-tax card title says "exemption or single person discount" while the route is "Exempt". The CTA is a generic adviser link. | `PlanView.tsx:114-118,198`, `copy.ts:22` | G·R12, A·F16 | Name the route from `council_tax_liability.route` and make the referral CTA specific to the task. Never guess an `apply_url`. | P |
| P1-17 | Ongoing duties are collapsed, but the PRD asks for obligations next to the amount. | `PlanView.tsx:180-186` | A·F13 | Show the first obligation inline. | P |

### P2: cheap polish

| # | Finding | Fix | Pkg |
| --- | --- | --- | --- |
| P2-1 | The supplied `effort_minutes_range.basis` isn't shown (API·F10). | Render it next to the range. | P |
| P2-2 | Three phrasings for the period, and pence in the council-tax panel (A·F14). | Use "in the next 12 months" everywhere and drop the pence. | P |
| P2-3 | The council-tax bar has no legend (A·F15). | Add a text legend. | P |
| P2-4 | UofG Money Advice is shown to non-student households (A·F17). | Show it only when someone in the household is a student. This is referral routing, not eligibility. | P |
| P2-5 | The Start again buttons overflow at 320px (A·F24, G·R13), and its initial focus lands on the X (A·F34). | Let the buttons wrap. Focus "Keep my answers" first. | P |
| P2-6 | The phone header's Start again is icon-only (A·F27, G·R14). | Keep a short visible label. | P |
| P2-7 | `btn-caution` isn't a DESIGN.md button (A·F30). | Use `btn-utility`. | P |
| P2-8 | The privacy strip uses `--blue-tint` (A·F36, G·R05). | Use `--info-bg`. | P/D |
| P2-9 | There's no skip link (A·F38). The selected persona's focus ring merges with its border (A·F37). The "¹" target is 9×20px (A·F33). | Add a skip link, use `outline-offset: 4px`, and make "¹" an inline text link. | P |
| P2-10 | Error copy for out-of-range money is misleading (G·R15). | Separate missing, malformed and out-of-range errors. | D |
| P2-11 | A new household member defaults to "Child" (A·F20), and earnings have no weekly or four-weekly period (A·F21). | No default selection. Add the weekly (×52) and four-weekly (×13) periods. | D |
| P2-12 | The intake stepper marker states and the h1 size (30px against 36px) don't match DESIGN.md (A·F25–F26, G·R06). | Outlined current and upcoming markers, and `clamp(28px, 6vw, 36px)`. | D |
| P2-13 | Questions have no count, the broadband example is "like 250", and there's no period suffix (A·F28). | "Question N", a realistic example and a suffix. | D |
| P2-14 | `answer_type: "id"` is free text and not checked against `choices`. `can_skip` isn't enforced on submit. Impossible dates are normalised (API·F09, F11). | Choice rendering for `id`, a UTC round-trip date check, and a skip guard. | D |
| P2-15 | The checking screen says "your answers" for a sample (A·F29). The extra "Your plan is ready" click (A·F18). | Sample-specific copy. The extra click is left as is: it's pinned prototype behaviour. | D |
| P2-16 | "Not sure" answers aren't flagged on Check your answers (Mobbin: Zillow). | A quiet "Not sure" marker for each section. | D |
| P2-17 | A period-converted amount isn't echoed (Mobbin: Glassdoor). | "That's about £X a year" under monthly or weekly amounts. Show nothing when the field is empty or "Not sure". | D |

### P3 and deferred

| Item | Reason |
| --- | --- |
| Structured Q5 facts: `benefit_awards`, `council_tax`, `broadband`, `bus_travel` (API·F07) | A feature-sized change, and it needs the producer side of the question migration to be agreed. See Backend gaps. |
| Postcode lookup through `POST /v1/councils/resolve` | The route works and doesn't echo the postcode (verified with curl), but adding the UI is a feature. `frontend.md` still calls it blocked by Q1. |
| Moving the council-tax panel below the steps, the stepper orientation, and renaming the Eligible chip | These change the pinned layout or DESIGN.md. See Open questions. |
| Modal shadow outside the DESIGN vocabulary (A·F35; the spinner is now replaced by the mascot, see below); the footer "¹" and version meta (A·F31); the extra headline container (A·F32) | P3. Recorded for Abdu. |
| Earnings chart | A PRD stretch goal. |

## Resolution

All P0, P1 and P2 rows above were implemented in two packages on separate worktrees (D by GPT-6.1-Sol, P by Claude Opus 5.5), then cross-reviewed by the other model family:

- **Review R1 (GPT on package P):** no blockers. Two items fixed in `7e97876`: broadband answer playback in the Why drawer, and the estimate notice's bold lead-in with a normal-weight follow-up.
- **Review R2 (Opus on package D):** no blockers, 6 should-fix and 8 nits, all fixed in `80dd986`. The main ones:
  - follow-up answers are no longer cleared on each keystroke, only on Continue when the facts actually changed
  - dependent answers are dropped when an earlier answer changes
  - an incomplete draft can no longer reach `POST /v1/assessments` (a blank age had been sent as `0`)
  - the rate-limit countdown is announced once
  - a non-envelope 5xx counts as unavailable
  - linked API errors appear inline
  - dashed stepper markers for unreachable steps
  - a redundant `MutationObserver` title guard was removed
- **Re-verification (Opus):** confirmed all 14 R2 fixes and found one regression introduced by the R2-1 fix (N-1). A fact edit left without Continue, such as browser Back, still sent the old follow-up answers. Five nits came with it. All were fixed in `ee3ac37`: answers are reconciled against the committed facts wherever they're used, and incomplete drafts are gated before `questions/next`. The orchestrator re-checked the council-change → Back → See my plan path independently, and no stale answers were sent. N-7 was kept as a deliberate trade-off: changing an earlier answer truncates every later one, including independent answers.

The P3 and deferred rows, and the disagreements below, are unchanged.

### Mascot merge

After the review, Abdu added the capybara mascot on `feat/brand-guidelines` (`e8c54f8`, using Sophina's art). That commit was based on the pre-main tree, so it was merged into this branch (`138f36c`) rather than rebased, which keeps Abdu's commit intact. Ten files conflicted. Every review fix was kept and the mascot was added on top:

- Intake steps keep the "Step N of 6" progress and gain their pose and speech bubble. Step 1's bubble replaces the in-card coverage notice, as the DESIGN.md Mascot section specifies.
- `FormStep` keeps the step-count card head and error focus, and wraps the card in `<Peek>`, which turns to `oops` on errors.
- Checking keeps our titles, sample copy and failure handling. The spinner, tick and warning icons become `reading`, `cheer` and `sorry`.
- The landing hero, the plan total and Check your answers keep our changes inside `<Peek>`.

It was re-checked with lint, `tsc`, 47/47 tests, `next build` and a browser pass at 390 and 1440 px: the landing page, step 1 with its bubble, step 1's error state (`oops`, a focused summary and the "Error:" title), the sample checking screen and the plan.

One trade-off for Abdu and Sophina: the headroom `<Peek>` reserves above the plan total moves Jamie's step 1 from about 1,600 px to about 2,060 px down at 390 px. This adds weight to open question 2.

## Disagreements with DESIGN.md (recommendations for Abdu and Sophina)

Both critiques raised these independently. None of them has been applied.

1. **The "Eligible" chip.** It can read as a determination next to "Estimate only…". Consider "Likely eligible" or "May be eligible", keeping the backend `eligibility` value separate.
2. **The council-tax panel's fixed position.** It works against Principle 1 ("one decision") on phones. Consider a compact summary, then the steps, then the detailed working. The jump link in P1-11 is the stopgap. Since the mascot merge, the `<Peek>` headroom above the plan total puts step 1 about 2,060 px down. A smaller peek on phones, or none on the plan total, would also help.
3. **The stepper.** DESIGN.md specifies a vertical list, but the build uses a horizontal rail with a phone strip. Ratify one. P2-12 only aligns the marker states.
4. **Narrow exceptions.** The mascot now replaces the spinner. Consider allowing a `modal` shadow token, and a destructive-action pattern. The pattern would be: blue primary with an explicit verb, a neutral summary, and focus on the safe action first.
5. **Eyebrows.** Promote "no eyebrow kickers" from a known issue to a rule, and remove them when the layout lock lifts.
6. **Inter.** The taste skills discourage it, but both reviewers side with DESIGN.md. Consider Inter 4's optical sizing for the 52–60px display sizes.

## Backend and contract gaps for Marcus

These were found during the review. None was worked around by inventing data in the UI.

1. **`Source` has no human-readable title.** The UI falls back to a static copy map and shows the ID as secondary text. Add `title` to `Source`.
2. **`reconciliations[].reason` mixes user-facing text with diagnostics**, for example `(is_uc_eligible=false)` and "enforced in the input plan". The UI shows it only behind "Technical detail". A separate user-facing summary, or cleaned reason text, would help.
3. **The Q5 question migration is incomplete.** `questions.py` still emits legacy `facts.answers` IDs such as `broadband-current-monthly-pence`. `Question` has no structured target or person scope, so adaptive questions can't fill `benefit_awards`, `council_tax` or `bus_travel` without a frontend-only mapping.
4. **Real Jamie and Alex responses are `degraded: true` with `errors: []`**, because the rule evidence is `unverified_check_before_build`. This is correct, and the UI now says so, but every demo plan will carry the notice until the sources are verified.
5. **Jamie's CTR reconciliation cites the wrong rule.** The `unresolved` Council Tax Reduction reconciliation in the Jamie response has `rule_ids: ["ctr-student-exclusion"]`. Its reason is really about the model leaving out the child applicable amount and the earnings disregards. The UI therefore shows "Your student status is compared with the Scottish Council Tax Reduction student rule" to a non-student. The UI renders what the response references; the fix belongs in the backend, as the correct `rule_ids` or a rule for this check.
6. **Documentation drift.** `interfaces.md` still lists question types as boolean, number and choice only. 0.3.0 adds integer, date and id. `frontend.md` still calls the postcode UI blocked by Q1, while `interfaces.md` lists the resolver as adopted.

## Mobbin references

All of these are inspiration only. Mobbin has no GOV.UK or UK benefits apps, so the closest analogues come from payroll, health intake and dev tools.

| # | Reference | Takeaway for Unclaimed |
| --- | --- | --- |
| 1 | [Oyster: salary entry](https://mobbin.com/screens/0a9706fd-ee92-4844-9ad2-fc29770dd6f8) | `/check/money`: put the period selector on the same row as the amount, with a short gross versus take-home explainer. |
| 2 | [Glassdoor: "This means $X/annual"](https://mobbin.com/screens/38723d39-7d5d-410c-8d87-c1848b9bfd0e) | `/check/money`: echo the converted yearly figure, and show nothing when the field is empty or "Not sure" (P2-17). |
| 3 | [Zillow: lease review with Edit and incomplete markers](https://mobbin.com/screens/cadf6b9f-9451-46da-a843-bd2156136b4f) | `/check/review`: mark sections that contain "Not sure" answers (P2-16). |
| 4 | [Rox: "Creating organisation (1/5)" checklist](https://mobbin.com/screens/2765349a-ad9b-4e88-9086-8558825e2977) | `/checking`: list stages only if they match real backend stages. Today there are none, so this isn't applied. |
| 5 | [Hers: answer playback sentence](https://mobbin.com/screens/ed766c3b-013e-4877-b512-c7cce2037271) | `/plan/why/[id]`: play back the user's own relevant answers (P1-14). Skip its score meter. |
| 6 | [Whop: "What impacts your score?"](https://mobbin.com/screens/03413816-d3ca-4486-b76a-395028847517) | Why drawer: one row per condition, with its meaning and the dated source. **Adapted:** no met/unmet mark, because the contract has no evaluated predicate outcomes (ADR 0011). |
| 7 | [Headspace: estimated cost with "Things to know"](https://mobbin.com/screens/cad7b0f6-902d-480b-be10-b1ae58842662) | Action card: pair the range with prerequisites, waiting time and duties (P1-17). |
| 8 | [Time2book: numbered steps, one action per row](https://mobbin.com/screens/2e6265e9-a171-4d31-b7f7-fe0433cfe5c0) | Plan: a number, a title, one line on why it's first, and one official link. |
| 9 | [Customer.io: service status](https://mobbin.com/screens/b9743841-5a29-4454-bc39-133d7b0d7d9c) | `/plan/sources`: an overall state, then one row per source with a plain-English explanation (P1-13). |
| 10 | [Cloudflare: "no annual information available yet"](https://mobbin.com/screens/5d2e7009-8e56-4270-9e65-5dd3ffa44ac2) | Unknown values: say *why* in place of the figure. This already matches the build. |

Patterns to avoid: precise figures with tiny disclaimers, single exact headline totals, "You're eligible!" celebrations, invented loading steps, and score gauges.

## Screenshots

Before the fixes (from the Opus critique run) and after (merged branch, local API on recorded fixtures). After-fix shots of dialogs are cropped to the viewport.

| Screen | Before | After |
| --- | --- | --- |
| Landing, 1440 | ![](2026-10-18/before/landing-1440.jpg) | ![](2026-10-18/after/landing-1440.jpg) |
| Jamie plan, 390: step 1 below the council-tax panel → "Start with" link | ![](2026-10-18/before/plan-jamie-390.jpg) | ![](2026-10-18/after/plan-jamie-390.jpg) |
| Alex plan, 1440: raw engine text → plain lead, rule template, Technical detail; degraded notice | ![](2026-10-18/before/plan-alex-1440.jpg) | ![](2026-10-18/after/plan-alex-1440.jpg) |
| Why drawer, 390: estimate notice, SAMPLE DATA, per-action facts | ![](2026-10-18/before/why-live-390.jpg) | ![](2026-10-18/after/why-390.jpg) |
| Start again, 1440: red → neutral | ![](2026-10-18/before/reset-1440.jpg) | ![](2026-10-18/after/reset-1440.jpg) |
| Start again, 320: overflow → wraps | ![](2026-10-18/before/reset-320.jpg) | ![](2026-10-18/after/reset-320.jpg) |
| Household error, 390 | ![](2026-10-18/before/household-error-390.jpg) | ![](2026-10-18/after/household-error-390.jpg) |
| Money error, 1440: errors name the field and the period limit | ![](2026-10-18/before/money-error-1440.jpg) | ![](2026-10-18/after/money-error-1440.jpg) |
| Source status, 390: clipped table → stacked rows, human titles | ![](2026-10-18/before/sources-390.jpg) | ![](2026-10-18/after/sources-390.jpg) |


**Dynamic questionnaire follow-up (18 October 2026):** N-7 is retired by ADR 0014. Answers are held by question ID, and the engine reports which answers to prune. Independent answers survive edits, cached Back/Continue needs no POST, and Review supports editing individual answers. A persistent polite status announces answered removals (stale skips are silent), and subsequent question changes focus the heading while validation errors retain error-summary focus.
