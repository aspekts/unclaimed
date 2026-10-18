// Run: npm test (node --test with native type stripping)
import assert from "node:assert/strict";
import { test } from "node:test";
import { relevantFacts } from "./plan-facts.ts";
import { SAMPLES } from "./samples.ts";
import type { Facts } from "./types";

const labels = (rows: [string, string][]) => rows.map(([k]) => k);

test("council tax shows adults, students and the bill, nothing else", () => {
  assert.deepEqual(relevantFacts("council-tax-relief", SAMPLES.jamie), [
    ["Adults (18 or over)", "Just you"],
    ["Full-time students", "Nobody"],
    ["Full yearly council tax charge", "£1,400"],
  ]);
  assert.deepEqual(relevantFacts("council-tax-reduction", SAMPLES.alex), [
    ["Adults (18 or over)", "You and someone else aged 20"],
    ["Full-time students", "You and someone else aged 20"],
    ["Full yearly council tax charge", "£1,400"],
  ]);
});

test("Universal Credit shows earnings, rent and children", () => {
  assert.deepEqual(relevantFacts("universal-credit", SAMPLES.jamie), [
    ["Earnings from work", "£14,000 a year"],
    ["Rent", "£7,200 a year"],
    ["Children", "One, aged 3"],
  ]);
  const couple: Facts = {
    council: "OTHER",
    people: [
      { id: "you", age: 30, relationship_to_applicant: "self", employment_income_annual_pence: 0 },
      { id: "p2", age: 31, relationship_to_applicant: "partner" },
      { id: "p3", age: 4, relationship_to_applicant: "child" },
      { id: "p4", age: 9, relationship_to_applicant: "child" },
    ],
  };
  assert.deepEqual(relevantFacts("universal-credit", couple), [
    ["Earnings from work: You", "£0 a year"],
    ["Earnings from work: Your partner aged 31", "Not sure"],
    ["Rent", "Not sure"],
    ["Children", "2, aged 4 and 9"],
  ]);
});

test("an under-16 who isn't a child has no earnings row, because the form never asks", () => {
  const facts: Facts = {
    council: "OTHER",
    people: [
      { id: "you", age: 30, relationship_to_applicant: "self", employment_income_annual_pence: 0 },
      { id: "person_2", age: 12, relationship_to_applicant: "other" },
    ],
  };
  assert.deepEqual(relevantFacts("universal-credit", facts)[0], ["Earnings from work", "£0 a year"]);
});

test("unknown is never zero, and unknown student status is said plainly", () => {
  const facts: Facts = {
    council: "UNKNOWN",
    people: [
      { id: "you", age: 22, relationship_to_applicant: "self", full_time_student: null },
      { id: "p2", age: 40, relationship_to_applicant: "other", full_time_student: true },
    ],
  };
  assert.deepEqual(relevantFacts("council-tax-relief", facts), [
    ["Adults (18 or over)", "You and someone else aged 40"],
    ["Full-time students", "Someone else aged 40. Not sure about you"],
    ["Full yearly council tax charge", "Not sure"],
  ]);
});

test("other actions get their own short list", () => {
  assert.deepEqual(labels(relevantFacts("scottish-child-payment", SAMPLES.jamie)), ["Children"]);
  assert.deepEqual(relevantFacts("young-persons-free-bus", SAMPLES.alex), [["Ages", "You aged 20 and someone else aged 20"]]);
});

test("broadband plays back existing support and the bill answers, never a zero", () => {
  const base = SAMPLES.jamie;
  assert.deepEqual(
    relevantFacts("broadband-social-tariff", {
      ...base,
      already_claimed_ids: ["universal-credit"],
      answers: [{ question_id: "broadband-current-monthly-pence", value: 4050 }],
    }),
    [
      ["Support you already get", "Universal Credit"],
      ["Current broadband bill", "£40.50 a month"],
      ["Cost to leave your contract", "Not sure"],
    ],
  );
  assert.deepEqual(relevantFacts("broadband-social-tariff", { ...base, already_claimed_ids: [], answers: [] })[0], ["Support you already get", "None selected"]);
});
