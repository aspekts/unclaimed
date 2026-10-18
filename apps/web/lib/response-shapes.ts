// Runtime checks for every member the UI reads (everything in types.ts), down to nested items.
// Additional contract fields are retained. contract.test.ts pins these guards to api/openapi.yaml:
// it breaks each member's presence, type, nullability and enum in turn and expects a rejection,
// unless the member is on its explicit list of fields the UI doesn't read.
type Check = (value: unknown) => boolean;
const text: Check = (value) => typeof value === "string";
const bool: Check = (value) => typeof value === "boolean";
const integer: Check = (value) => Number.isSafeInteger(value);
const nullable =
  (check: Check): Check =>
  (value) =>
    value === null || check(value);
const optional =
  (check: Check): Check =>
  (value) =>
    value === undefined || check(value);
const list =
  (check: Check): Check =>
  (value) =>
    Array.isArray(value) && value.every(check);
const oneOf =
  (...values: unknown[]): Check =>
  (value) =>
    values.includes(value);
const fields =
  (members: Record<string, Check>): Check =>
  (value) =>
    typeof value === "object" &&
    value !== null &&
    !Array.isArray(value) &&
    Object.entries(members).every(([key, check]) => check((value as Record<string, unknown>)[key]));

const exact = (members: Record<string, Check>): Check => (value) =>
  fields(members)(value) && Object.keys(value as object).every((key) => key in members);

export const isSource = exact({
  id: text,
  url: text,
  last_checked_at: nullable(text),
  verification: oneOf("verified", "unverified_check_before_build"),
  badge: oneOf("model_estimate", "curated_official_rule", "stale", "synthetic", "conflict"),
  effective_from: optional(nullable(text)),
  effective_to: optional(nullable(text)),
  licence: optional(nullable(text)),
  role: optional(oneOf("calculation_provider", "decision_data", "freshness_only")),
});
const range = fields({
  lower_pence: nullable(integer),
  upper_pence: nullable(integer),
  value_basis: oneOf(
    "first_year_cash",
    "first_year_bill_saving",
    "restricted_savings",
    "unknown",
    "first_year_portfolio",
  ),
});
const strings = list(text);
const action = fields({
  entitlement_id: text,
  expected_first_year_value_pence: nullable(integer),
  base_scenario_first_year_value_pence: nullable(integer),
  rank: integer,
  eligibility: oneOf("eligible", "conditional", "unknown"),
  value: range,
  likelihood: oneOf("certain", "likely", "possible"),
  rule_ids: strings,
  source_ids: strings,
  prerequisite_ids: strings,
  apply_url: nullable(text),
  effort_minutes_range: fields({ lower: integer, upper: integer, basis: text }),
  exclusive_group: nullable(text),
  assumptions: strings,
  ongoing_obligations: strings,
  waiting_time_note: text,
  risks: strings,
});
const nonNegativeInteger: Check = (value) => integer(value) && (value as number) >= 0;
const tradeOff: Check = (value) => fields({
  entitlement_id: text,
  reason: oneOf("exclusive_route", "prerequisite_slot", "lower_value", "adds_nothing", "unknown_value"),
  versus_entitlement_ids: strings,
  best_plan_with_it: nullable(strings),
  base_difference_first_year_pence: nullable(nonNegativeInteger),
  explanation: text,
})(value) && Object.keys(value as object).every((key) => ["entitlement_id", "reason", "versus_entitlement_ids", "best_plan_with_it", "base_difference_first_year_pence", "explanation"].includes(key));
const assessment = fields({
  earnings_scenarios: list(fields({ employment_income_annual_pence: nonNegativeInteger, net_household_income_annual_pence: nullable(integer), reconciled: bool })),
  headline: range,
  actions: list(action),
  sources: list(isSource),
  reconciliations: list(
    fields({
      entitlement_id: text,
      model_annual_pence: nullable(integer),
      adjusted_annual_pence: nullable(integer),
      status: oneOf("overridden", "unresolved"),
      reason: text,
      rule_ids: strings,
    }),
  ),
  omitted_entitlement_ids: strings,
  rule_pack_version: text,
  model_version: nullable(text),
  financial_information: list(
    fields({ id: text, information: text, required_contribution_note: text, risks: strings, source_ids: strings }),
  ),
  ranking: fields({
    objective: oneOf("expected_first_year_incremental_value"),
    calibrated: bool,
    assumptions: strings,
    sensitivity_note: text,
    quick_wins_max_minutes: nullable(integer),
    feasible_portfolio_count: nonNegativeInteger,
  }),
  council_tax_liability: fields({
    baseline_annual_pence: nullable(integer),
    route: oneOf("exempt", "single_person_discount", "none", "unknown"),
    residual_before_ctr_annual_pence: nullable(integer),
    ctr_annual_pence: nullable(integer),
  }),
  estimate_notice: oneOf("Estimate only — not an eligibility determination. Confirm with the awarding body before claiming."),
  referral_urls: strings,
  trade_offs: list(tradeOff),
});
const question = exact({
  id: text,
  prompt: text,
  why: text,
  answer_type: oneOf("boolean", "number", "integer", "choice", "date", "id"),
  choices: strings,
  can_skip: bool,
  unit: optional(oneOf("pence", "count", "hours", null)),
  minimum: optional(nullable(integer)),
  maximum: optional(nullable(integer)),
  decision_impact: oneOf("changes_plan", "changes_amount", "completes_evidence"),
  impact_note: text,
});
const nextQuestion: Check = (value) => {
  const members = { complete: bool, question: nullable(question), settled_question_ids: strings, stale_question_ids: strings };
  if (!exact(members)(value)) return false;
  const next = value as { complete: boolean; question: unknown };
  return next.complete === (next.question === null);
};
const catalogue = exact({
  entitlements: list(exact({ id: text, name: text, scope: oneOf("core", "secondary_information"),
    method: oneOf("policyengine", "own_rule", "curated", "signpost"),
    required_inputs: strings, rule_ids: strings, source_ids: strings,
    verification: oneOf("verified", "unverified_check_before_build"),
  })),
  sources: list(isSource),
});
const rule = exact({
  exclusive_group: nullable(text),
  prerequisite_ids: strings,
  affected_amounts: strings,
  value_base: text,
  id: text,
  version: text,
  jurisdiction: text,
  effective_from: nullable(text),
  effective_to: nullable(text),
  predicates: strings,
  explanation_template: text,
  sources: list(isSource),
  verification: oneOf("verified", "unverified_check_before_build"),
});
const health = exact({
  sources: list(
    exact({
      source_id: text,
      status: oneOf("available", "stale", "unavailable", "unknown"),
      checked_at: nullable(text),
      version: nullable(text),
    }),
  ),
});

const councilResolution = fields({
  council: oneOf("GLASGOW_CITY", "OTHER", "UNKNOWN"),
  supported: bool,
  manual_selection_required: bool,
});

export function isResponseData(path: string, value: unknown): boolean {
  if (path === "/assessments") return assessment(value);
  if (path === "/questions/next") return nextQuestion(value);
  if (path === "/entitlements") return catalogue(value);
  if (path.startsWith("/rules/")) return rule(value);
  if (path === "/sources/health") return health(value);
  if (path === "/councils/resolve") return councilResolution(value);
  return false;
}
