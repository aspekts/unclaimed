"use client";

// Transient household state. In memory only: no localStorage, URL, logs or analytics.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { applyDraftEdit, commitDraftEdit, factsSnapshot, intakeRequest, type IntakeState } from "./draft-update";
import { entitlements } from "./api";
import { emptyDraft, type Draft } from "./facts";
import { SAMPLES, type Sample } from "./samples";
import type { LinkedError } from "./request-errors";
import type { Answer, Assessment, Envelope, Facts, Mode, Question } from "./types";

/** One follow-up question, answered or skipped, in the order it was asked. */
export interface AnswerRecord extends Answer {
  prompt: string;
  display: string;
  skipped: boolean;
  question?: Question;
  raw?: string;
}

const initial = (): IntakeState => {
  const draft = emptyDraft();
  return { draft, answers: [], sample: null, result: null, answersCleared: false, questionIndex: null, committedFacts: factsSnapshot(draft) };
};

interface Store extends IntakeState {
  catalogue: Record<string, string>;
  facts: Facts;
  skipped: string[];
  mode: Mode;
  /** Typing retains records; committing changed facts invalidates follow-ups. */
  updateDraft: (fn: (d: Draft) => Draft) => void;
  commitDraft: () => void;
  clearAnswersNotice: () => void;
  linkedErrors: LinkedError[];
  setLinkedErrors: (errors: LinkedError[]) => void;
  setAnswers: (answers: AnswerRecord[]) => void;
  setQuestionIndex: (index: number | null) => void;
  setResult: (result: Envelope<Assessment> | null) => void;
  startSample: (sample: Sample) => void;
  reset: () => void;
}

const Ctx = createContext<Store | null>(null);

export function StoreProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState(initial);
  const [linkedErrors, setLinkedErrors] = useState<LinkedError[]>([]);
  const [catalogue, setCatalogue] = useState<Record<string, string>>({});

  useEffect(() => {
    // Public catalogue only; names fall back to lib/copy.ts if this fails.
    entitlements().then((r) => {
      if (!r.network && r.envelope.data) {
        setCatalogue(Object.fromEntries(r.envelope.data.entitlements.map((e) => [e.id, e.name])));
      }
    });
  }, []);

  const updateDraft = useCallback(
    (fn: (d: Draft) => Draft) =>
      setState((s) => applyDraftEdit(s, fn(s.draft))),
    [],
  );
  const commitDraft = useCallback(() => setState(commitDraftEdit), []);
  const clearAnswersNotice = useCallback(() => setState((s) => s.answersCleared ? { ...s, answersCleared: false } : s), []);
  const setAnswers = useCallback((answers: AnswerRecord[]) => setState((s) => ({ ...s, answers, result: null })), []);
  const setQuestionIndex = useCallback((questionIndex: number | null) => setState((s) => ({ ...s, questionIndex })), []);
  const setResult = useCallback((result: Envelope<Assessment> | null) => setState((s) => ({ ...s, result })), []);
  const startSample = useCallback((sample: Sample) => { setLinkedErrors([]); setState({ ...initial(), sample }); }, []);
  const reset = useCallback(() => { setLinkedErrors([]); setState(initial()); }, []);

  const value = useMemo<Store>(() => {
    const request = intakeRequest(state);
    return {
      ...state,
      catalogue,
      linkedErrors,
      setLinkedErrors,
      commitDraft,
      clearAnswersNotice,
      facts: state.sample ? SAMPLES[state.sample] : request.facts,
      skipped: request.skipped,
      mode: state.sample ? "offline_demo" : "live",
      updateDraft,
      setAnswers,
      setQuestionIndex,
      setResult,
      startSample,
      reset,
    };
  }, [state, catalogue, linkedErrors, commitDraft, clearAnswersNotice, updateDraft, setAnswers, setQuestionIndex, setResult, startSample, reset]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStore(): Store {
  const store = useContext(Ctx);
  if (!store) throw new Error("useStore outside StoreProvider");
  return store;
}
