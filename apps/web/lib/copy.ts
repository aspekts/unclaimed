// Frontend-owned wording. Names come from GET /v1/entitlements; these are fallbacks.
import type { CouncilTaxLiability, Facts, Reconciliation, Source, ValueBasis } from "./types";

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

// `likelihood` is a qualitative evidence label (contract), never a probability or a decision.
export const LIKELIHOOD = { certain: "Strong", likely: "Moderate", possible: "Limited" } as const;
export const LIKELIHOOD_LABEL = "Evidence from your answers";

export const BADGES = {
  model_estimate: "Model estimate",
  curated_official_rule: "Official rule",
  stale: "Out of date",
  synthetic: "Synthetic",
  conflict: "Sources disagree",
} as const;

export const COUNCILS = {
  GLASGOW_CITY: "Glasgow City",
  OTHER: "Outside Glasgow City",
  UNKNOWN: "Not sure",
} as const;

const REFERRALS: Record<string, { name: string; note: string; studentsOnly?: boolean }> = {
  "www.cas.org.uk": { name: "Citizens Advice Scotland", note: "Free, confidential help with benefits and money" },
  "www.gla.ac.uk": { name: "UofG Money Advice", note: "For University of Glasgow students", studentsOnly: true },
};

export const host = (url: string) => {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
};

export const referral = (url: string) => REFERRALS[host(url)] ?? { name: host(url).replace(/^www\./, ""), note: "Free advice" };

/** Referral routing, not eligibility: student services only when someone says they're a full-time student. */
export const referralsFor = (urls: string[], facts: Facts) => {
  const student = facts.people.some((p) => p.full_time_student === true);
  return urls.filter((url) => student || !REFERRALS[host(url)]?.studentsOnly);
};

export const ADVICE_URL = "https://www.cas.org.uk/";

export const entitlementName = (id: string, catalogue: Record<string, string>) =>
  catalogue[id] ?? ENTITLEMENTS[id]?.name ?? id;

// The route is the backend's; we only name it. Other routes keep the catalogue name.
const CTAX_ROUTES: Partial<Record<CouncilTaxLiability["route"], { name: string; task: string }>> = {
  exempt: { name: "Council tax exemption", task: "the council tax exemption" },
  single_person_discount: { name: "Single person council tax discount", task: "the single person discount" },
};

export const actionName = (id: string, catalogue: Record<string, string>, route?: CouncilTaxLiability["route"]) =>
  (id === "council-tax-relief" && route && CTAX_ROUTES[route]?.name) || entitlementName(id, catalogue);

/** CTA when there's no checked application link. Never a guessed URL: it opens a referral. */
export const adviserCta = (id: string, route?: CouncilTaxLiability["route"]) => {
  const task = id === "council-tax-relief" && route && CTAX_ROUTES[route]?.task;
  return task ? `Ask an adviser about ${task}` : "Ask an adviser how to apply";
};

/**
 * Plain lead-in for a reconciliation, built only from its entitlement and status.
 * The rule's own explanation and the raw `reason` are shown separately (ADR 0011).
 */
export function reconciliationLead(r: Pick<Reconciliation, "entitlement_id" | "status">, name: string, inPlan: boolean) {
  if (r.status === "overridden") {
    return inPlan ? `A rule check changed our estimate for ${name}.` : `A rule check replaced our estimate for ${name}, so it isn't in your plan.`;
  }
  return inPlan
    ? `We couldn't settle an estimate for ${name}, so treat this amount with care.`
    : `We couldn't settle an estimate for ${name}, so it isn't in your plan.`;
}

// Fallback titles until `Source` carries one (backend gap). The ID is always shown alongside.
export const SOURCE_TITLES: Record<string, string> = {
  "gov-uk-uc-students": "Universal Credit and students (GOV.UK)",
  "uc-regulations-2013-reg-14": "Universal Credit Regulations 2013, regulation 14",
  "ctr-scotland-regulations-2021": "Council Tax Reduction (Scotland) Regulations 2021",
  "mygov-council-tax-discounts": "Council tax discounts, exemptions and reductions (mygov.scot)",
  "mygov-scottish-child-payment": "Scottish Child Payment (mygov.scot)",
  "transport-scotland-ypfbt": "Young Persons' Free Bus Travel Scheme (Transport Scotland)",
  "ofcom-social-tariffs-guidance": "Social tariffs for broadband and phone (Ofcom)",
  "ofcom-social-tariffs": "Social tariffs for broadband and phone (Ofcom)",
  "gov-scot-council-tax-by-band-2026-27": "Council tax by band, 2026 to 2027 (Scottish Government)",
  policyengine: "PolicyEngine UK benefits model",
  "synthetic-geography": "Made-up example addresses (sample data)",
};

export const sourceTitle = (id: string) => SOURCE_TITLES[id] ?? id;

/** One provenance tag: the badge, or a single caution tag when the source isn't verified yet. */
export const sourceTag = (src: Pick<Source, "badge" | "verification">) =>
  src.verification === "verified"
    ? { label: BADGES[src.badge], caution: src.badge === "stale" || src.badge === "conflict" }
    : { label: `${BADGES[src.badge]}, not yet verified`, caution: true };
