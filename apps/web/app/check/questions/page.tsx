"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import {
  errorFor,
  FieldErrorText,
  FormStep,
  AnnualEquivalent,
  MoneyInput,
  NotSure,
  RadioCards,
} from "@/components/Form";
import { stepProgress } from "@/components/Stepper";
import { Capybara, poseFor } from "@/components/Capybara";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import impact from "./questions.module.css";
import { nextQuestion } from "@/lib/api";
import { intakeFailure, type IntakeFailure } from "@/lib/intake-failure";
import { IntakeFailureDetails, RetryWait } from "@/components/IntakeFailureDetails";
import { validateDraft } from "@/lib/facts";
import { hasUncommittedFacts } from "@/lib/draft-update";
import { back, requestKey } from "@/lib/question-flow";
import { useStepErrors } from "@/lib/useStepErrors";
import { entitlementLabel, questionSuffix, questionValue, SKIP } from "@/lib/question-values";
import { useStore, type AnswerRecord } from "@/lib/store";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useRetryWait } from "@/lib/useRetryWait";
import type { Answer, Question } from "@/lib/types";

type Load = { tag: string; state: "failed"; failure: IntakeFailure };

export default function QuestionsStep() {
  const store = useStore();
  const { facts, mode, draft, followUps, acceptQuestions, commitDraft, announce } = store;
  const pending = hasUncommittedFacts(store);
  const incomplete = validateDraft(draft).length > 0;
  const [loaded, setLoaded] = useState<Load | null>(null);
  const [attempt, setAttempt] = useState(0);
  const router = useRouter();
  const key = requestKey(facts, followUps.byId);
  const tag = `${JSON.stringify([mode, facts, store.skipped])}#${attempt}`;
  const cached = followUps.last?.key === key ? followUps.last : null;
  const saved = !pending && cached && followUps.cursor ? followUps.byId[followUps.cursor] : undefined;
  const index = saved ? followUps.path.indexOf(saved.question_id) : followUps.path.length;
  const load = loaded?.tag === tag ? loaded : null;
  const question = incomplete || pending || !cached ? null : saved?.question ?? cached.next;
  const seenQuestion = useRef(false);
  useEffect(() => {
    if (!question) return;
    if (seenQuestion.current && !document.querySelector('[role="alert"]'))
      document.querySelector<HTMLElement>('main h1')?.focus();
    seenQuestion.current = true;
  }, [question]);
  // The draft only resolves error pointers; the request tag decides when to fetch.
  const failureFor = useEffectEvent((result: Parameters<typeof intakeFailure>[0], sent: Answer[]) =>
    intakeFailure(result, draft, sent),
  );

  useEffect(() => {
    if (incomplete) {
      router.replace("/check/review");
      return;
    }
    if (pending) {
      commitDraft();
      return;
    }
    if (cached) {
      if (cached.complete && !saved) router.replace("/check/review");
      return;
    }
    announce("Finding the next question…");
    const controller = new AbortController();
    const [m, f, skipped] = JSON.parse(tag.slice(0, tag.lastIndexOf("#")));
    nextQuestion(m, f, skipped, controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        if (result.network || result.status !== 200 || !result.envelope.data) {
          announce("");
          setLoaded({
            tag,
            state: "failed",
            failure: failureFor(result, f.answers),
          });
          return;
        }
        acceptQuestions(result.envelope.data, key);
      })
      .catch(() => {});
    return () => controller.abort();
  }, [tag, key, cached, saved, incomplete, pending, commitDraft, router, acceptQuestions, announce]);

  if (question) return <QuestionForm key={`${index}-${question.id}`} question={question} index={index} saved={saved} />;
  return (
    <QuestionStatus
      failure={load?.state === "failed" ? load.failure : undefined}
      retry={() => setAttempt((n) => n + 1)}
    />
  );
}

function QuestionStatus({ failure, retry }: { failure?: IntakeFailure; retry: () => void }) {
  const wait = useRetryWait(failure?.retryUntil);
  const problemRef = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (failure) problemRef.current?.focus(); }, [failure]);
  useDocumentTitle(failure ? "We can't load the next question" : "Finding the next question", !!failure);
  return (
    <section className={s.formStep}>
      <div className={s.heading}>
        {failure ? <Capybara pose="sorry" size={104} /> : <Capybara pose="reading" size={104} className={s.spotLate} />}
        <p className={s.eyebrow}><span className={s.stepCount}>{stepProgress(5)} · </span>A few questions</p>
        <h1 ref={problemRef} tabIndex={-1} aria-describedby={failure ? "question-failure-message" : undefined} className={s.title}>{failure ? "We can't load the next question" : "Finding the next question…"}</h1>
        {failure && <p id="question-failure-message" className={s.lede}>{failure.message}</p>}
        {failure?.kind === "rate" && (
          <RetryWait wait={wait} />
        )}
        {failure && <IntakeFailureDetails details={failure.details} />}
      </div>
      {failure && (
        <div className={s.formFooter}>
          <Link href="/check/support" className="btn btn-secondary btn-lg">
            Back
          </Link>
          <button type="button" className="btn btn-primary btn-lg" disabled={wait > 0} onClick={retry}>
            <Icon name="refresh" size={18} />
            Try again
          </button>
        </div>
      )}
    </section>
  );
}

