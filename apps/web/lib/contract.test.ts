import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { isEnvelope } from "./api.ts";
import { isResponseData } from "./response-shapes.ts";

type Schema = {
  $ref?: string;
  type?: string | string[];
  required?: string[];
  properties?: Record<string, Schema>;
  additionalProperties?: boolean;
  items?: Schema;
  enum?: unknown[];
  const?: unknown;
  allOf?: Schema[];
  oneOf?: Schema[];
  minimum?: number;
  maximum?: number;
  minItems?: number;
  maxItems?: number;
  minLength?: number;
  maxLength?: number;
  pattern?: string;
};

const document = JSON.parse(readFileSync(new URL("../../../api/openapi.yaml", import.meta.url), "utf8"));
const schemas: Record<string, Schema> = document.components.schemas;

// The contract's structural vocabulary, read from the sole schema rather than copied field lists.
function check(value: unknown, schema: Schema, path: string): void {
  if (schema.$ref) return check(value, schemas[schema.$ref.split("/").at(-1)!], path);
  for (const part of schema.allOf ?? []) check(value, part, path);
  if (schema.oneOf) {
    const matches = schema.oneOf.filter((part) => {
      try {
        check(value, part, path);
        return true;
      } catch {
        return false;
      }
    });
    assert.equal(matches.length, 1, path);
  }
  if (schema.type) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type];
    const actual = value === null ? "null" : Array.isArray(value) ? "array" : typeof value;
    assert.ok(
      types.includes(actual) || (types.includes("integer") && Number.isSafeInteger(value)),
      `${path}: expected ${types}`,
    );
  }
  if (schema.enum) assert.ok(schema.enum.includes(value), `${path}: enum`);
  if ("const" in schema) assert.deepEqual(value, schema.const, `${path}: const`);
  if (value === null) return;
  if (typeof value === "number") {
    if (schema.minimum !== undefined) assert.ok(value >= schema.minimum, `${path}: minimum`);
    if (schema.maximum !== undefined) assert.ok(value <= schema.maximum, `${path}: maximum`);
  }
  if (typeof value === "string") {
    if (schema.minLength !== undefined) assert.ok(value.length >= schema.minLength, `${path}: minLength`);
    if (schema.maxLength !== undefined) assert.ok(value.length <= schema.maxLength, `${path}: maxLength`);
    if (schema.pattern) assert.match(value, new RegExp(schema.pattern), path);
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined) assert.ok(value.length >= schema.minItems, `${path}: minItems`);
    if (schema.maxItems !== undefined) assert.ok(value.length <= schema.maxItems, `${path}: maxItems`);
    if (schema.items) value.forEach((item, i) => check(item, schema.items!, `${path}/${i}`));
  } else if (typeof value === "object") {
    const record = value as Record<string, unknown>;
    for (const key of schema.required ?? []) assert.ok(key in record, `${path}/${key}: required`);
    for (const [key, member] of Object.entries(record)) {
      const property = schema.properties?.[key];
      if (property) check(member, property, `${path}/${key}`);
      else assert.notEqual(schema.additionalProperties, false, `${path}/${key}: unknown property`);
    }
  }
}

test("every fixture matches its OpenAPI request, assessment or fatal-error shape", () => {
  const fixtures = new URL("../../../data/fixtures/", import.meta.url);
  for (const name of readdirSync(fixtures).filter((name) => name.endsWith(".json"))) {
    const value = JSON.parse(readFileSync(new URL(name, fixtures), "utf8"));
    const schema =
      name.startsWith("questions-") ? "NextQuestionEnvelope" : name === "jamie-request.json"
        ? "AssessmentRequest"
        : name === "jamie-response-empty.json"
          ? "ErrorEnvelope"
          : "AssessmentEnvelope";
    if (schema !== "AssessmentRequest") assert.equal(isEnvelope(value), true, name);
    check(value, schemas[schema], name);
    if (schema === "NextQuestionEnvelope") assert.equal(isResponseData("/questions/next", value.data), true, name);
    if (schema === "AssessmentEnvelope") assert.equal(value.data === null || isResponseData("/assessments", value.data), true, name);
  }
});

const resolve = (schema: Schema): Schema =>
  schema.$ref ? resolve(schemas[schema.$ref.split("/").at(-1)!]) : schema;
const nonNull = (schema: Schema) => resolve(schema).type !== "null";
const violates = (value: unknown, schema: Schema) => {
  try {
    check(value, schema, "");
    return false;
  } catch {
    return true;
  }
};

