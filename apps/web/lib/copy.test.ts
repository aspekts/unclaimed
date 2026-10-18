// Run: npm test (node --test with native type stripping)
import assert from "node:assert/strict";
import { test } from "node:test";
import { LIKELIHOOD, actionName, adviserCta, reconciliationLead, referralsFor, sourceTag, sourceTitle } from "./copy.ts";
import { SAMPLES } from "./samples.ts";

const CAS = "https://www.cas.org.uk/";
const UOFG = "https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/";

test("likelihood wording is qualitative, never a probability or a determination", () => {
  for (const label of Object.values(LIKELIHOOD)) {
    assert.doesNotMatch(label, /\d|%|certain|eligible|definite|guarantee/i);
  }
});

test("the council-tax action is named from the backend route, never guessed", () => {
  assert.equal(actionName("council-tax-relief", {}, "exempt"), "Council tax exemption");
  assert.equal(actionName("council-tax-relief", {}, "single_person_discount"), "Single person council tax discount");
  const catalogue = { "council-tax-relief": "Council tax exemption or single person discount" };
  assert.equal(actionName("council-tax-relief", catalogue, "unknown"), catalogue["council-tax-relief"]);
  assert.equal(actionName("council-tax-relief", catalogue, "none"), catalogue["council-tax-relief"]);
  assert.equal(actionName("universal-credit", {}, "exempt"), "Universal Credit");
});

test("the referral CTA names the task", () => {
  assert.equal(adviserCta("council-tax-relief", "single_person_discount"), "Ask an adviser about the single person discount");
  assert.equal(adviserCta("council-tax-relief", "exempt"), "Ask an adviser about the council tax exemption");
  assert.equal(adviserCta("council-tax-relief", "unknown"), "Ask an adviser how to apply");
  assert.equal(adviserCta("broadband-social-tariff"), "Ask an adviser how to apply");
});

test("reconciliation lead-ins use only the name and status", () => {
  const overridden = reconciliationLead({ entitlement_id: "universal-credit", status: "overridden" }, "Universal Credit", false);
  assert.equal(overridden, "A rule check replaced our estimate for Universal Credit, so it isn't in your plan.");
  const unresolved = reconciliationLead({ entitlement_id: "council-tax-reduction", status: "unresolved" }, "Council Tax Reduction", false);
  assert.equal(unresolved, "We couldn't settle an estimate for Council Tax Reduction, so it isn't in your plan.");
  assert.match(reconciliationLead({ entitlement_id: "x", status: "overridden" }, "X", true), /^A rule check changed our estimate for X\.$/);
});

test("sources get a human title with the ID as fallback", () => {
  assert.equal(sourceTitle("uc-regulations-2013-reg-14"), "Universal Credit Regulations 2013, regulation 14");
  assert.equal(sourceTitle("some-new-source"), "some-new-source");
});

test("an unverified source gets one caution tag, not 'Official rule' beside 'Not yet verified'", () => {
  assert.deepEqual(sourceTag({ badge: "curated_official_rule", verification: "unverified_check_before_build" }), {
    label: "Official rule, not yet verified",
    caution: true,
  });
  assert.deepEqual(sourceTag({ badge: "curated_official_rule", verification: "verified" }), { label: "Official rule", caution: false });
  assert.deepEqual(sourceTag({ badge: "stale", verification: "verified" }), { label: "Out of date", caution: true });
});

test("student advice is offered only when someone is a full-time student", () => {
  assert.deepEqual(referralsFor([CAS, UOFG], SAMPLES.jamie), [CAS]);
  assert.deepEqual(referralsFor([CAS, UOFG], SAMPLES.alex), [CAS, UOFG]);
  const unsure = { ...SAMPLES.jamie, people: [{ ...SAMPLES.jamie.people[0], full_time_student: null }] };
  assert.deepEqual(referralsFor([CAS, UOFG], unsure), [CAS]);
});
