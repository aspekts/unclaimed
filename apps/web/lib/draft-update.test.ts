import assert from "node:assert/strict";
import { test } from "node:test";
import { applyDraftEdit, commitDraftEdit, factsSnapshot, hasUncommittedFacts, intakeRequest, type IntakeState } from "./draft-update.ts";
import { emptyFollowUps } from "./question-flow.ts";
import { emptyDraft, newPerson } from "./facts.ts";

function answered(): IntakeState {
  const draft = emptyDraft();
  draft.council = "GLASGOW_CITY";
  draft.councilSource = "postcode";
  draft.people[0].age = "24";
  draft.people[0].student = "unknown";
  draft.people[0].earningsUnknown = true;
  draft.rentUnknown = true;
  draft.councilTaxUnknown = true;
  draft.savingsUnknown = true;
  return {
    draft,
    followUps: { ...emptyFollowUps(), byId: { cost: { question_id: "broadband-cost", value: 3000, prompt: "Monthly cost", display: "£30", skipped: false } } },
    sample: null,
    result: null,
    announcement: "",
    committedFacts: factsSnapshot(draft),
  };
}

test("revisiting the same facts, or re-choosing the same council by hand, retains committed follow-up answers", () => {
  const state = answered();
  assert.equal(applyDraftEdit(state, { ...state.draft }), state);
  const updated = applyDraftEdit(state, { ...state.draft, councilSource: "manual" as const });
  assert.equal(updated.followUps.byId, state.followUps.byId);
  assert.equal(updated.followUps.cursor, null);
  assert.equal(updated.announcement, "");
});

test("edit then revert retains answers on Continue and never announces while typing", () => {
  const state = answered();
  for (const edit of [
    { ...state.draft, people: [{ ...state.draft.people[0], age: "2" }] },
    { ...state.draft, council: "" as const, councilSource: "" as const },
    { ...state.draft, rent: "600", rentUnknown: false },
  ]) {
    const typing = applyDraftEdit(state, edit);
    assert.equal(typing.followUps.byId, state.followUps.byId);
    assert.equal(typing.announcement, "");
    const reverted = applyDraftEdit(typing, state.draft);
    assert.equal(hasUncommittedFacts(reverted), false);
    assert.deepEqual(intakeRequest(reverted), intakeRequest(state));
    assert.equal(commitDraftEdit(reverted).followUps.byId, state.followUps.byId);
    assert.equal(commitDraftEdit(reverted).announcement, "");
  }
});

test("committed facts retain answers and invalidate the engine cache, including browser Back", () => {
  const state = answered();
  const typing = applyDraftEdit(state, { ...state.draft, rent: "600", rentUnknown: false });
  const updated = commitDraftEdit(typing);
  assert.equal(updated.followUps.byId, state.followUps.byId);
  assert.equal(updated.followUps.last, null);
  assert.equal(updated.announcement, "");
  assert.equal(Object.keys(state.followUps.byId).length, 1);
  assert.equal(updated.committedFacts, factsSnapshot(typing.draft));
});

test("uncommitted fact edits never send the old answers or skips, even without Continue", () => {
  const state = answered();
  state.followUps.byId.exit = { question_id: "exit-cost", value: null, prompt: "Exit cost", display: "Not sure", skipped: true };
  assert.equal(intakeRequest(state).facts.answers?.length, 1);
  assert.deepEqual(intakeRequest(state).skipped, ["exit-cost"]);
  for (const draft of [
    { ...state.draft, council: "OTHER" as const },
    { ...state.draft, people: [{ ...state.draft.people[0], student: "no" as const }] },
    { ...state.draft, people: [{ ...state.draft.people[0], age: "67" }] },
    { ...state.draft, rentUnknown: false, rent: "600" },
  ]) {
    const edited = applyDraftEdit(state, draft);
    assert.equal(hasUncommittedFacts(edited), true);
    const request = intakeRequest(edited);
    assert.equal(request.facts.answers, undefined);
    assert.deepEqual(request.skipped, []);
    assert.equal(edited.followUps.byId, state.followUps.byId, "typing preserves records until commit");
    assert.equal(edited.announcement, "");
  }
});

test("unticking and re-ticking support in another order keeps follow-up answers", () => {
  const state = answered();
  state.draft.claimed = ["universal-credit", "council-tax-reduction"];
  state.committedFacts = factsSnapshot(state.draft);
  const typing = applyDraftEdit(state, { ...state.draft, claimed: ["council-tax-reduction", "universal-credit"] });
  assert.equal(hasUncommittedFacts(typing), false);
  const committed = commitDraftEdit(typing);
  assert.equal(committed.followUps.byId, state.followUps.byId);
  assert.equal(committed.announcement, "");
});

test("values hidden by Child survive toggling before Continue and are cleared on Continue", () => {
  const state = answered();
  const partner = { ...newPerson(2, "partner"), age: "31", student: "yes" as const, earnings: "9000" };
  state.draft.people.push(partner);
  state.committedFacts = factsSnapshot(state.draft);
  const asChild = applyDraftEdit(state, { ...state.draft, people: [state.draft.people[0], { ...partner, relationship: "child" }] });
  const back = applyDraftEdit(asChild, { ...asChild.draft, people: [asChild.draft.people[0], { ...asChild.draft.people[1], relationship: "partner" }] });
  assert.deepEqual(back.draft.people[1], partner, "toggling back before Continue restores what was typed");

  const committed = commitDraftEdit(asChild);
  assert.deepEqual(committed.draft.people[1], { ...newPerson(2, "child"), age: "31" });
  const restored = applyDraftEdit(committed, { ...committed.draft, people: [committed.draft.people[0], { ...committed.draft.people[1], relationship: "partner" }] });
  assert.equal(restored.draft.people[1].student, "", "after Continue, switching back asks again");
  assert.equal(restored.draft.people[1].earnings, "");
  assert.equal(state.draft.people[1], partner, "saved drafts are not mutated");
});

test("committing a draft with nothing hidden keeps the same draft object", () => {
  const state = answered();
  assert.equal(commitDraftEdit(state).draft, state.draft);
});
