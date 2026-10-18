import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { isEnvelope } from "./api.ts";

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
      name === "jamie-request.json"
        ? "AssessmentRequest"
        : name === "jamie-response-empty.json"
          ? "ErrorEnvelope"
          : "AssessmentEnvelope";
    if (schema !== "AssessmentRequest") assert.equal(isEnvelope(value), true, name);
    check(value, schemas[schema], name);
  }
});
