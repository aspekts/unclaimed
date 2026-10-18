import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { JAMIE_EXAMPLE } from "./landing-example.ts";

const fixture = JSON.parse(readFileSync(new URL("../../../data/fixtures/jamie-response-full.json", import.meta.url), "utf8")).data;

test("the landing example quotes Jamie's recorded plan, in order", () => {
  assert.deepEqual(
    JAMIE_EXAMPLE.actions.map((a) => [a.id, a.value]),
    fixture.actions.map((a: { entitlement_id: string; value: unknown }) => [a.entitlement_id, a.value]),
  );
  assert.equal(JAMIE_EXAMPLE.estimateNotice, fixture.estimate_notice);
  assert.equal(JAMIE_EXAMPLE.councilTaxBillPence, fixture.council_tax_liability.baseline_annual_pence);
  assert.equal(JAMIE_EXAMPLE.afterDiscountPence, fixture.council_tax_liability.residual_before_ctr_annual_pence);
  assert.equal(fixture.council_tax_liability.route, "single_person_discount");
});

// trade_offs and feasible_portfolio_count arrive with PR #23 (feat/trade-off-explanations). Until
// that fixture lands here these checks have nothing to compare, and the figures were copied by hand.
test("the landing example's trade-off figures match the fixture once it has them", (t) => {
  if (!fixture.trade_offs) return t.skip("fixture has no trade_offs yet (PR #23)");
  assert.equal(JAMIE_EXAMPLE.feasiblePortfolioCount, fixture.ranking.feasible_portfolio_count);
  const unknown = fixture.trade_offs.filter((o: { reason: string }) => o.reason === "unknown_value");
  assert.deepEqual(JAMIE_EXAMPLE.leftOutUnknown, unknown.map((o: { entitlement_id: string }) => o.entitlement_id));
  const ctr = unknown.find((o: { entitlement_id: string }) => o.entitlement_id === "council-tax-reduction");
  assert.equal(JAMIE_EXAMPLE.ctrExplanation, ctr.explanation);
  assert.equal(ctr.base_difference_first_year_pence, null);
});
