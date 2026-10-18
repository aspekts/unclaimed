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
