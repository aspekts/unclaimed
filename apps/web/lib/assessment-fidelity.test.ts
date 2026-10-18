import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import {
  assessmentRange,
  citations,
  excludedCandidates,
  ESTIMATE_NOTICE,
  moneyPoint,
  STATUS_EXPLANATIONS,
  attribution,
} from "./citations.ts";
import { difference, tradeOffsFor, TRADE_OFF_LABELS } from "./trade-offs.ts";
import { isResponseData } from "./response-shapes.ts";
import type { Assessment, Envelope, Source } from "./types.ts";

for (const directory of [
  new URL("../../../data/fixtures/", import.meta.url),
  new URL("./test-fixtures/trade-off-explanations/", import.meta.url),
]) {
  for (const file of readdirSync(directory).filter(
    (name) => name.includes("response") && name.endsWith(".json"),
  )) {
    const envelope: Envelope<Assessment> = JSON.parse(
      readFileSync(new URL(file, directory), "utf8"),
    );
    test(`${directory.pathname.split("/").at(-2)}/${file}: faithful assessment selectors`, () => {
      const data = envelope.data;
      if (!data) {
        assert.ok(envelope.errors.length);
        return;
      }
      assert.equal(isResponseData("/assessments", data), true);
      assert.equal(data.estimate_notice, ESTIMATE_NOTICE);
      const before = structuredClone(data);
      for (const action of data.actions) {
        const refs = citations(action.source_ids, data);
        assert.deepEqual(
          refs.map((ref) => ref.id),
          action.source_ids,
        );
        assert.ok(refs.length, `${action.entitlement_id} has no citations`);
        for (const ref of refs)
          assert.ok(ref.source, `Missing source ${ref.id}`);
        for (const pence of [
          action.value.lower_pence,
          action.value.upper_pence,
          action.expected_first_year_value_pence,
          action.base_scenario_first_year_value_pence,
        ]) {
          const text = moneyPoint(pence);
          if (pence === null)
            assert.equal(text, "Not enough verified information to estimate");
          else
            assert.equal(
              Number(text.split(" – ")[0].replace(/[^\d]/g, "")),
              pence,
            );
        }
      }
      const excluded = excludedCandidates(data);
      assert.equal(
        new Set(excluded.map((item) => item.id)).size,
        excluded.length,
      );
      assert.deepEqual(
        excluded.map((item) => item.id),
        [
          ...(data.trade_offs ?? []).map((item) => item.entitlement_id),
          ...data.omitted_entitlement_ids,
        ],
      );
      for (const item of excluded) {
        assert.ok(
          !data.actions.some((action) => action.entitlement_id === item.id),
        );
        if (item.tradeOff) {
          assert.ok(TRADE_OFF_LABELS[item.tradeOff.reason]);
          assert.equal(
            item.tradeOff.explanation,
            data.trade_offs!.find(
              (tradeOff) => tradeOff.entitlement_id === item.id,
            )!.explanation,
          );
          const pence = item.tradeOff.base_difference_first_year_pence;
          if (pence !== null)
            assert.equal(
              Math.round(
                Number(difference(pence).replace(/[^\d.-]/g, "")) * 100,
              ),
              pence,
            );
        }
      }
      for (const source of data.sources)
        assert.ok(STATUS_EXPLANATIONS[source.badge]);
      assert.deepEqual(
        data,
        before,
        "selectors must not mutate or rerank backend values",
      );
    });
  }
}

test("citation gaps remain visible and the assessment register is authoritative", () => {
  assert.deepEqual(citations(["missing"], { sources: [] }), [
    { id: "missing", source: null },
  ]);
});
test("all statuses have plain language; Ofcom is never attributed as OGL", () => {
  assert.equal(Object.keys(STATUS_EXPLANATIONS).length, 5);
  assert.match(
    attribution({ id: "ofcom-social-tariffs", licence: "OGL v3" } as Source),
    /Ofcom copyright.*Not OGL/,
  );
});
test("null, zero and non-whole pounds are distinct, without rounding", () => {
  assert.equal(moneyPoint(null), "Not enough verified information to estimate");
  assert.equal(moneyPoint(0), "£0.00 – £0.00");
  assert.equal(
    assessmentRange({
      lower_pence: 12345,
      upper_pence: 12346,
      value_basis: "first_year_cash",
    }),
    "£123.45 – £123.46",
  );
});
test("contract 0.5.0 trade-off fields are required and strictly reject malformed values", () => {
  const fixture = JSON.parse(
    readFileSync(
      new URL(
        "./test-fixtures/trade-off-explanations/jamie-response-full.json",
        import.meta.url,
      ),
      "utf8",
    ),
  ).data;
  const withoutTradeOffs = structuredClone(fixture);
  delete withoutTradeOffs.trade_offs;
  assert.equal(isResponseData("/assessments", withoutTradeOffs), false);
  const withoutCount = structuredClone(fixture);
  delete withoutCount.ranking.feasible_portfolio_count;
  assert.equal(isResponseData("/assessments", withoutCount), false);
  for (const bad of [-1, 1.5, null, "4"])
    assert.equal(
      isResponseData("/assessments", {
        ...fixture,
        ranking: { ...fixture.ranking, feasible_portfolio_count: bad },
      }),
      false,
    );
  const item = fixture.trade_offs[0];
  assert.ok(item);
  for (const [key, bad] of Object.entries({
    reason: "guess",
    best_plan_with_it: "x",
    versus_entitlement_ids: [3],
    base_difference_first_year_pence: -1,
    explanation: null,
    extra: true,
  })) {
    assert.equal(
      isResponseData("/assessments", {
        ...fixture,
        trade_offs: [{ ...item, [key]: bad }],
      }),
      false,
      key,
    );
  }
  for (const key of Object.keys(item)) {
    const broken = { ...item };
    delete broken[key];
    assert.equal(
      isResponseData("/assessments", { ...fixture, trade_offs: [broken] }),
      false,
      key,
    );
  }
});

// Contract variants not present in #23's frozen consumer fixtures. These are transport
// examples only: no policy claim and no locally calculated comparison explanation.
test("all comparison reasons, explicit opponents and null portfolios are displayed without inference", () => {
  for (const reason of Object.keys(
    TRADE_OFF_LABELS,
  ) as (keyof typeof TRADE_OFF_LABELS)[]) {
    const comparison = {
      entitlement_id: "candidate",
      reason,
      versus_entitlement_ids: ["selected"],
      best_plan_with_it: null,
      base_difference_first_year_pence: 12345,
      explanation: "Synthetic comparison text for a display test.",
    };
    assert.deepEqual(tradeOffsFor([comparison]), [comparison]);
    assert.deepEqual(tradeOffsFor([comparison], "selected"), [comparison]);
    assert.deepEqual(tradeOffsFor([comparison], "unrelated"), []);
    assert.equal(
      tradeOffsFor([comparison])[0].explanation,
      comparison.explanation,
    );
    assert.equal(
      difference(comparison.base_difference_first_year_pence),
      "£123.45",
    );
  }
  assert.deepEqual(tradeOffsFor(undefined), []);
});
