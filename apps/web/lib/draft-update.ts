import { clearHiddenFields, toFacts, type Draft } from "./facts.ts";
import type { Sample } from "./samples";
import type { AnswerRecord } from "./store";
import type { Assessment, Envelope } from "./types";

export interface IntakeState {
  draft: Draft;
  answers: AnswerRecord[];
  sample: Sample | null;
  result: Envelope<Assessment> | null;
  answersCleared: boolean;
  questionIndex: number | null;
  committedFacts: string;
}

/** Compare facts at a route or Continue boundary, never clear answers while typing. */
export const factsSnapshot = (draft: Draft) => JSON.stringify(toFacts(draft, []));

export const hasUncommittedFacts = (state: Pick<IntakeState, "draft" | "committedFacts">) =>
  factsSnapshot(state.draft) !== state.committedFacts;

/** Requests never pair a changed draft with answers from its previous facts. */
export function intakeRequest(state: Pick<IntakeState, "draft" | "committedFacts" | "answers">) {
  const answers = hasUncommittedFacts(state) ? [] : state.answers;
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
    answers: changed ? [] : state.answers,
    answersCleared: state.answersCleared || (changed && state.answers.length > 0),
    questionIndex: changed ? null : state.questionIndex,
  };
}

/** A changed answer invalidates every later question that depended on it. */
export function commitAnswer(answers: AnswerRecord[], index: number, record: AnswerRecord): AnswerRecord[] {
  const saved = answers[index];
  const unchanged = saved?.question_id === record.question_id && saved.skipped === record.skipped
    && JSON.stringify(saved.value) === JSON.stringify(record.value);
  return [...answers.slice(0, index), record, ...(unchanged ? answers.slice(index + 1) : [])];
}
