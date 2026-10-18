# Demo handoff (B4)

For Pedro (persona sign-off) and Abdu/Sophina (presentation). Everything runs offline with no keys.

## Run

Whole demo (API and web app) in one command, with Docker:

```
docker compose up --build             # http://localhost:3000; synthetic geography, recorded PolicyEngine fixtures
```

API only, without Docker:

```
cd services
uv sync --locked
uv run python scripts/serve.py        # 127.0.0.1:8000, synthetic geography, recorded PolicyEngine fixtures
```

Only the bundled profiles work in `offline_demo` mode (Jamie, Alex and the other personas in `decision/profiles.py`). `G12 8QQ` resolves to Glasgow City.

## Health walkthrough

`GET /v1/sources/health` lists each source with `status`, `checked_at` and `version`. `degraded` is true if any listed source (PolicyEngine, the two snapshots, geography) is not `available`; **`unknown` counts as degraded**. A GOV.UK freshness outage on its own never sets it. In the offline demo expect `degraded: true`: the PolicyEngine fixture provider and synthetic geography report `unknown`.

## Omission walkthrough

1. Jamie, full plan: `data/fixtures/jamie-response-full.json`. Every entitlement carries provenance and a `degraded: true` envelope until the review issues close.
2. Jamie with PolicyEngine off: `jamie-response-pe-off.json`. Model-estimated amounts are omitted rather than guessed, and the response says so.
3. Alex: `alex-response.json`. Rule-based results only, no PolicyEngine provenance.
4. Empty / degraded: `jamie-response-degraded.json` and `jamie-response-empty.json` show what the UI receives on provider failure.

## Fixtures and CI

Consumer fixtures are generated: `uv run python scripts/build_consumer_fixtures.py`. `tests/test_consumer_fixtures.py` fails CI if they are stale. On Windows, regenerating may only change line endings; `git diff --ignore-cr-at-eol` should be empty.

## Open before sign-off

#11, #12 and #13 have merged and the consumer fixtures were regenerated with no content change. What remains is the two-person sign-off per rule and source: until it is recorded every `verification` stays `unverified_check_before_build` and responses stay `degraded: true`.
