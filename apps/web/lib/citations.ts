import type { Assessment, Badge, Range, Source } from "./types";

export const ESTIMATE_NOTICE =
  "Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.";
export const STATUS_EXPLANATIONS: Record<Badge, string> = {
  model_estimate: "A calculation from a model, rather than an award decision.",
  curated_official_rule:
    "An official rule transcribed into the rule pack; the awarding body checks eligibility.",
  stale:
    "This evidence is out of date and needs checking before you rely on it.",
  synthetic: "Made-up example data, rather than evidence of an actual award.",
  conflict:
    "The sources disagree; an estimate may have been changed or withheld.",
};

export function citations(
  ids: string[],
  assessment: Pick<Assessment, "sources">,
) {
  return ids.map((id) => ({
    id,
    source: assessment.sources.find((source) => source.id === id) ?? null,
  }));
}

export function attribution(source: Source): string {
  if (source.id.startsWith("ofcom-"))
    return "Social tariff information © Ofcom copyright, from Ofcom's social tariffs page. Not OGL.";
  if (source.id === "policyengine")
    return "Estimates use PolicyEngine UK (AGPL-3.0).";
  return source.licence
    ? `Licence: ${source.licence}.`
    : "Licence attribution not supplied by the assessment.";
}

export function excludedCandidates(data: Assessment) {
  return [
    ...(data.trade_offs ?? []).map((tradeOff) => ({
      id: tradeOff.entitlement_id,
      tradeOff,
    })),
    ...data.omitted_entitlement_ids.map((id) => ({ id, tradeOff: null })),
  ];
}

/** Exact decimal pounds, including pence; a single scenario is displayed as a point range. */
export function moneyPoint(pence: number | null): string {
  if (pence === null) return "Not enough verified information to estimate";
  const amount = new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: "GBP",
    minimumFractionDigits: 2,
  }).format(pence / 100);
  return `${amount} – ${amount}`;
}

export function assessmentRange(value: Range): string | null {
  if (value.lower_pence === null && value.upper_pence === null) return null;
  const gbp = (p: number) =>
    new Intl.NumberFormat("en-GB", {
      style: "currency",
      currency: "GBP",
      minimumFractionDigits: 2,
    }).format(p / 100);
  if (value.lower_pence === null) return `Up to ${gbp(value.upper_pence!)}`;
  if (value.upper_pence === null) return `At least ${gbp(value.lower_pence)}`;
  return `${gbp(value.lower_pence)} – ${gbp(value.upper_pence)}`;
}