// One of every member: each optional property present, each array with one item.
function sample(schema: Schema): unknown {
  schema = resolve(schema);
  if (schema.oneOf) return sample(schema.oneOf.find(nonNull)!);
  if ("const" in schema) return schema.const;
  if (schema.enum) return schema.enum.find((value) => value !== null);
  const type = [schema.type ?? "object"].flat().find((t) => t !== "null");
  if (type === "object")
    return Object.fromEntries(Object.entries(schema.properties ?? {}).map(([key, member]) => [key, sample(member)]));
  if (type === "array") return [sample(schema.items!)];
  if (type === "integer" || type === "number") return schema.minimum ?? 1;
  if (type === "boolean") return true;
  return "x";
}

// Contract members the UI doesn't read. They are absent from types.ts, so code can't reach
// them without a type error, and the guards deliberately let them drift.
const UNREAD = new Set([
  "Assessment/earnings_scenarios",
  "Assessment/ranking/objective",
  "Assessment/actions/*/expected_first_year_value_pence",
  "Assessment/actions/*/base_scenario_first_year_value_pence",

]);
const unread = (path: string) => [...UNREAD].some((p) => path === p || path.startsWith(`${p}/`));

type Mutation = { path: string; apply: (value: unknown) => unknown; violation: (schema: Schema) => boolean };
const WRONG = [null, true, 1, 1.5, "not-in-the-enum", [], {}];

// Every way to break one member's presence, type, nullability or enum, found by walking the schema.
function* mutations(value: unknown, schema: Schema, path: string): Generator<Mutation> {
  schema = resolve(schema);
  if (schema.oneOf) schema = resolve(schema.oneOf.find((part) => !violates(value, part))!);
  // A const's wording is display copy, not structure, so only a different type breaks it.
  const wording = (wrong: unknown) => "const" in schema && typeof wrong === typeof schema.const;
  for (const wrong of WRONG)
    if (violates(wrong, schema) && !wording(wrong)) yield { path, apply: () => wrong, violation: () => true };
  if (Array.isArray(value) && schema.items) {
    for (const inner of mutations(value[0], schema.items, `${path}/*`))
      yield { ...inner, apply: (v) => [inner.apply((v as unknown[])[0])] };
  } else if (value && typeof value === "object" && schema.properties) {
    for (const [key, member] of Object.entries(schema.properties)) {
      const at = `${path}/${key}`;
      const record = value as Record<string, unknown>;
      if (schema.required?.includes(key))
        yield {
          path: at,
          apply: (v) => Object.fromEntries(Object.entries(v as object).filter(([k]) => k !== key)),
          violation: () => true,
        };
      for (const inner of mutations(record[key], member, at))
        yield { ...inner, apply: (v) => ({ ...(v as object), [key]: inner.apply((v as Record<string, unknown>)[key]) }) };
    }
  }
}

test("response guards reject every presence, type, null and enum break of the members the UI reads", () => {
  const endpoints: [string, string][] = [
    ["/assessments", "Assessment"],
    ["/questions/next", "NextQuestion"],
    ["/entitlements", "Catalogue"],
    ["/rules/example", "Rule"],
    ["/sources/health", "SourceHealth"],
  ];
  for (const [path, name] of endpoints) {
    const valid = sample(schemas[name]) as Record<string, unknown>;
    if (name === "NextQuestion") valid.complete = false; // complete is true only with a null question
    check(valid, schemas[name], name);
    assert.equal(isResponseData(path, valid), true, `${name}: generated sample`);
    let mutated = 0;
    for (const mutation of mutations(valid, schemas[name], name)) {
      const broken = mutation.apply(structuredClone(valid));
      if (!violates(broken, schemas[name])) continue;
      if (unread(mutation.path)) continue;
      mutated++;
      assert.equal(isResponseData(path, broken), false, `${mutation.path}: guard accepts ${JSON.stringify(broken).slice(0, 80)}`);
    }
    assert.ok(mutated > 0, name);
  }
});

test("every unread contract member still exists in api/openapi.yaml", () => {
  for (const entry of UNREAD) {
    let schema: Schema = schemas[entry.split("/")[0]];
    for (const key of entry.split("/").slice(1)) {
      schema = resolve(schema);
      schema = key === "*" ? schema.items! : schema.properties![key];
      assert.ok(schema, entry);
    }
  }
});

// Pinned contract snapshots from backend PRs #22 and #23; production accepts older responses too.
const variants = ["decision-impact", "trade-offs"] as const;
test("every endpoint's documented response is schema-valid and accepted by its consumer", () => {
  for (const [path, operations] of Object.entries(document.paths) as [string, Record<string, { responses: Record<string, { content?: Record<string, { schema: Schema; example?: unknown; examples?: Record<string, { value: unknown }> }> }> }> ][]) {
    for (const operation of Object.values(operations)) {
      const response = operation.responses?.["200"]?.content?.["application/json"];
      if (!response) continue;
      for (const value of [response.example, ...Object.values(response.examples ?? {}).map((item) => item.value)].filter((item) => item !== undefined)) {
        check(value, response.schema, path);
        assert.equal(isEnvelope(value), true, path);
        const data = (value as { data: unknown }).data;
        // Council examples are schema-tested here; its consumer guard is the postcode thread's scope.
        if (path !== "/v1/councils/resolve")
          assert.equal(data === null || isResponseData(path.replace("/v1", ""), data), true, path);
      }
    }
  }
});

