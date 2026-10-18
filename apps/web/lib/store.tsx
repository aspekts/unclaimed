"use client";

// Transient household state. In memory only: no localStorage, URL, logs or analytics.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { applyDraftEdit, commitDraftEdit, factsSnapshot, intakeRequest, type IntakeState } from "./draft-update";
import { emptyFollowUps, reconcile, saveAnswer, requestKey, type FollowUps } from "./question-flow";
import { entitlements } from "./api";
import { emptyDraft, type Draft } from "./facts";
import { SAMPLES, type Sample } from "./samples";
import type { LinkedError } from "./request-errors";
import type { Answer, Assessment, Envelope, Facts, Mode, NextQuestion, Question } from "./types";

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
  return { draft, followUps: emptyFollowUps(), sample: null, result: null, announcement: "", committedFacts: factsSnapshot(draft) };
};

interface Store extends IntakeState {
  catalogue: Record<string, string>;
  facts: Facts;
  skipped: string[];
  mode: Mode;
  /** Typing retains records; committing changed facts invalidates the dialogue cache. */
  updateDraft: (fn: (d: Draft) => Draft) => void;
  commitDraft: () => void;
  announce: (text: string) => void;
  answers: AnswerRecord[];
  acceptQuestions: (data: NextQuestion, key: string) => void;
  saveAnswer: (record: AnswerRecord) => void;
  setFollowUps: (fn: (f: FollowUps) => FollowUps) => void;
  linkedErrors: LinkedError[];
  setLinkedErrors: (errors: LinkedError[]) => void;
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
  const announce = useCallback((announcement: string) => setState(s => s.announcement === announcement ? s : { ...s, announcement }), []);
  const setFollowUps = useCallback((fn: (f: FollowUps) => FollowUps) => setState(s => ({ ...s, followUps: fn(s.followUps) })), []);
  const commitFollowUp = useCallback((record: AnswerRecord) => setState(s => ({ ...s, followUps: saveAnswer(s.followUps, record), result: null })), []);
  const acceptQuestions = useCallback((data: NextQuestion, key: string) => setState(s => {
    const result = reconcile(s.followUps, data, key);
    // Key the cached response to the pruned request, avoiding a redundant POST after pruning.
    result.followUps.last!.key = requestKey(intakeRequest({ ...s, followUps: result.followUps }).facts, result.followUps.byId);
    return { ...s, followUps: result.followUps, announcement: result.removedCount
      ? `We removed ${result.removedCount} ${result.removedCount === 1 ? "answer that no longer applies" : "answers that no longer apply"} because you changed your answers.` : "" };
  }), []);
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
      announce,
      answers: state.followUps.path.map(id => state.followUps.byId[id]).filter(Boolean),
      acceptQuestions,
      saveAnswer: commitFollowUp,
      setFollowUps,
      facts: state.sample ? SAMPLES[state.sample] : request.facts,
      skipped: request.skipped,
      mode: state.sample ? "offline_demo" : "live",
      updateDraft,
      setResult,
      startSample,
      reset,
    };
  }, [state, catalogue, linkedErrors, commitDraft, announce, acceptQuestions, commitFollowUp, setFollowUps, updateDraft, setResult, startSample, reset]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStore(): Store {
  const store = useContext(Ctx);
  if (!store) throw new Error("useStore outside StoreProvider");
  return store;
}
