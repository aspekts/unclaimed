import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { assess, entitlements, isEnvelope, nextQuestion, parseRetryAfter, rule, sourcesHealth } from "./api.ts";
import { isResponseData } from "./response-shapes.ts";
import { emptyDraft, toFacts } from "./facts.ts";

const envelope = () => ({
  data: null,
  errors: [{ code: "UNAVAILABLE", message: "Unavailable", details: [] }],
  degraded: true,
  provenance: [],
  engine_version: null,
  snapshot_id: null,
});

test("envelope guard requires all six fields and validates error and provenance members", () => {
  assert.equal(isEnvelope(envelope()), true);
  assert.equal(isEnvelope({ ...envelope(), data: {} }), true);
  for (const key of Object.keys(envelope())) {
    const value: Record<string, unknown> = envelope();
    delete value[key];
    assert.equal(isEnvelope(value), false, key);
  }
  for (const value of [
    null,
    [],
    { errors: [] },
    { ...envelope(), data: "bad" },
    { ...envelope(), degraded: 0 },
    { ...envelope(), engine_version: 1 },
    { ...envelope(), snapshot_id: {} },
    { ...envelope(), errors: [{}] },
    { ...envelope(), errors: [{ code: "INVALID_REQUEST", message: "bad", details: [{ message: "bad" }] }] },
    { ...envelope(), provenance: [{}] },
    { ...envelope(), unexpected: true },
    { ...envelope(), errors: [{ code: "INVENTED", message: "bad", details: [] }] },
    { ...envelope(), errors: [{ code: "UNAVAILABLE", message: "bad", details: [], unexpected: true }] },
  ])
    assert.equal(isEnvelope(value), false);
});

test("Retry-After supports only non-negative safe integer seconds", () => {
  assert.equal(parseRetryAfter("30"), 30);
  assert.equal(parseRetryAfter(" 0 "), 0);
  for (const value of [null, "", "-1", "1.5", "NaN", "Infinity", "9007199254740992", "Wed, 21 Oct 2026 07:28:00 GMT"])
    assert.equal(parseRetryAfter(value), undefined);
});

test("client distinguishes network failures and invalid response bodies, preserves paths and rate limits requests", async (t) => {
  const original = globalThis.fetch;
  let now = 1000;
  t.mock.method(Date, "now", () => now);
  t.after(() => {
    globalThis.fetch = original;
  });
  globalThis.fetch = async () => new Response(JSON.stringify({ errors: [] }));
  assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true, invalid: true });
  globalThis.fetch = async () => new Response(JSON.stringify({ ...envelope(), data: {} }));
  assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true, invalid: true });
  globalThis.fetch = async () => new Response("not JSON");
  assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true, invalid: true });
  globalThis.fetch = async () => {
    throw new TypeError("Failed to fetch");
  };
  assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true });
  const body = {
    ...envelope(),
    errors: [
      {
        code: "INVALID_REQUEST",
        message: "Check answers",
        details: [{ path: "/facts/rent_annual_pence", message: "is above the maximum" }],
      },
    ],
  };
  globalThis.fetch = async () => new Response(JSON.stringify(body), { status: 422 });
  const invalid = await assess("live", toFacts(emptyDraft(), []));
  assert.equal(invalid.network, false);
  if (!invalid.network) assert.deepEqual(invalid.envelope.errors[0].details, body.errors[0].details);
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return new Response(JSON.stringify(envelope()), { status: 429, headers: { "Retry-After": "30" } });
  };
  const limited = await nextQuestion("live", toFacts(emptyDraft(), []), []);
  assert.equal(limited.network, false);
  if (!limited.network) assert.equal(limited.retryAfterSeconds, 30);
  await nextQuestion("live", toFacts(emptyDraft(), []), []);
  assert.equal(calls, 1, "a repeated submission during Retry-After does not fetch");
  now += 30_001;
  await nextQuestion("live", toFacts(emptyDraft(), []), []);
  assert.equal(calls, 2, "requests resume after the supplied delay expires");
});

test("rate-limit pauses follow the API's per-client buckets, not the path or payload", async (t) => {
  const original = globalThis.fetch;
  let now = 1_000_000;
  t.mock.method(Date, "now", () => now);
  t.after(() => {
    globalThis.fetch = original;
  });
  const fetched: string[] = [];
  let status = 429;
  globalThis.fetch = async (input) => {
    fetched.push(String(input));
    return new Response(JSON.stringify(envelope()), { status, headers: { "Retry-After": "10" } });
  };
  const draft = emptyDraft();
  await nextQuestion("live", toFacts(draft, []), []);
  status = 503;
  // A different payload and a different expensive POST share the client's POST bucket.
  draft.rent = "500";
  const other = await nextQuestion("live", toFacts(draft, []), ["skipped"]);
  const assessment = await assess("live", toFacts(draft, []));
  assert.deepEqual(fetched, ["/api/v1/questions/next"]);
  for (const result of [other, assessment]) {
    assert.equal(result.network, false);
    if (!result.network) assert.deepEqual([result.status, result.retryAfterSeconds], [429, 10]);
  }
  // A POST's 429 may come from the stricter bucket only, so reads still go out.
  await entitlements();
  assert.deepEqual(fetched, ["/api/v1/questions/next", "/api/v1/entitlements"]);

  now += 10_001;
  fetched.length = 0;
  status = 429;
  // A refused GET means the general bucket is empty, which every request draws from.
  await sourcesHealth();
  status = 503;
  await assess("live", toFacts(draft, []));
  await rule("example");
  assert.deepEqual(fetched, ["/api/v1/sources/health"]);
  now += 10_001;
  await assess("live", toFacts(draft, []));
  assert.deepEqual(fetched, ["/api/v1/sources/health", "/api/v1/assessments"]);
});

