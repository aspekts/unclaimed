"use client";

import Link from "next/link";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { Capybara } from "@/components/Capybara";
import { Header } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { assess } from "@/lib/api";
import { ADVICE_URL } from "@/lib/copy";
import { partialResultImpact } from "@/lib/request-errors";
import { intakeFailure, type IntakeFailure } from "@/lib/intake-failure";
import { IntakeFailureDetails, MissingAnswers, RetryWait } from "@/components/IntakeFailureDetails";
import { hasUncommittedFacts } from "@/lib/draft-update";
import { assessmentFacts, validateDraft } from "@/lib/facts";
import { useStore } from "@/lib/store";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useRetryWait } from "@/lib/useRetryWait";
import type { Answer } from "@/lib/types";
import s from "./checking.module.css";

// Tagged with the request it answers, so a retry or new facts show loading without a reset.
type PhaseState = { name: "loading" } | { name: "ready" } | { name: "failed"; failure: IntakeFailure };
type Phase = { tag: string } & PhaseState;

export default function Checking() {
  const store = useStore();
  const { facts, mode, sample, draft, setResult, setLinkedErrors } = store;
  const pending = !sample && hasUncommittedFacts(store);
  const [done, setDone] = useState<Phase | null>(null);
  const [attempt, setAttempt] = useState(0);
  const readyRef = useRef<HTMLAnchorElement>(null);
  const problemRef = useRef<HTMLHeadingElement>(null);
  const answersHref = sample ? "/" : "/check/review";
  const requestFacts = sample ? facts : pending ? null : assessmentFacts(draft, facts.answers ?? []);
  const incomplete = requestFacts === null;
  const missing = sample ? [] : validateDraft(draft);
  const tag = `${JSON.stringify([mode, requestFacts])}#${attempt}`;
  const phase: Phase = done?.tag === tag ? done : { tag, name: "loading" };
  const failure = phase.name === "failed" ? phase.failure : undefined;
  const wait = useRetryWait(failure?.retryUntil);
  const title =
    incomplete ? missing.length ? "Some answers are missing" : "Your follow-up answers need checking" : phase.name === "loading"
      ? sample
        ? "Checking the sample household"
        : "Checking your answers"
      : phase.name === "ready"
        ? sample
          ? "The sample plan is ready"
          : "Your plan is ready"
        : failure?.kind === "invalid"
          ? "Some answers need checking"
          : failure?.kind === "rate"
            ? "Please wait before trying again"
            : failure?.kind === "request"
              ? "We couldn't use this request"
              : failure?.kind === "response"
                ? "We couldn't read the response"
                : "We can't show your plan right now";
  useDocumentTitle(title, incomplete || !!failure);
  // The draft only resolves error pointers; the request tag decides when to fetch.
  const failureFor = useEffectEvent((result: Parameters<typeof intakeFailure>[0], sent: Answer[]) =>
    intakeFailure(result, draft, sent),
  );

  useEffect(() => {
    if (incomplete) return;
    const controller = new AbortController();
    const [m, f] = JSON.parse(tag.slice(0, tag.lastIndexOf("#")));
    assess(m, f, controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        if (!result.network && result.status === 200 && result.envelope.data) {
          setResult(result.envelope);
          setLinkedErrors([]);
          setDone({ tag, name: "ready" });
        } else {
          const failure = failureFor(result, f.answers ?? []);
          if (!result.network && failure.kind === "unavailable" && result.envelope.errors.length) {
            failure.message = "We couldn't produce a plan from the sources available. Your answers are still here. " + result.envelope.errors.map((error) => error.message).join(" ");
          }
          setDone({ tag, name: "failed", failure });
        }
      })
      .catch(() => {});
    return () => controller.abort();
  }, [tag, incomplete, setResult, setLinkedErrors]);

  useEffect(() => {
    if (incomplete && !missing.length) problemRef.current?.focus();
  }, [incomplete, missing.length]);

  useEffect(() => {
    if (phase.name === "loading") return;
    (phase.name === "ready" ? readyRef : problemRef).current?.focus();
  }, [phase.name]);

  return (
    <>
      <Header variant="intake" />
      <main className={`container ${s.main}`}>
        {incomplete && <div className={`card ${s.problem}`}>
          {missing.length ? <MissingAnswers issues={missing} heading="h1" /> : <>
            <h1 ref={problemRef} tabIndex={-1} className={s.title}>{title}</h1>
            <p className={s.text}>Your household facts changed. Go back to your answers so we can ask the follow-up questions again.</p>
          </>}
          <Link href="/check/review" className="btn btn-secondary btn-lg">Back to your answers</Link>
        </div>}
        {!incomplete && phase.name === "loading" && (
          <div role="status" aria-live="polite" className={s.status}>
            <Capybara pose="reading" size={132} idle />
            <h1 className={s.title}>{title}</h1>
            <p className={s.text}>
              {sample
                ? `We're checking ${sample === "jamie" ? "Jamie’s" : "Alex’s"} sample household. These are synthetic example answers.`
                : "We're matching your household against the UK, Scottish and supported local rules. This usually takes a few seconds."}
            </p>
            <Link href={answersHref} className="btn btn-link">
              {sample ? "Cancel and go back to the start" : "Cancel and go back to your answers"}
            </Link>
          </div>
        )}
        {!incomplete && phase.name === "ready" && (
          <div role="status" aria-live="polite" className={s.status}>
            <Capybara pose="cheer" size={148} idle autoplay={3000} />
            <h1 className={s.title}>{title}</h1>
            <p className={s.text}>
              {sample
                ? "A plan based on synthetic sample answers."
                : "Up to three things to claim, in the order to do them."}
            </p>
            {(store.result?.degraded || !!store.result?.errors.length) && <div className="notice notice-caution">
              <div><strong>Your plan has limitations.</strong>
                <p>Some estimates or evidence could not be confirmed. Any independent results are still shown; missing estimates are unknown.</p>
                {store.result.errors.length > 0 ? <ul className={s.messages}>{store.result.errors.map((error, i) => <li key={i}>{partialResultImpact(error.code) && <p>{partialResultImpact(error.code)}</p>}{error.message} ({error.code}){error.details.length > 0 && <ul>{error.details.map((detail, j) => <li key={j}>{detail.message}</li>)}</ul>}</li>)}</ul> : <p>The service flagged this result as degraded without supplying a reason.</p>}
              </div>
            </div>}
            <p className={s.text}>Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.</p>
            <Link ref={readyRef} href="/plan" className="btn btn-primary btn-xl">
              {sample ? "View the sample plan" : "View your plan"}
              <Icon name="arrowRight" stroke={2.4} />
            </Link>
          </div>
        )}
        {!incomplete && failure && (
          <div className={`card ${s.problem}`}>
            <Capybara pose="sorry" size={112} />
            <h1 ref={problemRef} tabIndex={-1} aria-describedby="assessment-failure-message" className={s.title}>
              {title}
            </h1>
            <p id="assessment-failure-message" className={s.text}>{failure.message}</p>
            <IntakeFailureDetails details={failure.details} />
            {failure.kind === "rate" && (
              <RetryWait wait={wait} />
            )}
            <div className={s.actions}>
              {failure.kind !== "invalid" && (
                <button
                  type="button"
                  className="btn btn-primary btn-lg"
                  disabled={wait > 0}
                  onClick={() => setAttempt((n) => n + 1)}
                >
                  <Icon name="refresh" size={18} stroke={2.4} />
                  Try again
                </button>
              )}
              <Link
                href={answersHref}
                className={`btn btn-lg ${failure.kind === "invalid" ? "btn-primary" : "btn-secondary"}`}
              >
                {sample
                  ? "Back to the start"
                  : failure.kind === "invalid"
                    ? "Change your answers"
                    : "Back to your answers"}
              </Link>
            </div>
            <div className={s.help}>
              <p>Need help with money now?</p>
              <a href={ADVICE_URL}>
                Talk to Citizens Advice Scotland
                <Icon name="external" size={16} stroke={2.4} />
                <span className="sr-only"> (opens another website)</span>
              </a>
            </div>
          </div>
        )}
      </main>
    </>
  );
}
