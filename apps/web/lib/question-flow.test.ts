import assert from "node:assert/strict";
import { test } from "node:test";
import { back, emptyFollowUps, forward, reconcile, requestKey, saveAnswer } from "./question-flow.ts";
import type { AnswerRecord } from "./store";
import type { Facts, Question } from "./types";
const question = (id: string): Question => ({ id, prompt: id, why: "Evidence", decision_impact: "changes_plan", impact_note: "May change the plan", answer_type: "boolean", choices: [], can_skip: true });
const answer = (id: string, value = true, skipped = false): AnswerRecord => ({ question_id: id, value, skipped, prompt: id, display: skipped ? "Not sure" : String(value), question: question(id) });
const facts: Facts = { council: "GLASGOW_CITY", people: [], already_claimed_ids: ["b", "a"] };

test("engine pruning retains independent answers and counts only answered removals", () => {
  const f = { ...emptyFollowUps(), byId: { child: answer("child"), disability: answer("disability"), skipped: answer("skipped", false, true), broadband: answer("broadband") } };
  const r = reconcile(f, { complete: true, question: null, settled_question_ids: ["child", "broadband"], stale_question_ids: ["disability", "skipped"] }, "request");
  assert.deepEqual(Object.keys(r.followUps.byId), ["child", "broadband"]);
  assert.equal(r.removedCount, 1);
  assert.ok(f.byId.disability, "does not mutate the previous state");
  const reenabled = reconcile(r.followUps, { complete: false, question: question("disability"), settled_question_ids: ["child", "broadband"], stale_question_ids: [] }, "changed-child");
  assert.equal(reenabled.followUps.byId.disability, undefined, "re-asked question has no saved value");
});

test("Back and unchanged Continue walk the cached path without invalidating its request", () => {
  const f = { ...emptyFollowUps(), byId: { a: answer("a"), b: answer("b") }, path: ["a", "b"], last: { key: "same", next: question("c"), complete: false } };
  const previous = back(f);
  assert.equal(previous.cursor, "b");
  assert.equal(back(previous).cursor, "a");
  assert.equal(forward(back(previous)).cursor, "b");
  const continued = saveAnswer(previous, answer("b"));
  assert.equal(continued.cursor, null);
  assert.equal(continued.last, f.last);
  assert.equal(requestKey(facts, continued.byId), requestKey(facts, f.byId));
  const changed = saveAnswer(previous, answer("b", false));
  assert.equal(changed.last, null);
  assert.ok(changed.byId.a, "editing one answer does not truncate another");
});

test("request key ignores claimed and answer insertion order, and includes skips and values", () => {
  const a = { a: answer("a"), b: answer("b") };
  assert.equal(requestKey(facts, a), requestKey({ ...facts, already_claimed_ids: ["a", "b"] }, { b: a.b, a: a.a }));
  assert.notEqual(requestKey(facts, a), requestKey(facts, { ...a, b: answer("b", false) }));
  assert.notEqual(requestKey(facts, a), requestKey(facts, { ...a, b: answer("b", true, true) }));
});
