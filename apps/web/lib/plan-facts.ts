// "What you told us" in the Why drawer: the user's own inputs that matter to one action.
// Playback only. It reads the facts sent, never an evaluated trace, and decides nothing (ADR 0011).
import { ENTITLEMENTS } from "./copy.ts";
import { formatPence } from "./facts.ts";
import type { Facts, Person } from "./types";

export type FactRow = [label: string, value: string];

const RELATION = { self: "you", partner: "your partner", child: "your child", other: "someone else" } as const;
const NOT_SURE = "Not sure";

const who = (p: Person, you = "you") => (p.relationship_to_applicant === "self" ? you : `${RELATION[p.relationship_to_applicant]} aged ${p.age}`);
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const list = (items: string[]) => cap(new Intl.ListFormat("en-GB").format(items));
// Unknown is never zero: an omitted amount reads "Not sure".
const money = (pence: number | undefined, unit = "") => (pence === undefined ? NOT_SURE : `${formatPence(pence)}${unit}`);

function adults(facts: Facts): FactRow[] {
  const grown = facts.people.filter((p) => p.age >= 18);
  const students = grown.filter((p) => p.full_time_student === true).map((p) => who(p));
  const unsure = grown.filter((p) => p.full_time_student == null).map((p) => who(p));
  const studentText = [students.length ? list(students) : "", unsure.length ? `Not sure about ${new Intl.ListFormat("en-GB").format(unsure)}` : ""];
  const justYou = grown.length === 1 && grown[0].relationship_to_applicant === "self";
  return [
    ["Adults (18 or over)", justYou ? "Just you" : grown.length ? list(grown.map((p) => who(p))) : "Nobody"],
    ["Full-time students", studentText.filter(Boolean).join(". ") || "Nobody"],
  ];
}

function children(facts: Facts): FactRow {
  const ages = facts.people.filter((p) => p.relationship_to_applicant === "child").map((p) => String(p.age));
  return ["Children", ages.length === 0 ? "None" : `${ages.length === 1 ? "One" : ages.length}, aged ${list(ages)}`];
}

function earnings(facts: Facts): FactRow[] {
  // The form never asks about a child's or an under-16's earnings, so they aren't played back as Not sure.
  const earners = facts.people.filter((p) => p.relationship_to_applicant !== "child" && p.age >= 16);
  if (earners.length === 1) return [["Earnings from work", money(earners[0].employment_income_annual_pence, " a year")]];
  return earners.map((p) => [`Earnings from work: ${cap(who(p))}`, money(p.employment_income_annual_pence, " a year")]);
}

// A follow-up answer in pence, or "Not sure" when it was skipped or never asked.
function answered(facts: Facts, questionId: string, unit = ""): string {
  const value = facts.answers?.find((a) => a.question_id === questionId)?.value;
  return typeof value === "number" ? `${formatPence(value, value % 100 !== 0)}${unit}` : NOT_SURE;
}

function broadband(facts: Facts): FactRow[] {
  const claimed = (facts.already_claimed_ids ?? []).map((id) => ENTITLEMENTS[id]?.name ?? id);
  return [
    ["Support you already get", claimed.length ? list(claimed) : "None selected"],
    ["Current broadband bill", answered(facts, "broadband-current-monthly-pence", " a month")],
    ["Cost to leave your contract", answered(facts, "broadband-exit-cost-pence")],
  ];
}

export function relevantFacts(entitlementId: string, facts: Facts): FactRow[] {
  switch (entitlementId) {
    case "council-tax-relief":
    case "council-tax-reduction":
      return [...adults(facts), ["Full yearly council tax charge", money(facts.council_tax_annual_pence)]];
    case "universal-credit":
      return [...earnings(facts), ["Rent", money(facts.rent_annual_pence, " a year")], children(facts)];
    case "scottish-child-payment":
      return [children(facts)];
    case "broadband-social-tariff":
      return broadband(facts);
    case "young-persons-free-bus":
      return [["Ages", list(facts.people.map((p) => who(p, `you aged ${p.age}`)))]];
    default: {
      const self = facts.people.find((p) => p.relationship_to_applicant === "self");
      const others = facts.people.filter((p) => p !== self);
      return [
        ["Your age", self ? String(self.age) : NOT_SURE],
        ["Lives with you", others.length ? list(others.map((p) => who(p))) : "Nobody else"],
      ];
    }
  }
}
