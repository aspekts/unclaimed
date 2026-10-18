# apps/web

Experience layer: accessible intake, ranked action plan and evidence views. It calls only the Unclaimed API and has no provider or eligibility logic. It is a Next.js App Router app using CSS Modules, with [DESIGN.md](../../DESIGN.md) tokens in `app/globals.css`. The layout follows `docs/Unclaimed prototype.html`, except the landing page (`/`), which was released from it on 18 October 2026 (see DESIGN.md › Landing).

## Run

```sh
cd services && uv sync && uv run uvicorn decision.app:app --port 8000   # API
cd apps/web && npm install && npm run dev                               # http://localhost:3000
```

The browser only talks to its own origin. `next.config.ts` rewrites `/api/v1/*` to `UNCLAIMED_API_URL`. The API has no CORS, and the browser makes no direct provider calls.

`UNCLAIMED_API_URL` is the API origin, without `/v1`, for example `https://api.example.org`. Next writes the rewrite into the build output, so the value present at `next build` is the one `next start` uses:

- `npm run dev` defaults to `http://localhost:8000` when it is unset.
- `npm run build` fails when it is unset, so a deployment can't silently proxy to localhost. For a local production build, run `UNCLAIMED_API_URL=http://localhost:8000 npm run build` or put the variable in `.env.local`, which is gitignored.

The API rate-limits each client address. Behind this proxy, every browser shares the Next server's address. The rewrite passes an incoming `X-Forwarded-For` through but doesn't add one. For per-browser limits, put a proxy in front of Next that appends the client address, and run the API with `UNCLAIMED_TRUST_PROXY=1`.

## Checks

`npm run lint`, `npx tsc --noEmit`, `npm run build` and `npm test`. The tests run `.ts` files through `node --test` with Node's built-in type stripping, so they need Node 22.18 or later (`engines`). CI uses the version in `.nvmrc` (24). On a fresh checkout, run `npx next typegen` (or a build) before `tsc`, because `next-env.d.ts` and the route types are generated. `.github/workflows/web.yml` runs all of these on changes to `apps/web`, `api/openapi.yaml` or `data/fixtures`. They cover:

- the fact mapping and money bounds
- the envelope guard, `Retry-After` handling and request-error mapping
- follow-up answer invalidation
- plan copy and the "what you told us" playback
- a contract test that checks every `data/fixtures` response against the response guards and `api/openapi.yaml`, and breaks each contract member in turn to check that the guards reject it

## Screens and API wiring

| Route | Prototype | API |
| --- | --- | --- |
| `/` | Start, sample households | sample → `POST /v1/assessments` with `mode: offline_demo` and exact profile facts (`lib/samples.ts`) |
| `/check/council` | Intake step 1: postcode, or choose the council | `POST /v1/councils/resolve` with the postcode in the body only; manual choice on no match or outage |
| `/check/household` … `/check/support` | Intake steps 2–4, error state | none (client validation mirrors the schema bounds) |
| `/check/questions` | A few more questions | `POST /v1/questions/next` loop; "Not sure" → `skipped_question_ids` |
| `/check/review` | Check your answers | none |
| `/checking` | Checking, "can't show your plan" | `POST /v1/assessments` with `mode: live` and `consent_hosted_calculation: false` |
| `/plan` | Plan, partial results, Alex | renders the assessment envelope; `errors[]` non-empty → partial banner |
| `/plan/why/[id]` | Why this? drawer | `GET /v1/rules/{id}` for each `rule_ids` entry |
| `/plan/sources` | Source status | `GET /v1/sources/health` |
| Start again (every header) | Start again? | none; clears in-memory state |

Entitlement names come from `GET /v1/entitlements`, with fallbacks in `lib/copy.ts`.

## Privacy

Facts, answers and results live only in React state (`lib/store.tsx`). Nothing goes in the URL, localStorage or logs. Reloading or choosing Start again clears everything. Editing facts invalidates the displayed plan and rechecks all follow-ups with the engine. Only answers reported as stale are dropped; independent answers survive. A dropped question is re-asked empty if it becomes relevant again. Back and unchanged Continue use the cached question path, and Review provides an Edit link for each answer.

## Not built yet

- **Hosted-calculator consent (prototype S14):** the backend keeps hosted PolicyEngine disabled (ADR 0007).


## Non-assessment contract audit (18 October 2026)

Compared `origin/main` OpenAPI 0.3.0 with PR #22 (`feat/decision-impact-questions`, 0.4.0) and PR #23 (`feat/trade-off-explanations`). Checked-in test snapshots in `lib/contract-fixtures` pin the two pending contracts; they are test inputs, not a second production schema. All existing consumer fixtures and both pending variants are exercised by `contract.test.ts`. Assessment fields remain owned by the assessment fidelity thread.

“Retained” means the API client returns the complete field unchanged, although the named UI does not display it. This distinguishes an intentional presentation omission from a field discarded by parsing.

