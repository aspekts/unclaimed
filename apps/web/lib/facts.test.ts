// Run: npm test (node --test with native type stripping)
import assert from "node:assert/strict";
import { test } from "node:test";
import { addPerson, asksStudyAndEarnings, assessmentFacts, clearHiddenFields, emptyDraft, formatRange, newPerson, parsePounds, toFacts, validateDraft, validateCouncil, validateHousehold, validateMoney } from "./facts.ts";

test("parsePounds", () => {
  assert.equal(parsePounds("1,400"), 140000);
  assert.equal(parsePounds("£600.5"), 60050);
  assert.equal(parsePounds(" £ 600 "), 60000);
  assert.equal(parsePounds(" 0 "), 0);
  assert.equal(parsePounds("six hundred"), null);
  assert.equal(parsePounds("-5"), null);
  assert.equal(parsePounds("1.234"), null);
  assert.equal(parsePounds("1000001"), null);
});

test("toFacts reproduces the Jamie example from manual answers", () => {
  const d = emptyDraft();
  Object.assign(d, { council: "GLASGOW_CITY", councilSource: "postcode" });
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
    "Enter your full yearly council tax charge, or tick Not sure",
    "Enter your savings, or tick Not sure",
  ]);
});

test("council is the API's coverage enum, never a name or postcode", () => {
  const d = emptyDraft();
  assert.deepEqual(validateCouncil(d).map((e) => e.message), ["Find your council from your postcode, or choose your area instead"]);
  assert.equal(toFacts(d, []).council, "UNKNOWN", "unanswered is unknown, not Glasgow");
  for (const [council, source] of [["GLASGOW_CITY", "postcode"], ["OTHER", "postcode"], ["OTHER", "manual"], ["UNKNOWN", "manual"]] as const) {
    Object.assign(d, { council, councilSource: source });
    assert.deepEqual(validateCouncil(d), [], `${council} from ${source}`);
    assert.equal(toFacts(d, []).council, council);
  }
  assert.deepEqual(Object.keys(emptyDraft()).filter((k) => k.startsWith("council") && !k.startsWith("councilTax")), ["council", "councilSource"]);
});

test("formatRange keeps null distinct from zero", () => {
  assert.equal(formatRange({ lower_pence: null, upper_pence: null, value_basis: "unknown" }), null);
  assert.equal(formatRange({ lower_pence: 0, upper_pence: 0, value_basis: "first_year_cash" }), "£0");
  assert.equal(formatRange({ lower_pence: 1022870, upper_pence: 1087510, value_basis: "first_year_portfolio" }), "£10,229 – £10,875");
});

test("annual bounds apply after converting every adult's earnings and rent", () => {
  const d = emptyDraft();
  Object.assign(d.people[0], { age: "24", student: "no", earnings: "83333.33", earningsPeriod: "month" });
  Object.assign(d, { rent: "83333.33", rentPeriod: "month", councilTaxUnknown: true, savingsUnknown: true });
  assert.deepEqual(validateHousehold(d), []);
  assert.deepEqual(validateMoney(d), []);
  assert.equal(toFacts(d, []).rent_annual_pence, 99_999_996);
  assert.equal(toFacts(d, []).people[0].employment_income_annual_pence, 99_999_996);
  d.rent = "83333.34";
  d.people[0].earnings = "83333.34";
  assert.deepEqual(validateMoney(d).map((e) => e.field), ["rent"]);
  assert.deepEqual(validateHousehold(d).map((e) => e.field), ["earnings-1"]);
  assert.equal(toFacts(d, []).rent_annual_pence, undefined);
  assert.equal(toFacts(d, []).people[0].employment_income_annual_pence, undefined);
  d.people.push({ ...newPerson(2, "other"), age: "40", student: "no", earnings: "1000000", earningsPeriod: "week" });
  assert.ok(validateHousehold(d).some((e) => e.field === "earnings-2"));
});

