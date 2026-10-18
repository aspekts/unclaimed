# Judges' demo script

Presenter: Pedro. Browser operator: Abdu or Sophina; Marcus covers engineering questions and Kay covers source review. Jamie remains the named primary user. Alex is a short, explicitly labelled second run. Rehearse once with a timer; the five-minute slot includes transitions, not Q&A.

## Setup and limits

- Hosted candidate: **https://web-production-82b74.up.railway.app**. On 18 October 2026 the deployment operator confirmed API deployment `2a1854fc`, the Jamie sample on the preceding web build, and the Alex sample on successful web deployment `51faba3b` from `b2595da`, using the same API. API smoke checks passed. Recheck both samples before using it on stage.
- Offline fallback, from the repository root: `docker compose up --build`, then open `http://localhost:3000`. See [demo handoff](demo-handoff.md) and [run prerequisites](../README.md#review-setup). Start and warm the app before judges arrive.
- Use only the **sample household** controls for the timed run. They call the real assessment API with bundled synthetic facts and recorded calculations. They do not demonstrate a fresh live PolicyEngine calculation or personal intake. Arbitrary new households need the local model provider; fixture mode deliberately refuses unrecorded calculations.
- Open the landing page in the presentation tab. Have this document, the [architecture](architecture.md), [OpenAPI](../api/openapi.yaml), and [provider-off fixture](../data/fixtures/jamie-response-pe-off.json) ready in separate tabs. Never paste real household information.
- Keep the concise estimate footnote and sample labels visible; source verification details are available in the evidence views. Sources behind three open review items, snapshots and geography remain **Unverified — check before build**. A source being available does not verify a rule or an estimate.
- Do not refresh a plan or open `/plan` in a new tab: answers and results are held in memory. Re-enter through the landing-page sample selector after a reload.

## Five-minute run of show

| Time | Operator action | Presenter words / point to land |
| --- | --- | --- |
| 0:00–0:30 | Landing page: point to “Which three should I claim first?” and Jamie's sample card. | “Jamie is 24, a single parent in Glasgow, working about 20 hours a week. The problem is deciding which claims to tackle first when awards interact. Unclaimed compares feasible combinations and gives a short action order. These are synthetic examples and every figure is an estimate.” |
| 0:30–1:00 | Scroll to “Or look around with a sample household”; leave Jamie selected. Click **See the sample plan**, then **View the sample plan** on `/checking`. | “This goes through our assessment API. The sample runs through recorded calculations. Its action order and source evidence come from the same API we can inspect in the interactive docs.” |
| 1:00–1:50 | Jamie plan: show headline, then steps 1–3. | “Universal Credit first; Scottish Child Payment is conditional on a qualifying award, not merely an application. The single person discount reduces a bill. The next-12-month range counts timing and interactions; it is not simply three independent annual estimates added up. The cards show effort, waiting time and ongoing duties.” |
| 1:50–2:25 | Scroll to **What we compared** and **Why not Council Tax Reduction?** | “We compared 15 feasible combinations, including doing nothing. CTR is unknown, not zero: an independent check found problems in the model's Scottish calculation, so we withhold that estimate. We explain what could not be valued rather than inflate the total.” |
| 2:25–3:00 | Click **Source status**. Show a rule source, PolicyEngine, and the Scottish Government/Ofcom status rows; close the overlay. | “These are distinct inputs: official eligibility rules, Scottish council-tax data and Ofcom tariff data, with PolicyEngine as calculation provider. Availability and verification are separate. Dates, versions, attribution and missing metadata are visible. Some comparison references are still missing; we show that gap.” |
| 3:00–3:40 | Return to `/` using the Unclaimed header; select Alex, click **See the sample plan**, then **View the sample plan**. | “Same engine, different answer. Alex is 20, a full-time student sharing with another student. Only two actions survive: council tax exemption and free bus travel. Zero residual council tax means no extra CTR saving; UC student exclusions and exceptions are checked before money is counted. We do not invent a third action.” |
| 3:40–4:10 | Alex: open **Why this?** for council tax exemption; point to household facts, rule conditions and jurisdiction, then close. | “The explanation connects the supplied household to the rule, its effective dates, evidence and version. The council still decides. Bus savings have no invented pound value and are excluded from the headline.” |
| 4:10–4:35 | Show the prepared provider-off response, clearly labelled **recorded failure example**. Point to `errors`, surviving action and `degraded`. | “If the calculator fails, independent rule results survive. This recorded provider-off case retains Jamie's discount and removes model-dependent amounts. If nothing independent remains, the API returns an error instead of a fabricated plan.” |
| 4:35–5:00 | Return to the app's free-advice links and estimate notice. | “The core path is deterministic: experience, decision and integration layers; a documented API; validated inputs and tested failure paths. No LLM decides eligibility or submits claims. Jamie leaves knowing what to check first, what depends on what, and where to get help with what we could not verify.” |

## Three-minute cut

| Time | Keep |
| --- | --- |
| 0:00–0:25 | Jamie's problem, synthetic disclosure and estimate notice. |
| 0:25–1:10 | Jamie sample → checking → plan; UC → conditional SCP → discount. |
| 1:10–1:40 | “What we compared”: 15 combinations, CTR withheld, unknown is not zero. |
| 1:40–2:05 | Source status: distinct sources and visible verification limits. |
| 2:05–2:35 | Alex sample: two actions; exemption removes residual liability; no forced third claim. |
| 2:35–3:00 | Recorded provider-off response, deterministic architecture and advice handoff. |

Cut the Why drawer and detailed amounts first. Do not cut the synthetic disclosure, conditional award wording or missing-value explanation. Keep Q&A outside the timer.

## Operator walkthrough and observed checkpoints

Manually checked on 18 October 2026 with the T3 collaborative browser against the already-running Docker app at `http://localhost:3000`. Documentation was prepared against `origin/main` at `786eb05`; the running image's exact commit was not independently attested. These are rehearsal observations, not an automated end-to-end test or evidence of source correctness. Re-run them on the final deployed build.

1. **Jamie:** `/` → Jamie radio (selected by default) → **See the sample plan** → `/checking` with “The sample plan is ready” → **View the sample plan** → `/plan`. The plan displayed **£10,228.70–£10,875.10** for the next 12 months, UC **£8,862.23–£9,256.10**, conditional SCP **£1,043.40–£1,269.00**, and single person discount **£323.07–£350.00**. Read the screen if final figures change; do not promise these amounts. The sample uses an illustrative £1,400 bill and does not select council-tax band B, so do not describe it as the separate band-B fixture.
2. **Jamie comparisons:** “What we compared” displayed 15 feasible combinations; broadband and CTR had unknown value. CTR carried the independent-check explanation and unresolved diagnostic. Missing comparison evidence references were explicitly reported. Do not claim a measured pound difference for these unknown-valued alternatives.
3. **Sources:** **Source status** opened `/plan/sources` over the plan. It showed official rule verification separately from service health, PolicyEngine 2.135.3 as “Not known”, Scottish Government and Ofcom snapshots as “Available”, and synthetic geography as “Not known”. Closing returns to the plan. Do not navigate to external source/application sites during the timed slot.
4. **Alex:** use the header's Unclaimed link to `/`; select **Alex, 20 — Same engine, different answer**, then the same two sample buttons. The banner named Alex. `/plan` displayed **Two things to check first**: exemption **£1,292.30–£1,400.00** and Young Persons' Free Bus Travel with unknown value. Residual liability and CTR were zero; UC exclusion appeared under “Why some support isn't here”. Four feasible combinations were reported.
5. **Alex trace:** **Why this?** for council tax exemption opened `/plan/why/council-tax-relief`. The drawer showed both adults' student facts, the all-student exemption condition, Glasgow jurisdiction, 2026/27 rule dates, verification limits and version details. **Back to my plan** or its close control returns to the plan.

The fresh manual-intake/question journey, answer-driven reordering and provider-off browser switch were **not rechecked in this rehearsal**. Do not add them to the timed promise without a separate rehearsal. The deployment operator separately confirmed Alex and the **Save as PDF** button after the final web rollout, Jamie on the preceding build using the same API, and a successful student question API response. Optionally show that button after the timed run: it opens the browser print dialog, where the user can choose Save as PDF; it is not an automatic download. The print/save interaction itself was not verified in this rehearsal. Existing [question/source browser evidence](qa/source-question-fidelity/README.md) covers an earlier question/failure pass; it does not establish the final deployment's behaviour.

The demo header’s **API docs** link opens Swagger at `/api/docs`. Expand **GET /v1/entitlements**, choose **Try it out**, then **Execute** to show a live response without entering household data. `/api/openapi.json` is the canonical contract with a server URL relative to the hosted web origin.

## Mapping to the graded brief

The [compliance register](brief-compliance.md) remains the full checklist and records unresolved evidence. This is a presentation map, not a declaration that every grading gate is met.

| Brief requirement | Demo evidence / supporting artifact | Honest boundary |
| --- | --- | --- |
| Named user and a clearer decision | Jamie; ordered claims, conditional SCP, “Why not CTR?” | No measured user-comprehension result is claimed. |
| Two distinct sources, reconciled rather than listed | Sources overlay; official rules, Scottish Government band data, Ofcom offers; [source register](data-sources.md) | Sample bill comes from supplied facts; unknown broadband value is not demonstrated as a saving. Fixture replay is not live data collection. |
| Normalisation, comparison and trade-offs | First-year portfolio; 15 combinations; prerequisite order; Alex's liability/exclusion gates | Uncalibrated expected values remain unknown; comparison references and CTR amounts have explicit gaps. |
| API-first and three layers | [OpenAPI](../api/openapi.yaml), [architecture](architecture.md), experience → decision → integration call path | Browser rehearsal is manual; there is no claimed automated browser-to-API integration suite. |
| Engineering and reproducibility | [CI workflows](../.github/workflows), [backend tests/run](../services/README.md), [frontend checks](../apps/web/README.md), [Compose](../compose.yaml) | Show actual current CI if asked; this docs-only task did not rerun application suites. |
| Cohesive accessible experience and evidence | Sample labels, plain action order, native evidence overlays, advice and limitation notices | This rehearsal is not a WCAG audit or user-testing sign-off. |
| Resilience to slow/bad/unavailable data | Recorded provider-off envelope; surviving independent result; [failure tests](../services/tests/test_api.py) | The scripted failure segment is recorded evidence, not a live outage. |
| Responsible AI and human control | [Responsible AI](responsible-ai.md); deterministic rules, no LLM core dependency, awarding body decides | AI assisted documentation; upload/extraction and generative explanations are unbuilt stretch features. |

## Likely questions and short answers

**Why not just use a benefits calculator?** We compare feasible sets of up to three actions, enforce prerequisites and exclusive council-tax routes, and expose omissions and next steps. A calculator is one input; its result can be withheld when independent checks disagree.

**Is this an award or financial advice?** No. These are provisional estimates and official bodies decide. We never submit a claim. Complex cases go to Citizens Advice Scotland or UofG Money Advice. Application-time estimates are editorial and unvalidated.

**Why is everything degraded?** The current data has unresolved verification, and offline provider/geography health is unknown. Unknown health counts as degraded. Rule-pack sign-off did not verify every source. See the [review record](rule-review-glasgow-2026-27.md).

**Why withhold CTR?** The independent check found missing child applicable amounts/earnings disregards and incorrect treatment of Child Benefit in the model. The app keeps CTR unknown rather than publishing a known-disputed estimate. See [CTR validation](validation/ctr-independent-check.md).

**Does being a student always exclude UC?** No. Exception gates matter. Alex's bundled answers establish no applicable exception; student parents are a separate regression. Never generalise Alex's result to all students.

**Why only two actions for Alex?** Exemption removes council-tax liability, and UC is excluded for these facts. Free bus travel is actionable but has no fabricated saving. Three is a maximum, not a quota.

**What happens to private data?** Household state lives in memory and resets on reload or Start again. The offline setup uses synthetic geography. A separately configured live postcode resolver sends a postcode for council lookup; manual council selection is available. Do not claim all future/hosted processing is offline.

**Where is the AI?** AI assisted repository documentation. The product's core is deterministic and complete without an LLM; optional extraction and rewrites are future scope, with confirmation and verification requirements.

**Can it support everyone in Scotland?** Glasgow-first; elsewhere it can show UK/Scotland-wide support with missing local coverage disclosed. It is not a comprehensive national entitlement service or a production-ready advice tool.

## Failure fallbacks

| Failure | Operator action and exact disclosure |
| --- | --- |
| Hosted page/API unavailable | Switch to pre-warmed localhost sample. “The hosted instance is unavailable; this is the same offline demo using synthetic households and recorded calculations.” Do not spend the slot debugging hosting. |
| Sample returns a partial plan | Continue only with visible surviving actions and errors. “This provider/evidence could not be confirmed, so these missing amounts remain unknown.” Never replace unknowns with zero. |
| Provider-off moment not prepared | Show `jamie-response-pe-off.json` alongside the full fixture. “This is a recorded failure example, not a live source switch.” The surviving discount headline is £323.07–£350.00; UC/SCP amounts are omitted and `ADAPTER_ERROR` explains the calculation failure. |
| Complete failure, empty state or 429 | Respect the shown retry delay; retry once only. If it persists, show the checked-in full/empty/degraded fixtures from [demo handoff](demo-handoff.md), explicitly labelled recorded. A genuine 503 is not a zero-award answer. |
| Accidental refresh/reset | Return to `/` and load the sample again. Do not promise a saved session. If short on time, use the three-minute cut. |
| Source/application website cannot load | Keep the in-app rule and limitation visible, then refer to advice. Never improvise an application URL or claim external availability was verified. |
| Question about an unverified rule or unsupported household | State the evidence gap and open the source/review record after the timed slot. Do not infer eligibility, fabricate a saving or silently swap in a sample for the person's answers. |

Before presenting, the operator records the final URL/build, date, successful Jamie/Alex recheck and chosen failure format in the rehearsal notes. Pedro signs off wording; engineering and source owners answer their respective gaps.