| Endpoint / fields | Before | Validation and UI after this change |
| --- | --- | --- |
| All: `data`, `errors[].code/message/details[].path/message`, `degraded`, `provenance`, `engine_version`, `snapshot_id` | Envelope types checked; sources page discarded everything except data | Envelope retained; checking and sources show degraded flag and backend error messages/details. Paths remain for inline intake errors. Engine/snapshot retained; assessment footer displays versions. |
| `/questions/next`: `complete`, `question` | Checked, controls next step | Checked; complete/null ends questions; backend sequence preserved |
| Question: `id`, `prompt`, `why` | Checked and displayed/stored | Same; why remains visible |
| Question: `answer_type`, `choices`, `can_skip` | Checked and controls answer/skip | Same; no sorting or impact calculation |
| Question: `unit`, `minimum`, `maximum` | Optional, checked; input bounds and unit conversion | Same; absent/null remains unknown |
| Question (#22): `decision_impact`, `impact_note` | Unchecked, silently undisplayed | Required since contract 0.5.0; strict enum/string. Quiet text label and verbatim note below why |
| `/sources/health`: `sources[].source_id` | Checked, health rows only | Checked; union of assessment sources/provenance, health IDs/provenance and catalogue sources/provenance; unknown IDs appear verbatim |
| Health: `status`, `checked_at`, `version` | Checked and displayed | Same; plain availability labels, missing values explicitly stated; every observation retained |
| Shared Source: `id`, `url` | Checked; sources view dropped metadata | Checked; identity and safe external link/reference shown |
| Source: `last_checked_at`, `effective_from`, `effective_to` | Checked; sources view dropped dates | Checked and shown separately, never treated as retrieved dates |
| Source: `verification`, `badge` | Checked; sources view dropped evidence status | Checked and displayed with plain explanations for model estimate, curated official rule, stale, synthetic and conflict |
| Source: `licence`, `role` | Optional checked; sources view dropped | Checked and displayed. Required attribution from `docs/attribution.md`, including Ofcom copyright (not OGL), PolicyEngine AGPL, and postcode acknowledgements when reported |
| `/entitlements`: `entitlements[].id`, `name`, `scope` | Checked; names displayed, scope retained | Same; names also identify source use |
| Entitlement: `method`, `required_inputs`, `rule_ids`, `source_ids`, `verification` | Unchecked and absent from consumer types | All required and checked; source_ids connects catalogue evidence to entitlement names. Others retained for consumers, not displayed in sources |
| Catalogue: `sources` | Checked but unused | Every source appears in sources view, including entries absent from health/assessment |
| `/rules/{id}`: `id`, `version`, `jurisdiction`, `effective_from`, `effective_to`, `predicates`, `explanation_template`, `sources`, `verification` | Checked; why view displays explanation/evidence metadata | Checked and retained; why UI owned by assessment thread |
| Rule: `exclusive_group`, `prerequisite_ids`, `affected_amounts`, `value_base` | Unchecked and absent from consumer types | All required and checked; retained. Why UI presentation remains assessment thread scope |
| `/councils/resolve`: `council`, `supported`, `manual_selection_required` | Client and guard absent at this base | Schema examples validated. Client, guard and UI belong to postcode thread; this PR does not duplicate them. Shared POST rate-limit bucket includes this route |

The owned Question, Source, Catalogue, Entitlement, Rule and SourceHealth objects reject unknown properties as specified by OpenAPI. Assessment guards deliberately retain additional contract fields for the other thread, including PR #23 trade-offs.

Contract gaps / integration questions:

- Source has no publisher/title/purpose field. Known IDs use documented titles/purposes; use is linked through action and catalogue `source_ids`. Unknown IDs remain visible with “Purpose not supplied”.
- Neither Source nor SourceHealth supplies `retrieved_at` or a per-source failure reason. Check timestamps are labelled as checks. Envelope errors are shown verbatim without assigning them speculatively to individual sources.
- A response can be `degraded: true` with `errors: []` (the current real backend does this for unverified data). We explicitly state that no reason was supplied. No reason or zero amount is invented.
- `/sources/health` can report a source without evidence metadata. Such entries remain visible with unavailable metadata stated plainly.
- #22 impact fields are required since contract 0.5.0, and the frontend now rejects their absence. #23 assessment validation/rendering belongs to the assessment thread.
- Full OpenAPI format assertions and cross-field assessment invariants remain backend responsibilities; frontend structural guards are not a replacement for backend validation.

Browser evidence and reproducible QA setup: [questions and sources verification](../../docs/qa/source-question-fidelity/README.md).

## Demo API documentation

`/api/docs` (Swagger), `/api/redoc` and `/api/openapi.json` proxy to the backend’s canonical contract documentation. The schema uses a relative server so Try it out stays on the same web origin. The plan leads with actions; source review details are available in the evidence disclosures instead of repeated banners. Sample labels, unknown values and genuine request failures remain visible.
