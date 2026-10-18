// Form draft → API facts. Presentation units only: pounds ↔ pence, month ↔ year.
// No eligibility, thresholds or totals here (frontend PRD).
import type { Answer, Facts, Person, Range, Relationship } from "./types";

export type Period = "month" | "year" | "week" | "four-weeks";
export const PERIODS: { value: Period; label: string }[] = [
  { value: "month", label: "Per month" },
  { value: "week", label: "Per week" },
  { value: "four-weeks", label: "Every 4 weeks" },
  { value: "year", label: "Per year" },
];
export const periodLabel = (period: Period) => period === "four-weeks" ? "every 4 weeks" : `a ${period}`;
export type Student = "" | "yes" | "no" | "unknown";

export interface PersonDraft {
  key: number;
  relationship: Relationship | "";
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
  /** Never reused, so a person keeps their id after someone else is removed. */
  nextPersonKey: number;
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
const periodMultiplier = { month: 12, year: 1, week: 52, "four-weeks": 13 };
export const poundsText = (input: string) => input.trim().replace(/^£\s*/, "").replace(/,/g, "").trim();

export function newPerson(key: number, relationship: Relationship | "" = ""): PersonDraft {
  return { key, relationship, age: "", student: "", earnings: "", earningsPeriod: "year", earningsUnknown: false };
}

export function emptyDraft(): Draft {
  return {
    council: "",
    councilUnknown: false,
    people: [newPerson(1, "self")],
    nextPersonKey: 2,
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

export function addPerson(draft: Draft): Draft {
  const key = Math.max(draft.nextPersonKey, ...draft.people.map((p) => p.key + 1));
  return { ...draft, people: [...draft.people, newPerson(key)], nextPersonKey: key + 1 };
}

const isUnder16 = (age: string) => /^\d{1,3}$/.test(age.trim()) && Number(age) < 16;

/**
 * Form shape, not eligibility: nobody is asked about a child's or an under-16's studies or earnings.
 * You and a partner must be 16 or over, which validation reports instead, so typing your own age never hides your fields.
 */
export const asksStudyAndEarnings = (p: Pick<PersonDraft, "relationship" | "age">) =>
  p.relationship !== "child" && !(p.relationship !== "self" && p.relationship !== "partner" && isUnder16(p.age));

/** Committing a step drops values the form no longer shows, so switching a person back never restores them. */
export function clearHiddenFields(draft: Draft): Draft {
  let changed = false;
  const people = draft.people.map((p) => {
    if (asksStudyAndEarnings(p)) return p;
    const cleared = { ...newPerson(p.key, p.relationship), age: p.age };
    if (JSON.stringify(cleared) === JSON.stringify(p)) return p;
    changed = true;
    return cleared;
  });
  return changed ? { ...draft, people } : draft;
}

/** "£1,400.50" → 140050. Null when it isn't a plain amount within API bounds. */
export function parsePounds(input: string): number | null {
  const s = poundsText(input);
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return null;
  const pence = Math.round(Number(s) * 100);
  return Number.isSafeInteger(pence) && pence >= 0 && pence <= MAX_PENCE ? pence : null;
}

export function annualPence(value: string, period: Period): number | null {
  const pence = parsePounds(value);
  if (pence === null) return null;
  const converted = pence * periodMultiplier[period];
  return Number.isSafeInteger(converted) && converted >= 0 && converted <= MAX_PENCE ? converted : null;
}

function annual(value: string, period: Period, unknown: boolean): number | undefined {
  return unknown ? undefined : annualPence(value, period) ?? undefined;
}

const STUDENT = { yes: true, no: false, unknown: null } as const;

export const personId = (p: PersonDraft) => (p.relationship === "self" ? "you" : `person_${p.key}`);

/** Unknown amounts are omitted, never sent as 0 or null (those fields disallow null). */
export function toFacts(draft: Draft, answers: Answer[]): Facts {
  const people: Person[] = draft.people.flatMap((p) => {
    if (!p.relationship || !/^\d{1,3}$/.test(p.age.trim())) return [];
    const person: Person = {
      id: personId(p),
      age: Number(p.age),
      relationship_to_applicant: p.relationship,
    };
    if (asksStudyAndEarnings(p)) {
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
  // A set: unticking and re-ticking must not change the facts.
  if (draft.claimed.length) facts.already_claimed_ids = [...new Set(draft.claimed)].sort();
  if (answers.length) facts.answers = answers;
  return facts;
}

export interface FieldError {
  summaryMessage?: string;
  field: string;
  message: string;
}

function checkMoney(errors: FieldError[], field: string, value: string, unknown: boolean, missing: string, invalid: string, noun: string, period: Period = "year", isTotal = false) {
  if (unknown) return;
  if (value.trim() === "") errors.push({ field, message: missing });
  else if (!/^-?\d+(\.\d{1,2})?$/.test(poundsText(value))) errors.push({ field, message: invalid });
  else if (annualPence(value, period) === null) {
    const limit = Math.floor(MAX_PENCE / periodMultiplier[period]);
    errors.push({ field, message: `${noun} must be from £0 to ${formatPence(limit, limit % 100 !== 0)}${isTotal ? "" : ` ${periodLabel(period)}`}` });
  }
}

export function validateCouncil(draft: Draft): FieldError[] {
  if (draft.councilUnknown || matchCouncil(draft.council)) return [];
  const message = draft.council.trim() ? "Choose a council area from the list, or tick Not sure" : "Enter your council area, or tick Not sure";
  return [{ field: "council", message }];
}

export function validateHousehold(draft: Draft): FieldError[] {
  const errors: FieldError[] = [];
  draft.people.forEach((p, i) => {
    if (!p.relationship) errors.push({ field: `rel-${p.key}`, message: `Choose how person ${i + 1} is related to you` });
    const who = p.relationship === "self" ? "your" : `person ${i + 1}'s`;
    const field = `age-${p.key}`;
    const age = p.age.trim();
    if (!/^\d{1,3}$/.test(age) || Number(age) > 120) {
      errors.push({ field, message: `Enter ${who} age in whole years, like 24` });
    } else if ((p.relationship === "self" || p.relationship === "partner") && Number(age) < 16) {
      errors.push({ field, message: `${p.relationship === "self" ? "You" : "A partner"} must be 16 or over to use this` });
    }
    if (asksStudyAndEarnings(p)) {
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
        p.relationship === "self" ? "Your earnings" : `Person ${i + 1}’s earnings`,
        p.earningsPeriod,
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
  checkMoney(errors, "rent", draft.rent, draft.rentUnknown, "Enter your rent, or tick Not sure", "Enter your rent in numbers, like 600", "Your rent", draft.rentPeriod);
  checkMoney(
    errors,
    "ctax",
    draft.councilTax,
    draft.councilTaxUnknown,
    "Enter your full yearly council tax charge, or tick Not sure",
    "Enter your full yearly council tax charge in numbers, like 1400",
    "Your full yearly council tax charge",
  );
  checkMoney(errors, "savings", draft.savings, draft.savingsUnknown, "Enter your savings, or tick Not sure", "Enter your savings in numbers, like 500", "Your savings", "year", true);
  return errors;
}

export interface DraftIssue extends FieldError {
  step: "council" | "household" | "money";
}

/** Every required step is checked again after edits and browser Back navigation. */
export function validateDraft(draft: Draft): DraftIssue[] {
  return [
    ...validateCouncil(draft).map((e) => ({ ...e, step: "council" as const })),
    ...validateHousehold(draft).map((e) => ({ ...e, step: "household" as const })),
    ...validateMoney(draft).map((e) => ({ ...e, step: "money" as const })),
  ];
}

/** An incomplete draft can never become an assessment request. */
export function assessmentFacts(draft: Draft, answers: Answer[]): Facts | null {
  return validateDraft(draft).length ? null : toFacts(draft, answers);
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
