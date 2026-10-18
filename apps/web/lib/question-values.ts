import { formatPence, parsePounds, poundsText } from "./facts.ts";
import { ENTITLEMENTS } from "./copy.ts";
import type { AnswerValue, Question } from "./types";

export const SKIP = "__not_sure";

export const entitlementLabel = (id: string, catalogue: Record<string, string> = {}) => catalogue[id] ?? ENTITLEMENTS[id]?.name ?? id;

export function questionValue(q: Question, raw: string, catalogue: Record<string, string> = {}): { value: AnswerValue; display: string } | { error: string } {
  if (raw === SKIP)
    return q.can_skip
      ? { value: null, display: "Not sure" }
      : { error: "Choose an answer; this question cannot be skipped" };
  const min = q.minimum ?? 0;
  const max = q.maximum ?? Number.MAX_SAFE_INTEGER;
  const moneyMax = Math.min(max, 100_000_000);
  switch (q.answer_type) {
    case "boolean":
      return raw === "yes" || raw === "no"
        ? { value: raw === "yes", display: raw === "yes" ? "Yes" : "No" }
        : { error: "Choose an answer" };
    case "choice":
    case "id":
      return q.choices.includes(raw) ? { value: raw, display: q.answer_type === "id" ? entitlementLabel(raw, catalogue) : raw } : { error: "Choose an answer from the list" };
    case "integer":
    case "number": {
      if (q.unit === "pence") {
        if (!raw.trim()) return { error: "Enter an amount in pounds" };
        if (!/^-?\d+(\.\d{1,2})?$/.test(poundsText(raw)))
          return { error: "Enter an amount in pounds, like 30" };
        const pence = parsePounds(raw);
        if (pence === null || pence < min || pence > max)
          return {
            error: `${q.prompt}: enter an amount from ${formatPence(min, min % 100 !== 0)} to ${formatPence(moneyMax, moneyMax % 100 !== 0)}${questionPeriod(q)}`,
          };
        return { value: pence, display: `${formatPence(pence, pence % 100 !== 0)}${questionPeriod(q)}` };
      }
      const n = Number(raw.trim());
      const whole = q.answer_type === "integer";
      if (raw.trim() === "" || !Number.isFinite(n) || (whole && !Number.isSafeInteger(n)) || n < min || n > max) {
        return { error: `${q.prompt}: enter a ${whole ? "whole number" : "number"} from ${min} to ${max}` };
      }
      return { value: n, display: q.unit === "hours" ? `${n} hours a week` : String(n) };
    }
    case "date": {
      const date = new Date(`${raw}T00:00:00.000Z`);
      if (
        !/^\d{4}-\d{2}-\d{2}$/.test(raw) ||
        !Number.isFinite(date.getTime()) ||
        date.toISOString().slice(0, 10) !== raw
      )
        return { error: "Enter a real date" };
      return { value: raw, display: date.toLocaleDateString("en-GB", { timeZone: "UTC" }) };
    }
  }
}

/** Display units repeat a period only when the supplied question states one. */
export function questionSuffix(q: Question): string | undefined {
  if (/every 4 weeks|four.weekly|4.weekly/i.test(q.prompt)) return "/4 weeks";
  if (/monthly|(?:per|a|each|every) month/i.test(q.prompt)) return "/month";
  if (/weekly|(?:per|a|each|every) week/i.test(q.prompt)) return "/week";
  if (/yearly|annual|(?:per|a|each|every) year/i.test(q.prompt)) return "/year";
  return undefined;
}

export function questionPeriod(q: Question): string {
  const suffix = questionSuffix(q);
  return suffix === "/4 weeks" ? " every 4 weeks" : suffix ? ` a ${suffix.slice(1)}` : "";
}
