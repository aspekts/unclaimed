"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import type { DraftIssue } from "@/lib/facts";
import s from "./intake.module.css";
import { useStore } from "@/lib/store";
import type { LinkedError } from "@/lib/request-errors";

export function IntakeFailureDetails({ details }: { details: LinkedError[] }) {
  const { answers, setFollowUps, setLinkedErrors } = useStore();
  if (!details.length) return null;
  return (
    <ul>
      {details.map((detail, i) => (
        <li key={`${detail.path}-${i}`}>
          {detail.href ? (
            <Link
              href={detail.href}
              onClick={() => {
                setLinkedErrors(details);
                if (detail.questionId) {
                  const index = answers.findIndex(
                    (a) => a.question_id === detail.questionId,
                  );
                  if (index >= 0) setFollowUps(f => ({ ...f, cursor: detail.questionId ?? null }));
                }
              }}
            >
              {detail.label}: {detail.message}
            </Link>
          ) : (
            detail.message
          )}
        </li>
      ))}
    </ul>
  );
}

/** Only the end of the wait is live; the ticking text is visual feedback. */
export function RetryWait({ wait }: { wait: number }) {
  return (
    <>
      <p aria-hidden="true">
        {wait ? `Try again in ${wait} second${wait === 1 ? "" : "s"}.` : "You can try again when you're ready."}
      </p>
      <p role="status" className="sr-only">
        {wait === 0 ? "You can try again when you're ready." : ""}
      </p>
    </>
  );
}

export function MissingAnswers({ issues, heading: Heading = "h2" }: { issues: DraftIssue[]; heading?: "h1" | "h2" }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { if (issues.length) ref.current?.focus(); }, [issues.length]);
  if (!issues.length) return null;
  return (
    <div id="missing-answers" ref={ref} tabIndex={-1} className={s.errorSummary} aria-labelledby="missing-answers-title">
      <div>
        <Heading id="missing-answers-title">Some answers are missing</Heading>
        <IntakeFailureDetails details={issues.map((issue) => ({
          path: "",
          message: issue.message,
          step: issue.step,
          field: issue.field,
          label: issue.step === "household" ? "Household" : issue.step === "money" ? "Home and money" : "Council",
          href: `/check/${issue.step}#${encodeURIComponent(issue.field)}`,
        }))} />
      </div>
    </div>
  );
}
