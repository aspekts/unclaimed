import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { assess, isEnvelope, resolveCouncil, type Result } from "./api.ts";
import { councilSummary, lookupOutcome, normalisePostcode, POSTCODE_PATTERN, postcodeError, withCouncil } from "./council.ts";
import { intakeRequest } from "./draft-update.ts";
import { emptyDraft, toFacts } from "./facts.ts";
import { isResponseData } from "./response-shapes.ts";
import type { CouncilResolution } from "./types";

const openapi = JSON.parse(readFileSync(new URL("../../../api/openapi.yaml", import.meta.url), "utf8"));
const schemas = openapi.components.schemas;
const operation = openapi.paths["/v1/councils/resolve"].post;

const envelope = (data: unknown, errors: unknown[] = []) => ({
  data,
  errors,
  degraded: true,
  provenance: [],
  engine_version: null,
  snapshot_id: null,
});
const ok = (data: CouncilResolution, errors: { code: string; message: string; details: [] }[] = []): Result<CouncilResolution> => ({
  network: false,
  status: 200,
  envelope: envelope(data, errors) as never,
});
const failed = (status: number, retryAfterSeconds?: number): Result<CouncilResolution> => ({
  network: false,
  status,
  envelope: envelope(null, [{ code: "X", message: "x", details: [] }]) as never,
  ...(retryAfterSeconds === undefined ? {} : { retryAfterSeconds }),
});

test("client-side postcode check is the OpenAPI pattern, after normalising case and spacing", () => {
  const request = schemas.CouncilResolveRequest.properties.postcode;
  assert.equal(POSTCODE_PATTERN.source, request.pattern);
  assert.equal(normalisePostcode(" g12  8qq "), "G12 8QQ");
  assert.equal(normalisePostcode("eh11yz"), "EH1 1YZ");
  assert.equal(normalisePostcode("G128QQ"), "G12 8QQ");
  for (const valid of ["G12 8QQ", "g128qq", " EH1 1YZ", "sw1a1aa", "M1 1AE"]) {
    assert.equal(postcodeError(valid), undefined, valid);
    const sent = normalisePostcode(valid);
    assert.ok(sent.length >= request.minLength && sent.length <= request.maxLength, valid);
  }
  assert.equal(postcodeError("  "), "Enter your postcode, or choose your area instead");
  for (const invalid of ["G12", "12 8QQ", "G12 8Q", "Glasgow", "G12 8QQQ", "G12-8QQ", "GGG12 8QQ"])
    assert.equal(postcodeError(invalid), "Enter a full postcode, like G12 8QQ", invalid);
});

test("CouncilResolution guard accepts the OpenAPI examples and rejects each broken member", () => {
  const examples = Object.values(operation.responses["200"].content["application/json"].examples) as { value: { data: unknown } }[];
  assert.ok(examples.length >= 2);
  for (const { value } of examples) {
    assert.equal(isEnvelope(value), true);
    assert.equal(isResponseData("/councils/resolve", value.data), true);
  }
  const schema = schemas.CouncilResolution;
  assert.deepEqual(schema.required, ["council", "supported", "manual_selection_required"]);
  assert.deepEqual(schema.properties.council.enum, ["GLASGOW_CITY", "OTHER", "UNKNOWN"]);
  const valid = { council: "OTHER", supported: false, manual_selection_required: true };
  for (const key of schema.required as string[]) {
    const missing: Record<string, unknown> = { ...valid };
    delete missing[key];
    assert.equal(isResponseData("/councils/resolve", missing), false, `${key} missing`);
    for (const wrong of [null, 1, "true", {}])
      assert.equal(isResponseData("/councils/resolve", { ...valid, [key]: wrong }), false, `${key}: ${JSON.stringify(wrong)}`);
  }
  assert.equal(isResponseData("/councils/resolve", { ...valid, council: "Glasgow City" }), false);
  assert.equal(isResponseData("/councils/resolve", { ...valid, council: "SCOTLAND" }), false);
});

test("lookup outcomes: Glasgow and OTHER resolve, no match and outages fall back to choosing", () => {
  assert.deepEqual(lookupOutcome(ok({ council: "GLASGOW_CITY", supported: true, manual_selection_required: false })), { kind: "found", council: "GLASGOW_CITY" });
  // OTHER also asks for manual selection, but the facts only need the enum.
  assert.deepEqual(lookupOutcome(ok({ council: "OTHER", supported: false, manual_selection_required: true })), { kind: "found", council: "OTHER" });
  assert.deepEqual(lookupOutcome(ok({ council: "UNKNOWN", supported: false, manual_selection_required: true })), { kind: "unmatched" });
  assert.deepEqual(
    lookupOutcome(ok({ council: "UNKNOWN", supported: false, manual_selection_required: true }, [{ code: "SOURCE_UNAVAILABLE", message: "Request could not be completed.", details: [] }])),
    { kind: "unavailable" },
  );
  assert.equal(lookupOutcome(failed(422)).kind, "invalid");
  for (const status of [400, 413, 415, 500, 503]) assert.deepEqual(lookupOutcome(failed(status)), { kind: "unavailable" }, String(status));
  assert.deepEqual(lookupOutcome({ network: true }), { kind: "unavailable" });
  assert.deepEqual(lookupOutcome({ network: true, invalid: true }), { kind: "unavailable" });
  assert.deepEqual(lookupOutcome(failed(429)), { kind: "rate" }, "no invented wait");
  const before = Date.now();
  const rate = lookupOutcome(failed(429, 30));
  assert.equal(rate.kind, "rate");
  assert.ok(rate.kind === "rate" && rate.retryUntil! >= before + 30_000);
});

