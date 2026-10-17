// Run: npm test (node --test with native type stripping)
import assert from "node:assert/strict";
import { test } from "node:test";
import { emptyDraft, formatRange, newPerson, parsePounds, toFacts, validateCouncil, validateHousehold, validateMoney } from "./facts.ts";

test("parsePounds", () => {
  assert.equal(parsePounds("1,400"), 140000);
  assert.equal(parsePounds("£600.5"), 60050);
  assert.equal(parsePounds(" 0 "), 0);
  assert.equal(parsePounds("six hundred"), null);
  assert.equal(parsePounds("-5"), null);
  assert.equal(parsePounds("1.234"), null);
  assert.equal(parsePounds("1000001"), null);
});

test("toFacts reproduces the Jamie example from manual answers", () => {
  const d = emptyDraft();
  d.council = " glasgow  city";
  Object.assign(d.people[0], { age: "24", student: "no", earnings: "14,000", earningsPeriod: "year" });
  d.people.push({ ...newPerson(2, "child"), age: "3", student: "yes", earnings: "99" });
  Object.assign(d, { rent: "600", rentPeriod: "month", councilTax: "1400" });
  assert.deepEqual(toFacts(d, []), {
    council: "GLASGOW_CITY",
    people: [
      { id: "you", age: 24, relationship_to_applicant: "self", full_time_student: false, employment_income_annual_pence: 1400000 },
      { id: "person_2", age: 3, relationship_to_applicant: "child" },
    ],
    rent_annual_pence: 720000,
    council_tax_annual_pence: 140000,
  });
});

test("unknowns are omitted, not zero", () => {
  const d = emptyDraft();
  Object.assign(d.people[0], { age: "30", student: "yes", earningsUnknown: true, earnings: "500" });
  Object.assign(d, { rentUnknown: true, rent: "1", councilTax: "" , councilTaxUnknown: true });
  const f = toFacts(d, [{ question_id: "council-tax-band", value: "B" }]);
  assert.deepEqual(f.people[0], { id: "you", age: 30, relationship_to_applicant: "self", full_time_student: true });
  assert.equal("rent_annual_pence" in f, false);
  assert.equal("capital_pence" in f, false);
  assert.equal(f.council, "UNKNOWN");
  assert.equal(f.answers?.length, 1);
});

test("validation", () => {
  const d = emptyDraft();
  d.people[0].age = "15";
  d.people[0].earningsUnknown = true;
  d.people.push({ ...newPerson(2, "partner"), age: "abc", earningsUnknown: true });
  assert.deepEqual(validateHousehold(d).map((e) => e.field), ["age-1", "student-1", "age-2", "student-2"]);
  d.rent = "six hundred";
  assert.deepEqual(validateMoney(d).map((e) => e.message), [
    "Enter your rent in numbers, like 600",
    "Enter your yearly council tax bill, or tick Not sure",
    "Enter your savings, or tick Not sure",
  ]);
});

test("council maps to the API's coverage levels", () => {
  const d = emptyDraft();
  assert.deepEqual(validateCouncil(d).map((e) => e.message), ["Enter your council area, or tick Not sure"]);
  d.council = "Narnia";
  assert.deepEqual(validateCouncil(d).map((e) => e.message), ["Choose a council area from the list, or tick Not sure"]);
  assert.equal(toFacts(d, []).council, "UNKNOWN");
  d.council = "fife";
  assert.deepEqual(validateCouncil(d), []);
  assert.equal(toFacts(d, []).council, "OTHER");
  d.councilUnknown = true;
  assert.equal(toFacts(d, []).council, "UNKNOWN");
});

test("formatRange keeps null distinct from zero", () => {
  assert.equal(formatRange({ lower_pence: null, upper_pence: null, value_basis: "unknown" }), null);
  assert.equal(formatRange({ lower_pence: 0, upper_pence: 0, value_basis: "first_year_cash" }), "£0");
  assert.equal(formatRange({ lower_pence: 1022870, upper_pence: 1087510, value_basis: "first_year_portfolio" }), "£10,229 – £10,875");
});
