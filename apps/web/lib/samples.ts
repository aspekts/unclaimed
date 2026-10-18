// Labelled synthetic households for mode "offline_demo". The backend only accepts facts
// that deep-equal a bundled profile, so these must stay exact copies of
// services/decision/profiles.py ("jamie" and "alex-all-student-flat").
import type { Facts } from "./types";

export type Sample = "jamie" | "alex";

const no = (...ids: string[]) => ids.map((question_id) => ({ question_id, value: false }));

export const SAMPLES: Record<Sample, Facts> = {
  jamie: {
    council: "GLASGOW_CITY",
    people: [
      { id: "jamie", age: 24, full_time_student: false, employment_income_annual_pence: 1400000, relationship_to_applicant: "self" },
      { id: "child", age: 3, relationship_to_applicant: "child" },
    ],
    rent_annual_pence: 720000,
    council_tax_annual_pence: 140000,
  },
  alex: {
    council: "GLASGOW_CITY",
    people: [
      { id: "alex", age: 20, full_time_student: true, employment_income_annual_pence: 600000, relationship_to_applicant: "self" },
      { id: "sam", age: 20, full_time_student: true, relationship_to_applicant: "other" },
    ],
    rent_annual_pence: 540000,
    council_tax_annual_pence: 140000,
    answers: [
      ...no("student-dependent-child", "student-disability-exception", "other-student-uc-exception"),
      // A choice question (reg 20(3)(c)-(j)); Alex, an excluded student, picks none of them.
      { question_id: "student-ctr-other-exception", value: "None of these" },
    ],
  },
};