test("all response fixtures satisfy the six-field envelope contract and assessment/error shapes", () => {
  const fixtures = new URL("../../../data/fixtures/", import.meta.url);
  for (const name of readdirSync(fixtures).filter((name) => name.endsWith(".json") && name !== "jamie-request.json" && !name.startsWith("questions-"))) {
    const value = JSON.parse(readFileSync(new URL(name, fixtures), "utf8"));
    assert.equal(isEnvelope(value), true, name);
    if (name === "jamie-response-empty.json") {
      assert.equal(value.data, null);
      assert.ok(value.errors.length > 0);
    } else {
      assert.equal(isResponseData("/assessments", value.data), true, name);
      assert.ok(value.data && typeof value.data === "object", name);
      assert.ok(Array.isArray(value.data.actions), name);
      assert.ok(Array.isArray(value.data.sources), name);
      assert.ok(Array.isArray(value.data.omitted_entitlement_ids), name);
      for (const key of ["lower_pence", "upper_pence"])
        assert.ok(
          value.data.headline[key] === null || Number.isSafeInteger(value.data.headline[key]),
          `${name}: ${key}`,
        );
    }
  }
});

test("manual facts and Jamie request only use OpenAPI Facts properties", () => {
  const schema = JSON.parse(readFileSync(new URL("../../../api/openapi.yaml", import.meta.url), "utf8"));
  const allowed = Object.keys(schema.components.schemas.Facts.properties);
  const request = JSON.parse(
    readFileSync(new URL("../../../data/fixtures/jamie-request.json", import.meta.url), "utf8"),
  );
  const d = emptyDraft();
  Object.assign(d, {
    council: "Glasgow City",
    rent: "600",
    councilTax: "1400",
    savings: "0",
    claimed: ["universal-credit"],
  });
  Object.assign(d.people[0], { age: "24", student: "unknown", earnings: "14000" });
  for (const facts of [request.facts, toFacts(d, [{ question_id: "example", value: null }])]) {
    for (const key of Object.keys(facts)) assert.ok(allowed.includes(key), key);
  }
});

test("502 HTML and other non-envelope error bodies mean unavailable; malformed success means invalid", async (t) => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  for (const status of [400, 502, 503]) {
    globalThis.fetch = async () => new Response("<html>Bad gateway</html>", { status, headers: { "Content-Type": "text/html" } });
    assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true });
    globalThis.fetch = async () => new Response(JSON.stringify({ message: "gateway failure" }), { status });
    assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true });
  }
  globalThis.fetch = async () => new Response("<html>Unexpected success</html>", { status: 200 });
  assert.deepEqual(await assess("live", toFacts(emptyDraft(), [])), { network: true, invalid: true });
});

test("non-assessment clients keep the complete envelope, encode rule IDs and honour cancellation", async (t) => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  const calls: { url: string; init?: RequestInit }[] = [];
  const controller = new AbortController();
  globalThis.fetch = async (input, init) => {
    calls.push({ url: String(input), init });
    return new Response(JSON.stringify(envelope()), { status: 503 });
  };
  const results = await Promise.all([
    entitlements(controller.signal), rule("a/b?c", controller.signal), sourcesHealth(controller.signal),
    nextQuestion("live", toFacts(emptyDraft(), []), ["kept-in-order", "another"], controller.signal),
  ]);
  assert.deepEqual(calls.map((call) => call.url), ["/api/v1/entitlements", "/api/v1/rules/a%2Fb%3Fc", "/api/v1/sources/health", "/api/v1/questions/next"]);
  for (const call of calls) {
    assert.equal(call.init?.cache, "no-store");
    assert.equal(call.init?.signal, controller.signal);
  }
  assert.deepEqual(JSON.parse(calls[3].init?.body as string).skipped_question_ids, ["kept-in-order", "another"]);
  for (const result of results) assert.ok(!result.network && result.status === 503 && result.envelope.errors[0].code === "UNAVAILABLE");
  globalThis.fetch = async () => { controller.abort(); throw new DOMException("Aborted", "AbortError"); };
  await assert.rejects(sourcesHealth(controller.signal), { name: "AbortError" });
});


test("partial error copy describes calculation, source and rate failures without deciding eligibility", async () => {
  const { partialResultImpact } = await import("./request-errors.ts");
  assert.match(partialResultImpact("ADAPTER_ERROR")!, /calculation provider/);
  assert.match(partialResultImpact("SOURCE_UNAVAILABLE")!, /source could not be used/);
  assert.match(partialResultImpact("RATE_LIMITED")!, /does not mean you do not qualify/);
  assert.equal(partialResultImpact("RULE_CONFLICT"), undefined);
});
