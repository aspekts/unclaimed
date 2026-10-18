// Postcode → council coverage (step 1). The postcode is transient: it lives only in the
// council step's component state and this request, and is dropped once resolved (PRODUCT.md).
import type { Result } from "./api";
import type { CouncilSource, Draft } from "./facts";
import type { Council, CouncilResolution } from "./types";

/** CouncilResolveRequest.postcode in api/openapi.yaml. */
export const POSTCODE_PATTERN = /^[A-Za-z]{1,2}[0-9][A-Za-z0-9]? ?[0-9][A-Za-z]{2}$/;

/** " g128qq " → "G12 8QQ". Spacing and case are presentation; the inward code is always 3 characters. */
export function normalisePostcode(input: string): string {
  const compact = input.replace(/\s+/g, "").toUpperCase();
  return compact.length > 3 ? `${compact.slice(0, -3)} ${compact.slice(-3)}` : compact;
}

export function postcodeError(input: string): string | undefined {
  if (!input.trim()) return "Enter your postcode, or choose your area instead";
  const postcode = normalisePostcode(input);
  if (postcode.length > 8 || !POSTCODE_PATTERN.test(postcode)) return "Enter a full postcode, like G12 8QQ";
}

export type Lookup =
  | { kind: "found"; council: Exclude<Council, "UNKNOWN"> }
  /** The resolver answered but the postcode matched no council. */
  | { kind: "unmatched" }
  /** Source outage, our service down, or a response we can't read: fall back to choosing. */
  | { kind: "unavailable" }
  | { kind: "invalid"; message: string }
  | { kind: "rate"; retryUntil?: number };

export function lookupOutcome(result: Result<CouncilResolution>): Lookup {
  if (result.network) return { kind: "unavailable" };
  if (result.status === 422) return { kind: "invalid", message: "Enter a full postcode, like G12 8QQ" };
  if (result.status === 429)
    return result.retryAfterSeconds === undefined
      ? { kind: "rate" }
      : { kind: "rate", retryUntil: Date.now() + result.retryAfterSeconds * 1000 };
  const data = result.envelope.data;
  if (result.status !== 200 || !data) return { kind: "unavailable" };
  // OTHER also sets manual_selection_required (outside supported coverage). Facts only need the
  // enum, so it is a result, not a reason to make someone pick their council.
  if (data.council !== "UNKNOWN") return { kind: "found", council: data.council };
  return result.envelope.errors.some((e) => e.code === "SOURCE_UNAVAILABLE") ? { kind: "unavailable" } : { kind: "unmatched" };
}

/** The draft keeps only the coverage level and how it was obtained. */
export const withCouncil = (draft: Draft, council: Council, source: CouncilSource): Draft => ({
  ...draft,
  council,
  councilSource: source,
});

export const COUNCIL_CHOICES: { value: Council; label: string; hint: string }[] = [
  { value: "GLASGOW_CITY", label: "Glasgow City", hint: "Fully covered" },
  { value: "OTHER", label: "Somewhere else in Scotland", hint: "Some council tax help won't be checked" },
  { value: "UNKNOWN", label: "Not sure", hint: "Some council tax help won't be checked" },
];

/** Review row text. Never the postcode: it is gone by now. */
export function councilSummary(draft: Pick<Draft, "council" | "councilSource">): string | null {
  if (!draft.council) return null;
  if (draft.councilSource === "postcode")
    return draft.council === "GLASGOW_CITY" ? "Glasgow City, from your postcode" : "Outside Glasgow City, from your postcode";
  return draft.council === "GLASGOW_CITY" ? "Glasgow City" : draft.council === "OTHER" ? "Somewhere else in Scotland" : null;
}
