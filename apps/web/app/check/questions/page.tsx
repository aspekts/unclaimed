"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Capybara, poseFor } from "@/components/Capybara";
import { errorFor, FieldErrorText, FormStep, MoneyInput, NotSure, RadioCards } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { nextQuestion } from "@/lib/api";
import { formatPence, parsePounds, type FieldError } from "@/lib/facts";
import { useStore, type AnswerRecord } from "@/lib/store";
import type { AnswerValue, Question } from "@/lib/types";

const SKIP = "__not_sure";

// Each result is tagged with the request it answers; anything else means still loading.
type LoadState = { state: "loading" } | { state: "ready"; question: Question } | { state: "failed"; message: string };
type Load = { tag: string } & LoadState;

/** Turn the typed input into a registry value, or an error message. Units: pence, count, hours. */
function toValue(q: Question, raw: string): { value: AnswerValue; display: string } | { error: string } {
  const min = q.minimum ?? 0;
  const max = q.maximum ?? Number.MAX_SAFE_INTEGER;
  switch (q.answer_type) {
    case "boolean":
      return raw ? { value: raw === "yes", display: raw === "yes" ? "Yes" : "No" } : { error: "Choose an answer, or Not sure" };
    case "choice":
      return raw ? { value: raw, display: raw } : { error: "Choose an answer, or Not sure" };
    case "integer":
    case "number": {
      if (q.unit === "pence") {
        const pence = parsePounds(raw);
        if (pence === null || pence < min || pence > max) return { error: "Enter an amount in pounds, like 250" };
        return { value: pence, display: formatPence(pence, pence % 100 !== 0) };
      }
      const n = Number(raw.trim());
      const whole = q.answer_type === "integer";
      if (raw.trim() === "" || !Number.isFinite(n) || (whole && !Number.isInteger(n)) || n < min || n > max) {
        return { error: `Enter a ${whole ? "whole number" : "number"} from ${min} to ${max}` };
      }
      return { value: n, display: q.unit === "hours" ? `${n} hours a week` : String(n) };
    }
    case "date":
      return /^\d{4}-\d{2}-\d{2}$/.test(raw) ? { value: raw, display: new Date(raw).toLocaleDateString("en-GB") } : { error: "Enter a date" };
    case "id":
      return /^[a-z0-9-]{1,80}$/.test(raw) ? { value: raw, display: raw } : { error: "Choose an answer" };
  }
}

