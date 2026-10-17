// Frontend-owned wording. Names come from GET /v1/entitlements; these are fallbacks.
import type { ValueBasis } from "./types";

export type GroupIcon = "wallet" | "heart" | "receipt" | "house" | "wifi" | "bus";

export const ENTITLEMENTS: Record<string, { name: string; icon: GroupIcon; blurb: string; claimLabel?: string; claimHint?: string }> = {
  "universal-credit": {
    name: "Universal Credit",
    icon: "wallet",
    blurb: "Monthly payment if your income is low or you're out of work",
  },
  "scottish-child-payment": {
    name: "Scottish Child Payment",
    icon: "heart",
    blurb: "Weekly payment for each child under 16, if you get certain benefits",
  },
  "council-tax-reduction": {
    name: "Council Tax Reduction",
    icon: "receipt",
    blurb: "Lowers your council tax bill if your income is low",
  },
  "council-tax-relief": {
    name: "Council tax exemption or discount",
    icon: "house",
    blurb: "No bill, or 25% off, depending on who lives with you",
    claimLabel: "Council tax exemption or single person discount",
    claimHint: "Shown on your council tax bill",
  },
  "broadband-social-tariff": {
    name: "Broadband social tariff",
    icon: "wifi",
    blurb: "Cheaper broadband if you get certain benefits",
  },
  "young-persons-free-bus": {
    name: "Young Persons' Free Bus Travel",
    icon: "bus",
    blurb: "Free bus travel in Scotland if you're aged 5 to 21",
    claimHint: "A National Entitlement Card with free bus travel",
  },
};

// Who makes the decision, named in plain text only (no implied endorsement).
export const DECIDES: Record<string, string> = {
  "universal-credit": "The DWP decides your award.",
  "scottish-child-payment": "Social Security Scotland decides.",
  "council-tax-reduction": "Your council decides.",
  "council-tax-relief": "Your council decides.",
  "broadband-social-tariff": "Your broadband provider decides.",
  "young-persons-free-bus": "Your council issues the card.",
};

export const EXCLUSIVE_GROUPS: Record<string, string> = {
  "council-tax-liability-route":
    "Only one council tax route can apply: a full exemption or a discount. This is the one that fits your household.",
};

export const VALUE_BASIS: Record<ValueBasis, string> = {
  first_year_cash: "cash payment",
  first_year_bill_saving: "off your bill",
  restricted_savings: "money you'd no longer spend",
  unknown: "amount not known",
  first_year_portfolio: "all together",
};

export const ELIGIBILITY = {
  eligible: "Eligible",
  conditional: "Conditional",
  unknown: "Not sure yet",
} as const;

export const LIKELIHOOD = { certain: "Certain", likely: "Likely", possible: "Possible" } as const;

export const BADGES = {
  model_estimate: "Model estimate",
  curated_official_rule: "Official rule",
  stale: "Out of date",
  synthetic: "Synthetic",
  conflict: "Sources disagree",
} as const;

export const COUNCILS = {
  GLASGOW_CITY: "Glasgow City",
  OTHER: "Another council",
  UNKNOWN: "Not sure",
} as const;

const REFERRALS: Record<string, { name: string; note: string }> = {
  "www.cas.org.uk": { name: "Citizens Advice Scotland", note: "Free, confidential help with benefits and money" },
  "www.gla.ac.uk": { name: "UofG Money Advice", note: "For University of Glasgow students" },
};

export const host = (url: string) => {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
};

export const referral = (url: string) => REFERRALS[host(url)] ?? { name: host(url).replace(/^www\./, ""), note: "Free advice" };

export const ADVICE_URL = "https://www.cas.org.uk/";

export const entitlementName = (id: string, catalogue: Record<string, string>) =>
  catalogue[id] ?? ENTITLEMENTS[id]?.name ?? id;
