// Consumed subset of api/openapi.yaml (0.6.0). Money is integer GBP pence.

export type Council = "GLASGOW_CITY" | "OTHER" | "UNKNOWN";
export type Mode = "live" | "offline_demo";
export type Relationship = "self" | "partner" | "child" | "other";

export interface Person {
  id: string;
  age: number;
  full_time_student?: boolean | null;
  employment_income_annual_pence?: number;
  relationship_to_applicant: Relationship;
}

export type AnswerValue = string | number | boolean | null;

export interface Answer {
  question_id: string;
  value: AnswerValue;
}

export interface Facts {
  council: Council;
  people: Person[];
  rent_annual_pence?: number;
  council_tax_annual_pence?: number;
  capital_pence?: number;
  already_claimed_ids?: string[];
  answers?: Answer[];
}

export interface ApiError {
  code: string;
  message: string;
  details: { path: string; message: string }[];
}

export type Badge = "model_estimate" | "curated_official_rule" | "stale" | "synthetic" | "conflict";

export interface Source {
  id: string;
  url: string;
  last_checked_at: string | null;
  verification: "verified" | "unverified_check_before_build";
  badge: Badge;
  effective_from?: string | null;
  effective_to?: string | null;
  licence?: string | null;
  role?: "calculation_provider" | "decision_data" | "freshness_only";
}

export interface Envelope<T> {
  data: T | null;
  errors: ApiError[];
  degraded: boolean;
  provenance: Source[];
  engine_version: string | null;
  snapshot_id: string | null;
}

export type ValueBasis =
  | "first_year_cash"
  | "first_year_bill_saving"
  | "restricted_savings"
  | "unknown"
  | "first_year_portfolio";

export interface Range {
  lower_pence: number | null;
  upper_pence: number | null;
  value_basis: ValueBasis;
}

export interface Action {
  entitlement_id: string;
  expected_first_year_value_pence: number | null;
  base_scenario_first_year_value_pence: number | null;
  rank: number;
  eligibility: "eligible" | "conditional" | "unknown";
  value: Range;
  likelihood: "certain" | "likely" | "possible";
  rule_ids: string[];
  source_ids: string[];
  prerequisite_ids: string[];
  apply_url: string | null;
  effort_minutes_range: { lower: number; upper: number; basis: string };
  exclusive_group: string | null;
  assumptions: string[];
  ongoing_obligations: string[];
  waiting_time_note: string;
  risks: string[];
}

export interface Reconciliation {
  entitlement_id: string;
  model_annual_pence: number | null;
  adjusted_annual_pence: number | null;
  status: "overridden" | "unresolved";
  reason: string;
  rule_ids: string[];
}

export interface FinancialInformation {
  id: string;
  information: string;
  required_contribution_note: string;
  risks: string[];
  source_ids: string[];
}

export interface CouncilTaxLiability {
  baseline_annual_pence: number | null;
  route: "exempt" | "single_person_discount" | "none" | "unknown";
  residual_before_ctr_annual_pence: number | null;
  ctr_annual_pence: number | null;
}

/** A candidate left out of the selected plan, and why (ADR 0012). Explanation only. */
export interface TradeOff {
  entitlement_id: string;
  reason: "exclusive_route" | "prerequisite_slot" | "lower_value" | "adds_nothing" | "unknown_value";
  versus_entitlement_ids: string[];
  best_plan_with_it: string[] | null;
  base_difference_first_year_pence: number | null;
  explanation: string;
}

export interface Assessment {
  earnings_scenarios: { employment_income_annual_pence: number; net_household_income_annual_pence: number | null; reconciled: boolean }[];
  headline: Range;
  actions: Action[];
  sources: Source[];
  reconciliations: Reconciliation[];
  omitted_entitlement_ids: string[];
  rule_pack_version: string;
  model_version: string | null;
  financial_information: FinancialInformation[];
  ranking: {
    objective: "expected_first_year_incremental_value";
    calibrated: boolean;
    assumptions: string[];
    sensitivity_note: string;
    quick_wins_max_minutes: number | null;
    feasible_portfolio_count: number;
  };
  council_tax_liability: CouncilTaxLiability;
  estimate_notice: string;
  referral_urls: string[];
  trade_offs: TradeOff[];
}

export interface Question {
  id: string;
  prompt: string;
  why: string;
  answer_type: "boolean" | "number" | "integer" | "choice" | "date" | "id";
  choices: string[];
  can_skip: boolean;
  unit?: "pence" | "count" | "hours" | null;
  minimum?: number | null;
  maximum?: number | null;
  decision_impact: "changes_plan" | "changes_amount" | "completes_evidence";
  impact_note: string;
}

export interface NextQuestion {
  complete: boolean;
  question: Question | null;
  /** Answered and skipped questions the engine used, in asking order (ADR 0014). */
  settled_question_ids: string[];
  /** Supplied answers or skips that no longer apply: ignored by the engine; drop them. */
  stale_question_ids: string[];
}

export interface Entitlement {
  method: "policyengine" | "own_rule" | "curated" | "signpost";
  required_inputs: string[];
  rule_ids: string[];
  source_ids: string[];
  verification: Source["verification"];
  id: string;
  name: string;
  scope: "core" | "secondary_information";
}

export interface Catalogue {
  entitlements: Entitlement[];
  sources: Source[];
}

export interface Rule {
  exclusive_group: string | null;
  prerequisite_ids: string[];
  affected_amounts: string[];
  value_base: string;
  id: string;
  version: string;
  jurisdiction: string;
  effective_from: string | null;
  effective_to: string | null;
  predicates: string[];
  explanation_template: string;
  sources: Source[];
  verification: "verified" | "unverified_check_before_build";
}

export interface SourceHealth {
  sources: {
    source_id: string;
    status: "available" | "stale" | "unavailable" | "unknown";
    checked_at: string | null;
    version: string | null;
  }[];
}

/** POST /councils/resolve. Never echoes the postcode. */
export interface CouncilResolution {
  council: Council;
  /** True only for councils with reviewed rules (Glasgow City). */
  supported: boolean;
  /** Also true for OTHER: outside supported coverage, not a failed lookup. */
  manual_selection_required: boolean;
}
