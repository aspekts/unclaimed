// The landing page's worked example: Jamie, a sample household. Every figure is copied from the
// consumer fixture data/fixtures/jamie-response-full.json (and, for the trade-off fields, the
// version on feat/trade-off-explanations), and landing-example.test.ts holds them to it. The
// landing page never calculates or reranks anything; it only quotes this recorded result.
import type { Range } from "./types";

export type ExampleAction = { id: string; name: string; value: Range; note: string };

export const JAMIE_EXAMPLE = {
  /** The response's estimate_notice, printed above the example like every result. */
  estimateNotice: "Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.",
  actions: [
    {
      id: "universal-credit",
      name: "Universal Credit",
      value: { lower_pence: 886223, upper_pence: 925610, value_basis: "first_year_cash" },
      note: "Paid monthly",
    },
    {
      id: "scottish-child-payment",
      name: "Scottish Child Payment",
      value: { lower_pence: 104340, upper_pence: 126900, value_basis: "first_year_cash" },
      note: "Needs Universal Credit first",
    },
    {
      id: "council-tax-relief",
      name: "Single person discount",
      value: { lower_pence: 32307, upper_pence: 35000, value_basis: "first_year_bill_saving" },
      note: "Off the council tax bill",
    },
  ] satisfies ExampleAction[],
  /** council_tax_liability: the bill before any discount, and what is left after the single person discount. */
  councilTaxBillPence: 140000,
  afterDiscountPence: 105000,
  /** ranking.feasible_portfolio_count (trade-off explanations, PR #23). */
  feasiblePortfolioCount: 15,
  /** trade_offs[] entries with reason unknown_value, in fixture order (PR #23). */
  leftOutUnknown: ["broadband-social-tariff", "council-tax-reduction"],
  /** trade_offs[].explanation for Council Tax Reduction: the backend's template text, quoted verbatim. */
  ctrExplanation: "Council Tax Reduction has an unknown value and did not get a slot in this plan.",
} as const;