test("weekly and four-weekly periods convert to annual integer pence", () => {
  for (const [period, multiplier] of [["week", 52], ["four-weeks", 13]] as const) {
    const d = emptyDraft();
    Object.assign(d, { rent: "100.25", rentPeriod: period, councilTaxUnknown: true, savingsUnknown: true });
    Object.assign(d.people[0], { age: "24", student: "no", earnings: "200.25", earningsPeriod: period });
    assert.deepEqual(validateMoney(d), []);
    assert.deepEqual(validateHousehold(d), []);
    assert.equal(toFacts(d, []).rent_annual_pence, 10025 * multiplier);
    assert.equal(toFacts(d, []).people[0].employment_income_annual_pence, 20025 * multiplier);
    d.rent = "1000000";
    assert.ok(validateMoney(d).length);
  }
});

test("student unknown is null and new household members have no default relationship", () => {
  const d = emptyDraft();
  Object.assign(d.people[0], { age: "24", student: "unknown", earningsUnknown: true });
  assert.deepEqual(validateHousehold(d), []);
  assert.equal(toFacts(d, []).people[0].full_time_student, null);
  d.people.push(newPerson(2));
  assert.equal(d.people[1].relationship, "");
  assert.ok(validateHousehold(d).some((e) => e.field === "rel-2"));
});

test("council tax maps the supplied full yearly charge directly without deriving gross from net", () => {
  const d = emptyDraft();
  d.councilTax = "1400.50";
  d.claimed = ["council-tax-relief", "council-tax-reduction"];
  assert.equal(toFacts(d, []).council_tax_annual_pence, 140050);
  d.councilTaxUnknown = true;
  assert.equal(toFacts(d, []).council_tax_annual_pence, undefined);
});

test("missing, malformed and out-of-range money have distinct error messages", () => {
  const d = emptyDraft();
  d.councilTaxUnknown = d.savingsUnknown = true;
  const missing = validateMoney(d)[0].message;
  d.rent = "six hundred";
  const malformed = validateMoney(d)[0].message;
  d.rent = "1000000";
  const range = validateMoney(d)[0].message;
  assert.equal(new Set([missing, malformed, range]).size, 3);
});

test("assessment guard rejects any incomplete step, including a blank age after browser Back", () => {
  const d = emptyDraft();
  Object.assign(d, { council: "GLASGOW_CITY", councilSource: "manual", rent: "600", councilTax: "1400", savings: "0" });
  Object.assign(d.people[0], { age: "24", student: "no", earnings: "14000" });
  assert.notEqual(assessmentFacts(d, []), null);
  for (const step of ["council", "household", "money"] as const) {
    const edited = structuredClone(d);
    if (step === "council") edited.council = "";
    if (step === "household") edited.people.push(newPerson(4, "other"));
    if (step === "money") edited.rent = "";
    assert.equal(assessmentFacts(edited, []), null, step);
    assert.ok(validateDraft(edited).some((e) => e.step === step), step);
    assert.equal(toFacts(edited, []).people.some((p) => p.id === "person_2" && p.age === 0), false);
  }
  d.people[0].age = " ";
  assert.equal(assessmentFacts(d, []), null);
  assert.deepEqual(toFacts(d, []).people, [], "blank ages never become zero");
});

test("range messages name each field and give the limit in its selected period", () => {
  const d = emptyDraft();
  Object.assign(d, { rent: "1000000", councilTax: "1000001", savings: "-1" });
  Object.assign(d.people[0], { age: "24", student: "no", earnings: "1000001" });
  d.people.push({ ...newPerson(2, "other"), age: "30", student: "no", earnings: "1000000", earningsPeriod: "week" });
  assert.deepEqual(validateMoney(d).map((e) => e.message), [
    "Your rent must be from £0 to £83,333.33 a month",
    "Your full yearly council tax charge must be from £0 to £1,000,000 a year",
    "Your savings must be from £0 to £1,000,000",
  ]);
  assert.deepEqual(validateHousehold(d).map((e) => e.message), [
    "Your earnings must be from £0 to £1,000,000 a year",
    "Person 2’s earnings must be from £0 to £19,230.76 a week",
  ]);
  d.rentPeriod = "four-weeks";
  assert.match(validateMoney(d)[0].message, /£76,923.07 every 4 weeks/);
});

