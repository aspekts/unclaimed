import assert from "node:assert/strict";
import { test } from "node:test";
import { entitlementLabel, questionSuffix, questionValue, SKIP } from "./question-values.ts";
import type { Question } from "./types";

const question: Question = {
  id: "example",
  prompt: "Example",
  why: "Why",
  answer_type: "id",
  choices: ["known-id"],
  can_skip: false,
  decision_impact: "completes_evidence",
  impact_note: "Note",
};

test("ID and choice values must appear in choices; can_skip is enforced", () => {
  for (const answer_type of ["id", "choice"] as const) {
    assert.deepEqual(questionValue({ ...question, answer_type }, "known-id"), {
      value: "known-id",
      display: "known-id",
    });
    assert.ok("error" in questionValue({ ...question, answer_type }, "invented-id"));
  }
  assert.ok("error" in questionValue(question, SKIP));
  assert.deepEqual(questionValue({ ...question, can_skip: true }, SKIP), { value: null, display: "Not sure" });
  assert.ok("error" in questionValue({ ...question, answer_type: "boolean" }, "maybe"));
});

test("dates round trip as UTC ISO calendar dates", () => {
  const q = { ...question, answer_type: "date" as const };
  for (const raw of ["2026-02-29", "2026-04-31", "2026-13-01", "not-a-date", "2026-1-01"])
    assert.ok("error" in questionValue(q, raw), raw);
  for (const raw of ["2024-02-29", "2026-10-18"]) assert.equal("value" in questionValue(q, raw), true, raw);
});

test("money conversion and stated periods remain presentation only", () => {
  const q = {
    ...question,
    answer_type: "integer" as const,
    unit: "pence" as const,
    minimum: 0,
    maximum: 100000000,
    prompt: "What is your current monthly broadband cost?",
  };
  assert.deepEqual(questionValue(q, "30.50"), { value: 3050, display: "£30.50 a month" });
  assert.equal(questionSuffix(q), "/month");
  assert.equal(questionSuffix({ ...q, prompt: "How much do you pay for broadband each month?" }), "/month");
  assert.equal(questionSuffix({ ...q, prompt: "What do you pay every 4 weeks?" }), "/4 weeks");
  assert.equal(questionSuffix({ ...q, prompt: "What is the exit cost?" }), undefined);
});

test("money accepts a space after £ and plays back pence and the stated period", () => {
  const q = { ...question, answer_type: "integer" as const, unit: "pence" as const, maximum: 100000000, prompt: "Your weekly cost" };
  assert.deepEqual(questionValue(q, "£ 600"), { value: 60000, display: "£600 a week" });
  assert.deepEqual(questionValue(q, "0.07"), { value: 7, display: "£0.07 a week" });
  const invalid = questionValue(q, "1000001");
  assert.ok("error" in invalid);
  assert.equal(invalid.error, "Enter an amount from £0 to £1,000,000 a week");
  assert.deepEqual(questionValue(q, "-1"), invalid);
});

test("ID choices use public entitlement names while preserving the ID on the wire", () => {
  const q = { ...question, choices: ["universal-credit"] };
  assert.deepEqual(questionValue(q, "universal-credit"), { value: "universal-credit", display: "Universal Credit" });
  assert.equal(entitlementLabel("universal-credit", { "universal-credit": "Catalogue name" }), "Catalogue name");
  assert.equal(entitlementLabel("unknown-id"), "unknown-id");
});

test("numeric range errors stay short for inline display", () => {
  const q = { ...question, answer_type: "integer" as const, minimum: 1, maximum: 10, prompt: "Number of adults" };
  assert.deepEqual(questionValue(q, "11"), { error: "Enter a whole number from 1 to 10" });
});
