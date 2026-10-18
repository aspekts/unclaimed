import { toFacts, type Draft } from "./facts.ts";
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
}

export function applyDraftEdit(state: IntakeState, draft: Draft): IntakeState {
  if (JSON.stringify(draft) === JSON.stringify(state.draft)) return state;
  const changed = JSON.stringify(toFacts(draft, [])) !== JSON.stringify(toFacts(state.draft, []));
  return {
    ...state,
    draft,
    answers: changed ? [] : state.answers,
    sample: null,
    result: null,
    answersCleared: state.answersCleared || (changed && state.answers.length > 0),
    questionIndex: changed ? null : state.questionIndex,
  };
}
