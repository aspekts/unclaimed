import { clearHiddenFields, toFacts, type Draft } from "./facts.ts";
import type { Sample } from "./samples";
import { records, type FollowUps } from "./question-flow.ts";
import type { Assessment, Envelope } from "./types";

export interface IntakeState {
  draft: Draft;
  followUps: FollowUps;
  sample: Sample | null;
  result: Envelope<Assessment> | null;
  announcement: string;
  committedFacts: string;
}

/** Compare facts at a route or Continue boundary, never clear answers while typing. */
export const factsSnapshot = (draft: Draft) => JSON.stringify(toFacts(draft, []));

export const hasUncommittedFacts = (state: Pick<IntakeState, "draft" | "committedFacts">) =>
  factsSnapshot(state.draft) !== state.committedFacts;

/** Requests never pair a changed draft with answers from its previous facts. */
export function intakeRequest(state: Pick<IntakeState, "draft" | "committedFacts" | "followUps">) {
  const answers = hasUncommittedFacts(state) ? [] : records(state.followUps);
  return {
    facts: toFacts(state.draft, answers.filter((a) => !a.skipped).map(({ question_id, value }) => ({ question_id, value }))),
    skipped: answers.filter((a) => a.skipped).map((a) => a.question_id),
  };
}

export function applyDraftEdit(state: IntakeState, draft: Draft): IntakeState {
  if (JSON.stringify(draft) === JSON.stringify(state.draft)) return state;
  return { ...state, draft, sample: null, result: null };
}

export function commitDraftEdit(state: IntakeState): IntakeState {
  const committedFacts = factsSnapshot(state.draft);
  const changed = committedFacts !== state.committedFacts;
  return {
    ...state,
    draft: clearHiddenFields(state.draft),
    committedFacts,
    followUps: changed ? { ...state.followUps, cursor: null, last: null } : state.followUps,
  };
}
