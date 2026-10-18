// Form draft → API facts. Presentation units only: pounds ↔ pence, month ↔ year.
// No eligibility, thresholds or totals here (frontend PRD).
import type { Answer, Facts, Person, Range, Relationship } from "./types";

export type Period = "month" | "year";
export type Student = "" | "yes" | "no";

export interface PersonDraft {
  key: number;
  relationship: Relationship;
  age: string;
  student: Student;
  earnings: string;
  earningsPeriod: Period;
  earningsUnknown: boolean;
}

export interface Draft {
  /** A name from SCOTTISH_COUNCILS once validated; free text while typing. */
  council: string;
  councilUnknown: boolean;
  people: PersonDraft[];
  rent: string;
  rentPeriod: Period;
  rentUnknown: boolean;
  councilTax: string;
  councilTaxUnknown: boolean;
  savings: string;
  savingsUnknown: boolean;
  claimed: string[];
}

export const SCOTTISH_COUNCILS = [
  "Aberdeen City",
  "Aberdeenshire",
  "Angus",
  "Argyll and Bute",
  "City of Edinburgh",
  "Clackmannanshire",
  "Dumfries and Galloway",
  "Dundee City",
  "East Ayrshire",
  "East Dunbartonshire",
  "East Lothian",
  "East Renfrewshire",
  "Falkirk",
  "Fife",
  "Glasgow City",
  "Highland",
  "Inverclyde",
  "Midlothian",
  "Moray",
  "Na h-Eileanan Siar (Western Isles)",
  "North Ayrshire",
  "North Lanarkshire",
  "Orkney Islands",
  "Perth and Kinross",
  "Renfrewshire",
  "Scottish Borders",
  "Shetland Islands",
  "South Ayrshire",
  "South Lanarkshire",
  "Stirling",
  "West Dunbartonshire",
  "West Lothian",
];

/** Canonical council name for typed input, ignoring case and spacing. */
export const matchCouncil = (input: string) =>
  SCOTTISH_COUNCILS.find((c) => c.toLowerCase() === input.trim().replace(/\s+/g, " ").toLowerCase());

export const MAX_PEOPLE = 10;
const MAX_PENCE = 100_000_000;

export function newPerson(key: number, relationship: Relationship): PersonDraft {
  return { key, relationship, age: "", student: "", earnings: "", earningsPeriod: "year", earningsUnknown: false };
}

export function emptyDraft(): Draft {
  return {
    council: "",
    councilUnknown: false,
    people: [newPerson(1, "self")],
    rent: "",
    rentPeriod: "month",
    rentUnknown: false,
    councilTax: "",
    councilTaxUnknown: false,
    savings: "",
    savingsUnknown: false,
    claimed: [],
  };
}

/** "£1,400.50" → 140050. Null when it isn't a plain amount within API bounds. */
export function parsePounds(input: string): number | null {
  const s = input.trim().replace(/^£/, "").replace(/,/g, "");
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return null;
  const pence = Math.round(Number(s) * 100);
  return pence <= MAX_PENCE ? pence : null;
}

function annual(value: string, period: Period, unknown: boolean): number | undefined {
  if (unknown || value.trim() === "") return undefined;
  const pence = parsePounds(value);
  if (pence === null) return undefined;
  return period === "month" ? pence * 12 : pence;
}

const STUDENT = { yes: true, no: false } as const;

export const personId = (p: PersonDraft, i: number) => (p.relationship === "self" ? "you" : `person_${i + 1}`);

/** Unknown amounts are omitted, never sent as 0 or null (those fields disallow null). */
export function toFacts(draft: Draft, answers: Answer[]): Facts {
  const people: Person[] = draft.people.map((p, i) => {
    const person: Person = {
      id: personId(p, i),
      age: Number(p.age),
      relationship_to_applicant: p.relationship,
    };
    if (p.relationship !== "child") {
      if (p.student) person.full_time_student = STUDENT[p.student];
      const earnings = annual(p.earnings, p.earningsPeriod, p.earningsUnknown);
      if (earnings !== undefined) person.employment_income_annual_pence = earnings;
    }
    return person;
  });
  // The API only distinguishes Glasgow City (fully covered) from the rest of Scotland.
  const council = draft.councilUnknown ? undefined : matchCouncil(draft.council);
  const facts: Facts = { council: !council ? "UNKNOWN" : council === "Glasgow City" ? "GLASGOW_CITY" : "OTHER", people };
  const rent = annual(draft.rent, draft.rentPeriod, draft.rentUnknown);
  if (rent !== undefined) facts.rent_annual_pence = rent;
  const councilTax = annual(draft.councilTax, "year", draft.councilTaxUnknown);
  if (councilTax !== undefined) facts.council_tax_annual_pence = councilTax;
  const savings = annual(draft.savings, "year", draft.savingsUnknown);
  if (savings !== undefined) facts.capital_pence = savings;
  if (draft.claimed.length) facts.already_claimed_ids = draft.claimed;
  if (answers.length) facts.answers = answers;
  return facts;
}

