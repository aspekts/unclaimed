import type { Source, SourceHealth } from "../../../lib/types";

export const BADGES: Record<Source["badge"], string> = {
  model_estimate: "Model estimate — calculated by a model; confirm with the awarding body.",
  curated_official_rule: "Official rule — selected and interpreted by Unclaimed; verification is shown separately.",
  stale: "Out of date — this evidence may no longer reflect the current rules.",
  synthetic: "Synthetic — example evidence, not a live official source.",
  conflict: "Conflicting evidence — sources disagree; confirm before claiming.",
};
export const PURPOSE: Record<string, string> = {
  "gov-uk-uc-students": "Universal Credit student rules",
  "uc-regulations-2013-reg-14": "Universal Credit student rules",
  "ctr-scotland-regulations-2021": "Council Tax Reduction student rules",
  "mygov-council-tax-discounts": "Council-tax discount route",
  "mygov-scottish-child-payment": "Scottish Child Payment",
  "transport-scotland-ypfbt": "Free bus travel",
  "ofcom-social-tariffs-guidance": "Broadband social tariff rules",
  "gov-scot-council-tax-by-band-2026-27": "Glasgow council-tax band bills",
  "ofcom-social-tariffs": "Broadband offers snapshot",
  "postcodes-io": "Postcode-to-council lookup",
  policyengine: "Calculation estimates",
};
export const ATTRIBUTION = "Contains public sector information licensed under the Open Government Licence v3.0. Sources: GOV.UK, legislation.gov.uk, mygov.scot, Transport Scotland and The Scottish Government (Council Tax by band 2026-27). Social tariff information © Ofcom copyright, from Ofcom's social tariffs page. Estimates use PolicyEngine UK (AGPL-3.0). Unclaimed is not official advice.";
export const POSTCODE_ATTRIBUTION = "Contains OS data © Crown copyright and database right; contains Royal Mail data © Royal Mail copyright and database right; source: Office for National Statistics licensed under the Open Government Licence v3.0.";

/** Union by identity; keep differing evidence records and every health observation. */
export function sourceRows(sources: Source[], health: SourceHealth["sources"]) {
  const rows = new Map<string, { id: string; evidence: Source[]; health: SourceHealth["sources"] }>();
  const row = (id: string) => {
    if (!rows.has(id)) rows.set(id, { id, evidence: [], health: [] });
    return rows.get(id)!;
  };
  for (const source of sources) {
    const evidence = row(source.id).evidence;
    if (!evidence.some((previous) => JSON.stringify(previous) === JSON.stringify(source))) evidence.push(source);
  }
  for (const observation of health) row(observation.source_id).health.push(observation);
  return [...rows.values()];
}
