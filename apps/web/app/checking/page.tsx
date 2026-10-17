"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Header } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { assess } from "@/lib/api";
import { ADVICE_URL } from "@/lib/copy";
import { useStore } from "@/lib/store";
import s from "./checking.module.css";

// Tagged with the request it answers, so a retry or new facts show "loading" without a reset.
type PhaseState = { name: "loading" } | { name: "ready" } | { name: "invalid"; messages: string[] } | { name: "unavailable" };
type Phase = { tag: string } & PhaseState;

export default function Checking() {
  const { facts, mode, sample, draft, setResult } = useStore();
  const [done, setDone] = useState<Phase | null>(null);
  const [attempt, setAttempt] = useState(0);
  const router = useRouter();
  const readyRef = useRef<HTMLAnchorElement>(null);
  const problemRef = useRef<HTMLHeadingElement>(null);
  const answersHref = sample ? "/" : "/check/review";
  const empty = !sample && draft.people[0].age === "";
  const tag = `${JSON.stringify([mode, facts])}#${attempt}`;
  const phase: Phase = done?.tag === tag ? done : { tag, name: "loading" };

  useEffect(() => {
    if (empty) {
      router.replace("/check/council");
      return;
    }
    const controller = new AbortController();
    const [m, f] = JSON.parse(tag.slice(0, tag.lastIndexOf("#")));
    const setPhase = (p: PhaseState) => setDone({ ...p, tag });
    assess(m, f, controller.signal)
      .then((r) => {
        if (r.network) return setPhase({ name: "unavailable" });
        if (r.envelope.data) {
          setResult(r.envelope);
          if (m === "offline_demo") router.replace("/plan");
          else setPhase({ name: "ready" });
        } else if (r.status === 422) {
          const messages = r.envelope.errors.flatMap((e) => e.details.map((d) => d.message));
          setPhase({ name: "invalid", messages: [...new Set(messages)] });
        } else {
          setPhase({ name: "unavailable" });
        }
      })
      .catch(() => {}); // cancelled or superseded
    return () => controller.abort();
  }, [tag, empty, router, setResult]);

  useEffect(() => {
    if (phase.name === "loading") return;
    (phase.name === "ready" ? readyRef : problemRef).current?.focus();
  }, [phase.name]);

  return (
    <>
      <Header variant="intake" />
      <main className={`container ${s.main}`}>
        {phase.name === "loading" && (
          <div role="status" aria-live="polite" className={s.status}>
            <span className={s.spinner} aria-hidden="true" />
            <h1 className={s.title}>Checking your answers</h1>
            <p className={s.text}>
              We&apos;re matching your household against UK, Scottish and Glasgow City rules. This usually takes a few seconds.
            </p>
            <Link href={answersHref} className="btn btn-link">
              Cancel and go back to your answers
            </Link>
          </div>
        )}

        {phase.name === "ready" && (
          <div role="status" aria-live="polite" className={s.status}>
            <span className={s.done} aria-hidden="true">
              <Icon name="check" size={28} stroke={3} />
            </span>
            <h1 className={s.title}>Your plan is ready</h1>
            <p className={s.text}>Up to three things to claim, in the order to do them.</p>
            <Link ref={readyRef} href="/plan" className="btn btn-primary btn-xl">
              View your plan
              <Icon name="arrowRight" stroke={2.4} />
            </Link>
          </div>
        )}

        {(phase.name === "unavailable" || phase.name === "invalid") && (
          <div role="alert" className={`card ${s.problem}`}>
            <span className={s.problemIcon} aria-hidden="true">
              <Icon name="warning" size={32} />
            </span>
            <h1 ref={problemRef} tabIndex={-1} className={s.title}>
              {phase.name === "invalid" ? "Some answers need checking" : "We can't show your plan right now"}
            </h1>
            {phase.name === "invalid" ? (
              <>
                <p className={s.text}>We couldn&apos;t use these answers. Change them and try again.</p>
                {phase.messages.length > 0 && (
                  <ul className={s.messages}>
                    {phase.messages.map((m) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                )}
              </>
            ) : (
              <p className={s.text}>Our service isn&apos;t responding. Your answers are still here, so nothing has been lost.</p>
            )}
            <div className={s.actions}>
              {phase.name === "unavailable" && (
                <button type="button" className="btn btn-primary btn-lg" onClick={() => setAttempt((n) => n + 1)}>
                  <Icon name="refresh" size={18} stroke={2.4} />
                  Try again
                </button>
              )}
              <Link href={answersHref} className={`btn btn-lg ${phase.name === "invalid" ? "btn-primary" : "btn-secondary"}`}>
                {sample ? "Back to the start" : phase.name === "invalid" ? "Change your answers" : "Back to your answers"}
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
