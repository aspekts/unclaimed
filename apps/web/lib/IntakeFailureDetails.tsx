"use client";

import Link from "next/link";
import { useStore } from "./store";
import type { LinkedError } from "./request-errors";

export function IntakeFailureDetails({ details }: { details: LinkedError[] }) {
  const { answers, setQuestionIndex } = useStore();
  if (!details.length) return null;
  return (
    <ul>
      {details.map((detail, i) => (
        <li key={`${detail.path}-${i}`}>
          {detail.href ? (
            <Link
              href={detail.href}
              onClick={() => {
                if (detail.href?.startsWith("/check/questions#")) {
                  const index = answers.findIndex(
                    (a) => a.question_id === decodeURIComponent(detail.href!.split("#")[1]),
                  );
                  if (index >= 0) setQuestionIndex(index);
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
