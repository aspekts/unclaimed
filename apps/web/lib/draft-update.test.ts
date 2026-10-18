import assert from "node:assert/strict";
import { test } from "node:test";
import { applyDraftEdit, type IntakeState } from "./draft-update.ts";
import { emptyDraft } from "./facts.ts";

function answered(): IntakeState {
  const draft = emptyDraft();
  draft.council = "Glasgow City";
  return {
    draft,
    answers: [{ question_id: "broadband-cost", value: 3000, prompt: "Monthly cost", display: "£30", skipped: false }],
    sample: null,
    result: null,
    answersCleared: false,
    questionIndex: 0,
  };
}

test("revisiting or normalising the same facts retains committed follow-up answers", () => {
  const state = answered();
  assert.equal(applyDraftEdit(state, { ...state.draft }), state);
  const updated = applyDraftEdit(state, { ...state.draft, council: " glasgow  city " });
  assert.equal(updated.answers, state.answers);
  assert.equal(updated.questionIndex, 0);
  assert.equal(updated.answersCleared, false);
});

test("changed facts clear follow-ups and keep the explanatory notice through further edits", () => {
  const state = answered();
  const updated = applyDraftEdit(state, { ...state.draft, rent: "600" });
  assert.deepEqual(updated.answers, []);
  assert.equal(updated.questionIndex, null);
  assert.equal(updated.answersCleared, true);
  assert.equal(state.answers.length, 1, "the committed state is not mutated");
  const next = applyDraftEdit(updated, { ...updated.draft, rent: "650" });
  assert.equal(next.answersCleared, true);
});