function QuestionForm({ question: q, index, saved }: { question: Question; index: number; saved?: AnswerRecord }) {
  const { saveAnswer, setFollowUps, catalogue } = useStore();
  const [raw, setRaw] = useState(
    saved?.raw ??
      (saved?.skipped
        ? SKIP
        : saved
          ? q.answer_type === "boolean"
            ? saved.value
              ? "yes"
              : "no"
            : q.unit === "pence"
              ? String(Number(saved.value) / 100)
              : String(saved.value)
          : ""),
  );
  const [errors, setErrors] = useStepErrors("questions", q.id);
  const router = useRouter();
  const error = errorFor(errors, q.id);
  const choiceLike = ["boolean", "choice", "id"].includes(q.answer_type);
  const change = (value: string) => {
    setRaw(value);
    setErrors([]);
  };
  useDocumentTitle(q.prompt, errors.length > 0);

  const submit = () => {
    const result = questionValue(q, raw, catalogue);
    if ("error" in result) return setErrors([{ field: q.id, message: result.error, summaryMessage: `${q.prompt} ${result.error}` }]);
    const record: AnswerRecord = {
      question_id: q.id,
      prompt: q.prompt,
      question: q,
      raw,
      ...result,
      skipped: raw === SKIP,
    };
    saveAnswer(record);
  };

  return (
    <FormStep

      mascot={poseFor(q)}
      eyebrow={`${stepProgress(5)} · Question ${index + 1}`}
      title={q.prompt}
      lede={q.why}
      note={q.impact_note}
      errors={errors}
      back={() => (index ? setFollowUps(back) : router.push("/check/support"))}
      onSubmit={submit}
    >
      {(q.decision_impact || q.impact_note !== undefined) && <div className={impact.impact}>
        {q.decision_impact && <p className={impact.label}>{({ changes_plan: "Could change your plan", changes_amount: "Could change an amount", completes_evidence: "Completes the evidence" })[q.decision_impact]}</p>}
        {q.impact_note !== undefined && <p>{q.impact_note}</p>}
      </div>}
      {choiceLike ? (
        <RadioCards
          name={q.id}
          legend={q.prompt}
          value={raw || null}
          errorId={error ? `${q.id}-error` : undefined}
          onChange={change}
          options={[
            ...(q.answer_type === "boolean"
              ? [
                  { value: "yes", label: "Yes" },
                  { value: "no", label: "No" },
                ]
              : q.choices.map((c) => ({ value: c, label: q.answer_type === "id" ? entitlementLabel(c, catalogue) : c }))),
            ...(q.can_skip
              ? [{ value: SKIP, label: "Not sure", hint: "We'll treat this as unknown, not as a no" }]
              : []),
          ]}
        />
      ) : (
        <div className={s.field}>
          <label id={`${q.id}-label`} htmlFor={q.id} className={s.label}>
            {q.prompt}
          </label>
          {q.unit === "pence" && (
            <p id={`${q.id}-hint`} className={s.help}>
              Enter an amount in pounds, for example £30{questionSuffix(q) === "/month" ? " a month" : ""}.
            </p>
          )}
          <div className={s.row}>
            {q.unit === "pence" ? (
              <MoneyInput
                id={q.id}
                labelId={`${q.id}-label`}
                value={raw === SKIP ? "" : raw}
                disabled={raw === SKIP}
                error={error}
                describedBy={`${q.id}-hint`}
                suffix={questionSuffix(q)}
                onChange={change}
              />
            ) : (
              <input
                id={q.id}
                className={`${s.text} ${q.answer_type === "date" ? s.wide : ""}`}
                type={q.answer_type === "date" ? "date" : "text"}
                inputMode={q.answer_type === "date" ? undefined : "decimal"}
                value={raw === SKIP ? "" : raw}
                disabled={raw === SKIP}
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? `${q.id}-error` : undefined}
                onChange={(e) => change(e.target.value)}
              />
            )}
            {q.can_skip && (
              <NotSure id={`${q.id}-unknown`} checked={raw === SKIP} onChange={(on) => change(on ? SKIP : "")} />
            )}
          </div>
          {q.unit === "pence" && questionSuffix(q) && questionSuffix(q) !== "/year" && (
            <AnnualEquivalent
              value={raw}
              period={
                questionSuffix(q) === "/month" ? "month" : questionSuffix(q) === "/4 weeks" ? "four-weeks" : "week"
              }
              unknown={raw === SKIP || "error" in questionValue(q, raw)}
            />
          )}
          {q.unit === "hours" && <p className={s.help}>Hours a week</p>}
        </div>
      )}
      <FieldErrorText id={`${q.id}-error`} message={error} />
    </FormStep>
  );
}