test("claimed support is a set, so tick order never changes the facts", () => {
  const d = emptyDraft();
  d.claimed = ["universal-credit", "council-tax-reduction"];
  const ticked = toFacts(d, []);
  d.claimed = ["council-tax-reduction", "universal-credit", "council-tax-reduction"];
  assert.deepEqual(toFacts(d, []), ticked);
  assert.deepEqual(ticked.already_claimed_ids, ["council-tax-reduction", "universal-credit"]);
  assert.deepEqual(d.claimed, ["council-tax-reduction", "universal-credit", "council-tax-reduction"], "the draft is not mutated");
});

test("person ids stay with the person when someone else is removed, and are never reused", () => {
  let d = emptyDraft();
  d = addPerson(addPerson(d));
  Object.assign(d.people[0], { age: "30", student: "no", earningsUnknown: true });
  d.people[1] = { ...d.people[1], relationship: "partner", age: "31", student: "no", earningsUnknown: true };
  d.people[2] = { ...d.people[2], relationship: "child", age: "4" };
  assert.deepEqual(toFacts(d, []).people.map((p) => p.id), ["you", "person_2", "person_3"]);
  d = { ...d, people: d.people.filter((p) => p.relationship !== "partner") };
  assert.deepEqual(toFacts(d, []).people.map((p) => p.id), ["you", "person_3"]);
  d = addPerson(d);
  assert.equal(d.people[2].key, 4, "a removed person's key is not handed to someone new");
  assert.equal(new Set(d.people.map((p) => p.key)).size, 3);
});

test("children and under-16s aren't asked about studies or earnings; you and a partner get the age error instead", () => {
  const ask = (relationship: "self" | "partner" | "child" | "other" | "", age: string) => asksStudyAndEarnings({ relationship, age });
  assert.equal(ask("child", "19"), false, "a child of any age");
  assert.equal(ask("other", "5"), false);
  assert.equal(ask("", "15"), false);
  assert.equal(ask("other", "16"), true);
  assert.equal(ask("other", ""), true, "shown until an age is entered");
  assert.equal(ask("self", "15"), true);
  assert.equal(ask("partner", "4"), true);

  const d = emptyDraft();
  Object.assign(d.people[0], { age: "30", student: "no", earningsUnknown: true });
  d.people.push({ ...newPerson(2, "other"), age: "5", student: "yes", earnings: "100" });
  assert.deepEqual(validateHousehold(d), []);
  assert.deepEqual(toFacts(d, []).people[1], { id: "person_2", age: 5, relationship_to_applicant: "other" });
  d.people[0].age = "15";
  assert.deepEqual(validateHousehold(d).map((e) => e.field), ["age-1"]);
});

test("clearing hidden fields drops a child's or under-16's study and earnings values and keeps everything else", () => {
  const d = emptyDraft();
  Object.assign(d.people[0], { age: "30", student: "no", earnings: "14000" });
  d.people.push({ ...newPerson(2, "child"), age: "17", student: "yes", earnings: "50", earningsPeriod: "week", earningsUnknown: true });
  d.people.push({ ...newPerson(3, "other"), age: "12", student: "unknown" });
  d.people.push({ ...newPerson(4, "other"), age: "40", student: "yes", earnings: "900" });
  const cleared = clearHiddenFields(d);
  assert.deepEqual(cleared.people[1], { ...newPerson(2, "child"), age: "17" });
  assert.deepEqual(cleared.people[2], { ...newPerson(3, "other"), age: "12" });
  assert.equal(cleared.people[0], d.people[0]);
  assert.equal(cleared.people[3], d.people[3]);
  assert.equal(clearHiddenFields(cleared), cleared, "nothing left to clear keeps the same draft");
  assert.deepEqual(toFacts(cleared, []), toFacts(d, []), "hidden values never reached the facts");
});