export interface FieldError {
  field: string;
  message: string;
}

function checkMoney(errors: FieldError[], field: string, value: string, unknown: boolean, missing: string, invalid: string) {
  if (unknown) return;
  if (value.trim() === "") errors.push({ field, message: missing });
  else if (parsePounds(value) === null) errors.push({ field, message: invalid });
}

export function validateCouncil(draft: Draft): FieldError[] {
  if (draft.councilUnknown || matchCouncil(draft.council)) return [];
  const message = draft.council.trim() ? "Choose a council area from the list, or tick Not sure" : "Enter your council area, or tick Not sure";
  return [{ field: "council", message }];
}

export function validateHousehold(draft: Draft): FieldError[] {
  const errors: FieldError[] = [];
  draft.people.forEach((p, i) => {
    const who = p.relationship === "self" ? "your" : `person ${i + 1}'s`;
    const field = `age-${p.key}`;
    const age = p.age.trim();
    if (!/^\d{1,3}$/.test(age) || Number(age) > 120) {
      errors.push({ field, message: `Enter ${who} age in whole years, like 24` });
    } else if ((p.relationship === "self" || p.relationship === "partner") && Number(age) < 16) {
      errors.push({ field, message: `${p.relationship === "self" ? "You" : "A partner"} must be 16 or over to use this` });
    }
    if (p.relationship !== "child") {
      if (!p.student) {
        errors.push({
          field: `student-${p.key}`,
          message: p.relationship === "self" ? "Tell us if you're a full-time student" : `Tell us if person ${i + 1} is a full-time student`,
        });
      }
      checkMoney(
        errors,
        `earnings-${p.key}`,
        p.earnings,
        p.earningsUnknown,
        `Enter ${who} earnings, or tick Not sure`,
        `Enter ${who} earnings in numbers, like 14000`,
      );
    }
  });
  if (draft.people.filter((p) => p.relationship === "partner").length > 1) {
    const second = draft.people.filter((p) => p.relationship === "partner")[1];
    errors.push({ field: `rel-${second.key}`, message: "Only one person can be your partner" });
  }
  return errors;
}

export function validateMoney(draft: Draft): FieldError[] {
  const errors: FieldError[] = [];
  checkMoney(errors, "rent", draft.rent, draft.rentUnknown, "Enter your rent, or tick Not sure", "Enter your rent in numbers, like 600");
  checkMoney(
    errors,
    "ctax",
    draft.councilTax,
    draft.councilTaxUnknown,
    "Enter your yearly council tax bill, or tick Not sure",
    "Enter your yearly council tax bill in numbers, like 1400",
  );
  checkMoney(errors, "savings", draft.savings, draft.savingsUnknown, "Enter your savings, or tick Not sure", "Enter your savings in numbers, like 500");
  return errors;
}

export function formatPence(pence: number, decimals = false): string {
  return new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: "GBP",
    minimumFractionDigits: decimals ? 2 : 0,
    maximumFractionDigits: decimals ? 2 : 0,
  }).format(pence / 100);
}

/** Null means "Not enough verified information to estimate" — never £0. */
export function formatRange(range: Range): string | null {
  const { lower_pence: lo, upper_pence: hi } = range;
  if (lo === null && hi === null) return null;
  if (lo === null) return `Up to ${formatPence(hi!)}`;
  if (hi === null) return `At least ${formatPence(lo)}`;
  if (formatPence(lo) === formatPence(hi)) return formatPence(lo);
  return `${formatPence(lo)} – ${formatPence(hi)}`;
}

export const pounds = (p?: number, unit = " a year") => (p === undefined ? "Not sure" : `${formatPence(p)}${unit}`);
const RELATION = { self: "You", partner: "Your partner", child: "Your child", other: "Someone else" } as const;

/** "What you told us": the facts behind a plan, as label/value rows (why drawer and plan PDF). */
export function toldUs(facts: Facts): [string, string][] {
  const self = facts.people.find((p) => p.relationship_to_applicant === "self")!;
  const others = facts.people.filter((p) => p !== self);
  const student = self.full_time_student;
  return [
    ["Your age", String(self.age)],
    ["Lives with you", others.length ? others.map((p) => `${RELATION[p.relationship_to_applicant]}, aged ${p.age}`).join("; ") : "Nobody else"],
    ["Earnings from work", pounds(self.employment_income_annual_pence)],
    ["Rent", pounds(facts.rent_annual_pence)],
    ["Savings", pounds(facts.capital_pence, "")],
    ["Full-time student", student === true ? "Yes" : student === false ? "No" : "Not sure"],
  ];
}