test("resolveCouncil posts the postcode in the body only, and its 429 pauses the shared POST bucket", async (t) => {
  const original = globalThis.fetch;
  let now = 5_000_000;
  t.mock.method(Date, "now", () => now);
  t.after(() => {
    globalThis.fetch = original;
  });
  const calls: { url: string; init?: RequestInit }[] = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init });
    return new Response(JSON.stringify(envelope({ council: "GLASGOW_CITY", supported: true, manual_selection_required: false })));
  };
  const result = await resolveCouncil("G12 8QQ");
  assert.equal(lookupOutcome(result).kind, "found");
  assert.equal(calls[0].url, "/api/v1/councils/resolve");
  assert.equal(calls[0].init?.method, "POST");
  assert.equal(calls[0].init?.body, JSON.stringify({ postcode: "G12 8QQ" }));

  globalThis.fetch = async () =>
    new Response(JSON.stringify({ ...envelope(null, [{ code: "RATE_LIMITED", message: "Slow down", details: [] }]), degraded: false }), {
      status: 429,
      headers: { "Retry-After": "20" },
    });
  assert.equal((await resolveCouncil("G12 8QQ")).network, false);
  let fetched = false;
  globalThis.fetch = async () => {
    fetched = true;
    return new Response("{}");
  };
  const paused = await assess("live", toFacts(emptyDraft(), []));
  assert.equal(fetched, false, "the API draws resolve and assessments from one stricter bucket");
  assert.ok(!paused.network && paused.status === 429 && paused.retryAfterSeconds === 20);
  now += 21_000;
});

test("the postcode never reaches the draft, the facts or the assessment request", async (t) => {
  const postcode = "G12 8QQ";
  const original = globalThis.fetch;
  t.after(() => {
    globalThis.fetch = original;
  });
  const bodies: string[] = [];
  globalThis.fetch = async (url, init) => {
    bodies.push(`${String(url)} ${String(init?.body ?? "")}`);
    return String(url).endsWith("/councils/resolve")
      ? new Response(JSON.stringify(envelope({ council: "GLASGOW_CITY", supported: true, manual_selection_required: false })))
      : new Response(JSON.stringify(envelope(null)), { status: 503 });
  };
  const outcome = lookupOutcome(await resolveCouncil(normalisePostcode("g128qq")));
  assert.equal(outcome.kind, "found");
  let draft = emptyDraft();
  if (outcome.kind === "found") draft = withCouncil(draft, outcome.council, "postcode");
  Object.assign(draft.people[0], { age: "24", student: "no", earningsUnknown: true });
  Object.assign(draft, { rentUnknown: true, councilTaxUnknown: true, savingsUnknown: true });
  const facts = intakeRequest({ draft, committedFacts: "", followUps: { byId: {}, path: [], cursor: null, last: null } }).facts;
  await assess("live", facts);

  const leaks = (text: string) => /G12|8QQ/i.test(text);
  assert.deepEqual([draft.council, draft.councilSource], ["GLASGOW_CITY", "postcode"]);
  assert.equal(leaks(JSON.stringify(draft)), false, "draft");
  assert.equal(Object.keys(draft).some((k) => /postcode/i.test(k)), false, "draft keys");
  assert.equal(leaks(JSON.stringify(facts)) || /postcode/i.test(JSON.stringify(facts)), false, "facts");
  assert.equal(bodies.length, 2);
  assert.ok(bodies[0].includes(postcode), "only the resolve request carries it");
  assert.equal(leaks(bodies[1]) || /postcode/i.test(bodies[1]), false, "assessment request");
  assert.equal(councilSummary(draft), "Glasgow City, from your postcode");
});

test("the council step keeps the postcode out of storage, URLs and logs", () => {
  const page = readFileSync(new URL("../app/check/council/page.tsx", import.meta.url), "utf8");
  for (const banned of [/sessionStorage/, /localStorage/, /console\./, /searchParams|URLSearchParams|\?postcode/, /router\.(push|replace)\([^)]*postcode/])
    assert.doesNotMatch(page, banned);
});

test("review text names the council and how it was found, never a postcode", () => {
  const d = emptyDraft();
  assert.equal(councilSummary(d), null);
  assert.equal(councilSummary(withCouncil(d, "OTHER", "postcode")), "Outside Glasgow City, from your postcode");
  assert.equal(councilSummary(withCouncil(d, "GLASGOW_CITY", "manual")), "Glasgow City");
  assert.equal(councilSummary(withCouncil(d, "OTHER", "manual")), "Somewhere else in Scotland");
  assert.equal(councilSummary(withCouncil(d, "UNKNOWN", "manual")), null, "shown as the Not sure tag");
});