test("PR #22 questions and PR #23 consumer fixtures validate against their own OpenAPI and frontend guards", () => {
  for (const variant of variants) {
    const other = JSON.parse(readFileSync(new URL(`./contract-fixtures/${variant}-openapi.json`, import.meta.url), "utf8"));
    const original = { ...schemas };
    Object.assign(schemas, other.components.schemas);
    try {
      if (variant === "decision-impact") {
        const value = other.paths["/v1/questions/next"].post.responses["200"].content["application/json"].example;
        // The snapshot pins only Question; contract 0.6.0 (ADR 0014) adds the replay lists beside it.
        const current = (data: object) => ({ ...data, settled_question_ids: [], stale_question_ids: [] });
        check({ ...value, data: current(value.data) }, schemas.NextQuestionEnvelope, variant);
        assert.equal(isResponseData("/questions/next", current(value.data)), true);
        for (const impact of ["changes_plan", "changes_amount", "completes_evidence"]) {
          const data = structuredClone(value.data);
          data.question.decision_impact = impact;
          check(current(data), schemas.NextQuestion, variant);
          assert.equal(isResponseData("/questions/next", current(data)), true);
        }
        for (const [key, wrong] of [["decision_impact", null], ["decision_impact", "guaranteed_reorder"], ["impact_note", null], ["impact_note", 12]]) {
          const data = structuredClone(value.data);
          data.question[key as string] = wrong;
          assert.equal(isResponseData("/questions/next", current(data)), false, String(key));
        }
        const legacy = structuredClone(value.data);
        delete legacy.question.decision_impact;
        delete legacy.question.impact_note;
        assert.equal(isResponseData("/questions/next", current(legacy)), false, "required since contract 0.5.0");
        assert.equal(isResponseData("/questions/next", value.data), false, "replay lists required since contract 0.6.0");
      } else {
        const directory = new URL("./contract-fixtures/", import.meta.url);
        for (const name of readdirSync(directory).filter((name) => name.startsWith("trade-offs-") && !name.includes("openapi"))) {
          const value = JSON.parse(readFileSync(new URL(name, directory), "utf8"));
          check(value, value.data === null ? schemas.ErrorEnvelope : schemas.AssessmentEnvelope, name);
          assert.equal(isEnvelope(value), true, name);
          assert.equal(value.data === null || isResponseData("/assessments", value.data), true, name);
        }
      }
    } finally {
      for (const key of Object.keys(schemas)) delete schemas[key];
      Object.assign(schemas, original);
    }
  }
});

test("source union retains health-only sources and conflicting evidence without changing backend order", async () => {
  const { sourceRows } = await import("../app/plan/sources/evidence.ts");
  const source = { id: "one", url: "https://example.org", last_checked_at: null, verification: "verified" as const, badge: "model_estimate" as const };
  const second = { ...source, badge: "conflict" as const };
  const health = [{ source_id: "health-only", status: "unavailable" as const, checked_at: null, version: null }, { source_id: "one", status: "stale" as const, checked_at: null, version: "v1" }];
  const rows = sourceRows([source, second, source], health);
  assert.deepEqual(rows.map((row) => row.id), ["one", "health-only"]);
  assert.deepEqual(rows[0].evidence, [source, second]);
  assert.deepEqual(rows[0].health, [health[1]]);
  assert.deepEqual(rows[1].health, [health[0]]);
  assert.deepEqual(rows[1].evidence, []);
});


test("owned endpoint guards reject additional fields and preserve optional source/question fields", () => {
  for (const [path, name] of [["/questions/next", "NextQuestion"], ["/entitlements", "Catalogue"], ["/rules/example", "Rule"], ["/sources/health", "SourceHealth"]]) {
    const value = sample(schemas[name]) as Record<string, unknown>;
    if (name === "NextQuestion") value.complete = false;
    assert.equal(isResponseData(path, { ...value, unexpected: true }), false, name);
    if (name === "NextQuestion") {
      const question = value.question as Record<string, unknown>;
      for (const key of ["unit", "minimum", "maximum"]) delete question[key];
      assert.equal(isResponseData(path, value), true, "legal absent optional constraints");
    }
  }
});
