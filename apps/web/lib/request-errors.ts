import type { ApiError } from "./types";
import type { Draft, FieldError } from "./facts";

export interface LinkedError {
  path: string;
  message: string;
  label?: string;
  href?: string;
  questionId?: string;
  step?: string;
  field?: string;
}

/** JSON pointers identify controls; values never enter a URL. */
export function linkErrors(errors: ApiError[], draft: Draft, answers: { question_id: string }[]): LinkedError[] {
  return errors.flatMap((error) =>
    error.details.length
      ? error.details.map((detail) => {
          const fixed: Record<string, [string, string, string]> = {
            "/facts/council": ["council", "council", "Council area"],
            "/facts/rent_annual_pence": ["money", "rent", "Rent"],
            "/facts/council_tax_annual_pence": ["money", "ctax", "Full yearly council tax charge"],
            "/facts/capital_pence": ["money", "savings", "Savings"],
            "/facts/already_claimed_ids": ["support", "claimed", "Support you get"],
          };
          let target = fixed[detail.path];
          if (detail.path === "/facts/answers")
            target = ["questions", answers[0]?.question_id ?? "", "Follow-up answers"];
          const person = detail.path.match(
            /^\/facts\/people\/(\d+)\/(age|full_time_student|employment_income_annual_pence|relationship_to_applicant)$/,
          );
          if (person && draft.people[Number(person[1])]) {
            const key = draft.people[Number(person[1])].key;
            const fields: Record<string, [string, string]> = {
              age: ["age", "Age"],
              full_time_student: ["student", "Student status"],
              employment_income_annual_pence: ["earnings", "Earnings"],
              relationship_to_applicant: ["rel", "Relationship"],
            };
            const [field, label] = fields[person[2]];
            target = ["household", `${field}-${key}`, Number(person[1]) === 0 ? `Your ${label.toLowerCase()}` : `Person ${Number(person[1]) + 1}: ${label.toLowerCase()}`];
          }
          const answer = detail.path.match(/^\/facts\/answers\/(\d+)(?:\/(?:value|question_id))?$/);
          if (answer && answers[Number(answer[1])])
            target = ["questions", answers[Number(answer[1])].question_id, "Follow-up answer"];
          return {
            ...detail,
            ...(target
              ? {
                  href: `/check/${target[0]}${target[1] ? `#${encodeURIComponent(target[1])}` : ""}`,
                  label: target[2],
                  step: target[0],
                  field: target[1],
                  ...(target[0] === "questions" && target[1] ? { questionId: target[1] } : {}),
                }
              : {}),
          };
        })
      : [{ path: "", message: error.message }],
  );
}

export function requestErrorCopy(status: number): string {
  if (status === 400) return "We couldn't read the request. Check your answers and try again.";
  if (status === 413) return "There is too much information in this request. Go back and check your answers.";
  if (status === 415) return "The request was sent in a format we couldn't read. Go back and try again.";
  return "We couldn't use this request. Check your answers and try again.";
}

/** API detail text follows the link into the destination control's inline error. */
export function stepErrors(details: LinkedError[], step: string, field?: string): FieldError[] {
  const seen = new Set<string>();
  return details.flatMap((detail) => {
    if (detail.step !== step || !detail.field || (field && detail.field !== field) || seen.has(detail.field)) return [];
    seen.add(detail.field);
    return [{ field: detail.field, message: detail.message, summaryMessage: detail.label ? `${detail.label}: ${detail.message}` : detail.message }];
  });
}

/** Error codes describe unavailable checks, never a household's eligibility. */
export function partialResultImpact(code: string): string | undefined {
  if (code === "ADAPTER_ERROR") return "The calculation provider could not complete a check. Estimates that depend on it may be missing; independent results are still shown.";
  if (code === "SOURCE_UNAVAILABLE") return "A source could not be used. Support that depends on it may be missing or unvalued; independent results are still shown.";
  if (code === "RATE_LIMITED") return "Some checks were rate-limited. This plan may be incomplete; it does not mean you do not qualify.";
  return undefined;
}
