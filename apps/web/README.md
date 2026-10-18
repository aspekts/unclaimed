# apps/web

Experience layer: accessible intake, ranked action plan and evidence views. It calls only the Unclaimed API and has no provider or eligibility logic. It is a Next.js App Router app using CSS Modules, with [DESIGN.md](../../DESIGN.md) tokens in `app/globals.css`. The layout follows `docs/Unclaimed prototype.html`.

## Run

```sh
cd services && uv sync && uv run uvicorn decision.app:app --port 8000   # API
cd apps/web && npm install && npm run dev                               # http://localhost:3000
```

The browser only talks to its own origin. `next.config.ts` rewrites `/api/v1/*` to `UNCLAIMED_API_URL`, which defaults to `http://localhost:8000`. The API has no CORS, and the browser makes no direct provider calls.

## Checks

`npm run lint`, `npx tsc --noEmit`, `npm run build` and `npm test`. The tests use `node --test` with native type stripping. They cover:

- the fact mapping and money bounds
- the envelope guard, `Retry-After` handling and request-error mapping
- follow-up answer invalidation
- plan copy and the "what you told us" playback
- a contract test that checks every `data/fixtures` response against the response guards and `api/openapi.yaml`

## Screens and API wiring

| Route | Prototype | API |
| --- | --- | --- |
| `/` | Start, sample households | sample → `POST /v1/assessments` with `mode: offline_demo` and exact profile facts (`lib/samples.ts`) |
| `/check/council` … `/check/support` | Intake steps 1–4, error state | none (client validation mirrors the schema bounds) |
| `/check/questions` | A few more questions | `POST /v1/questions/next` loop; "Not sure" → `skipped_question_ids` |
| `/check/review` | Check your answers | none |
| `/checking` | Checking, "can't show your plan" | `POST /v1/assessments` with `mode: live` and `consent_hosted_calculation: false` |
| `/plan` | Plan, partial results, Alex | renders the assessment envelope; `errors[]` non-empty → partial banner |
| `/plan/why/[id]` | Why this? drawer | `GET /v1/rules/{id}` for each `rule_ids` entry |
| `/plan/sources` | Source status | `GET /v1/sources/health` |
| Start again (every header) | Start again? | none; clears in-memory state |

Entitlement names come from `GET /v1/entitlements`, with fallbacks in `lib/copy.ts`.

## Privacy

Facts, answers and results live only in React state (`lib/store.tsx`). Nothing goes in the URL, localStorage or logs. Reloading or choosing Start again clears everything. Editing any fact invalidates the follow-up answers and the displayed plan.

## Not built yet

- **Hosted-calculator consent (prototype S14):** the backend keeps hosted PolicyEngine disabled (ADR 0007).
- **Postcode lookup:** `POST /v1/councils/resolve` exists, but the prototype asks for the council only.
- **Web CI workflow.**
