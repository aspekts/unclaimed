import assert from "node:assert/strict";
import { test } from "node:test";
import { emptyDraft, newPerson } from "./facts.ts";
import { linkErrors, requestErrorCopy, stepErrors } from "./request-errors.ts";
import { intakeFailure } from "./intake-failure.ts";

test("known JSON pointers link to the corresponding draft control without values in URLs", () => {
  const d = emptyDraft();
  d.people.push(newPerson(7, "other"));
  const paths = [
    "/facts/rent_annual_pence",
    "/facts/council_tax_annual_pence",
    "/facts/capital_pence",
    "/facts/people/1/age",
    "/facts/people/1/employment_income_annual_pence",
    "/facts/people/1/full_time_student",
    "/facts/answers/0/value",
    "/assessment_date",
  ];
  const linked = linkErrors(
    [
      {
        code: "INVALID_REQUEST",
        message: "Check",
        details: paths.map((path) => ({ path, message: "Check this answer" })),
      },
    ],
    d,
    [{ question_id: "broadband-cost" }],
  );
  assert.equal(linked[6].questionId, "broadband-cost");
  assert.deepEqual(stepErrors(linked, "household").map((e) => e.field), ["age-7", "earnings-7", "student-7"]);
  assert.deepEqual(stepErrors(linked, "questions", "broadband-cost"), [{ field: "broadband-cost", message: "Check this answer", summaryMessage: "Follow-up answer: Check this answer" }]);
  assert.deepEqual(
    linked.map((e) => e.path),
    paths,
  );
  assert.deepEqual(
    linked.map((e) => e.href),
    [
      "/check/money#rent",
      "/check/money#ctax",
      "/check/money#savings",
      "/check/household#age-7",
      "/check/household#earnings-7",
      "/check/household#student-7",
      "/check/questions#broadband-cost",
      undefined,
    ],
  );
});

test("request errors, rate limits, invalid responses and unavailable service remain distinct", () => {
  const draft = emptyDraft();
  const envelope = { data: null, errors: [], degraded: false, provenance: [], engine_version: null, snapshot_id: null };
  for (const status of [400, 413, 415]) {
    const failure = intakeFailure({ network: false, status, envelope }, draft, []);
    assert.equal(failure.kind, "request");
    assert.equal(failure.message, requestErrorCopy(status));
  }
  assert.equal(intakeFailure({ network: true, invalid: true }, draft, []).kind, "response");
  assert.equal(intakeFailure({ network: true }, draft, []).kind, "unavailable");
  for (const status of [500, 503])
    assert.equal(intakeFailure({ network: false, status, envelope }, draft, []).kind, "unavailable");
  const rate = intakeFailure({ network: false, status: 429, envelope }, draft, []);
  assert.equal(rate.kind, "rate");
  assert.equal(rate.retryUntil, undefined, "missing header must not invent a wait");
});

test("seeded inline messages omit labels and applicant summary labels say Your", () => {
  const linked = linkErrors([{
    code: "INVALID_REQUEST", message: "Check", details: [
      { path: "/facts/people/0/age", message: "Has the wrong type or range" },
      { path: "/facts/people/0/full_time_student", message: "Choose an answer" },
    ],
  }], emptyDraft(), []);
  assert.deepEqual(linked.map((e) => e.label), ["Your age", "Your student status"]);
  assert.deepEqual(stepErrors(linked, "household"), [
    { field: "age-1", message: "Has the wrong type or range", summaryMessage: "Your age: Has the wrong type or range" },
    { field: "student-1", message: "Choose an answer", summaryMessage: "Your student status: Choose an answer" },
  ]);
});

test("rate-limit lede stays time-free while RetryWait owns the countdown", () => {
  const envelope = { data: null, errors: [], degraded: false, provenance: [], engine_version: null, snapshot_id: null };
  const rate = intakeFailure({ network: false, status: 429, retryAfterSeconds: 3, envelope }, emptyDraft(), []);
  assert.equal(rate.message, "Too many requests have been sent.");
  assert.ok(rate.retryUntil && rate.retryUntil > Date.now());
});