export default function QuestionsStep() {
  const { facts, mode, skipped, answers, setAnswers } = useStore();
  const [loaded, setLoaded] = useState<Load | null>(null);
  const [raw, setRaw] = useState("");
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [attempt, setAttempt] = useState(0);
  const router = useRouter();
  const key = JSON.stringify([mode, facts, skipped]);
  const tag = `${key}#${attempt}`;
  const load: Load = loaded?.tag === tag ? loaded : { tag, state: "loading" };

  useEffect(() => {
    const controller = new AbortController();
    const [m, f, sk] = JSON.parse(tag.slice(0, tag.lastIndexOf("#")));
    const setLoad = (l: LoadState) => setLoaded({ ...l, tag });
    nextQuestion(m, f, sk, controller.signal)
      .then((r) => {
        if (r.network) return setLoad({ state: "failed", message: "We can't reach our service right now." });
        const data = r.envelope.data;
        if (!data) {
          const detail = r.envelope.errors[0]?.details[0]?.message;
          return setLoad({
            state: "failed",
            message: r.status === 422 ? `Something in your answers needs checking${detail ? `: ${detail}` : "."}` : "Our service isn't responding.",
          });
        }
        if (data.complete || !data.question) return router.replace("/check/review");
        setRaw("");
        setErrors([]);
        setLoad({ state: "ready", question: data.question });
      })
      .catch(() => {}); // aborted: a newer request owns the screen
    return () => controller.abort();
  }, [tag, router]);

  const back = () => (answers.length ? setAnswers(answers.slice(0, -1)) : router.push("/check/support"));

  if (load.state !== "ready") {
    return (
      <section className={s.formStep} aria-live="polite">
        <div className={s.heading}>
          {load.state === "loading" ? (
            <Capybara pose="reading" size={104} className={s.spotLate} />
          ) : (
            <Capybara pose="sorry" size={104} />
          )}
          <p className={s.eyebrow}>A few more questions</p>
          {load.state === "loading" ? (
            <h1 className={s.title}>Finding the next question…</h1>
          ) : (
            <>
              <h1 className={s.title}>We can&apos;t load the next question</h1>
              <p className={s.lede}>
                {load.message} Your answers are still here. These questions are optional, so you can also go straight to
                checking your answers.
              </p>
            </>
          )}
        </div>
        {load.state === "failed" && (
          <div className={s.formFooter}>
            <Link href="/check/review" className="btn btn-link">
              Skip to check answers
            </Link>
            <button type="button" className="btn btn-primary btn-lg" onClick={() => setAttempt((n) => n + 1)}>
              <Icon name="refresh" size={18} stroke={2.4} />
              Try again
            </button>
          </div>
        )}
      </section>
    );
  }

  const q = load.question;
  const choiceLike = q.answer_type === "boolean" || q.answer_type === "choice";
  const error = errorFor(errors, q.id);

  const submit = () => {
    const record = { question_id: q.id, prompt: q.prompt };
    if (raw === SKIP) {
      return setAnswers([...answers, { ...record, value: null, display: "Not sure", skipped: true }]);
    }
    const result = toValue(q, raw);
    if ("error" in result) return setErrors([{ field: q.id, message: result.error }]);
    setAnswers([...answers, { ...record, ...result, skipped: false } satisfies AnswerRecord]);
  };

  return (
    <FormStep
      key={q.id} // a new question is a new arrival, so the capybara plays again
      mascot={poseFor(q)}
      eyebrow="A few more questions"
      title={q.prompt}
      lede={q.why}
      errors={errors}
      back={back}
      onSubmit={submit}
    >
      {choiceLike ? (
        <RadioCards
          name={q.id}
          legend={q.prompt}
          value={raw || null}
          onChange={setRaw}
          options={[
            ...(q.answer_type === "boolean"
              ? [
                  { value: "yes", label: "Yes" },
                  { value: "no", label: "No" },
                ]
              : q.choices.map((c) => ({ value: c, label: c }))),
            ...(q.can_skip ? [{ value: SKIP, label: "Not sure", hint: "We'll treat this as unknown, not as a no" }] : []),
          ]}
        />
      ) : (
        <div className={s.field}>
          <label htmlFor={q.id} className="sr-only">
            {q.prompt}
          </label>
          <div className={s.row}>
            {q.unit === "pence" ? (
              <MoneyInput id={q.id} label={q.prompt} value={raw === SKIP ? "" : raw} disabled={raw === SKIP} error={error} onChange={setRaw} />
            ) : (
              <input
                id={q.id}
                className={`${s.text} ${q.answer_type === "date" || q.answer_type === "id" ? s.wide : ""}`}
                type={q.answer_type === "date" ? "date" : "text"}
                inputMode={q.answer_type === "date" || q.answer_type === "id" ? undefined : "numeric"}
                value={raw === SKIP ? "" : raw}
                disabled={raw === SKIP}
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? `${q.id}-error` : undefined}
                onChange={(e) => setRaw(e.target.value)}
              />
            )}
            {q.can_skip && <NotSure id={`${q.id}-unknown`} checked={raw === SKIP} onChange={(on) => setRaw(on ? SKIP : "")} />}
          </div>
          {q.unit === "hours" && <p className={s.help}>Hours a week</p>}
        </div>
      )}
      <FieldErrorText id={`${q.id}-error`} message={error} />
    </FormStep>
  );
}
