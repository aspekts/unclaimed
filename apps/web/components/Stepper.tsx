"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./Icon";
import s from "./intake.module.css";

export const STEPS = [
  { href: "/check/council", label: "Council" },
  { href: "/check/household", label: "Household" },
  { href: "/check/money", label: "Home and money" },
  { href: "/check/support", label: "Support you get" },
  { href: "/check/questions", label: "A few questions" },
  { href: "/check/review", label: "Check answers" },
] as const;

const NUMBERED = 4; // the last two steps vary per household, so they have no number

export function Stepper() {
  const path = usePathname();
  const current = STEPS.findIndex((step) => step.href === path);
  if (current < 0) return null; // e.g. /check/ready, the warm-up before step 1

  return (
    <>
      {/* Phones: one compact line instead of a six-row list above the form. */}
      <div className={s.compactStep}>
        <p>
          Your answers: <strong>{STEPS[current]?.label}</strong>
        </p>
        <div className={s.progress} aria-hidden="true">
          <span style={{ width: `${((current + 1) / STEPS.length) * 100}%` }} />
        </div>
      </div>

      <nav aria-label="Your answers" className={s.stepper}>
        <ol>
          {STEPS.map((step, i) => {
            if (i < current) {
              return (
                <li key={step.href}>
                  <Link
                    href={step.href}
                    className={`${s.stepRow} ${s.stepDone}`}
                  >
                    <span aria-hidden="true" className={s.markerDone}>
                      <Icon name="check" size={16} stroke={3} />
                    </span>
                    <span>
                      {step.label} <span className="sr-only">(done)</span>
                    </span>
                  </Link>
                </li>
              );
            }
            const numbered = i < NUMBERED;
            return (
              <li key={step.href}>
                <span
                  aria-current={i === current ? "step" : undefined}
                  className={`${s.stepRow} ${i === current ? s.stepCurrent : s.stepUpcoming}`}
                >
                  <span
                    aria-hidden="true"
                    className={
                      i === current
                        ? s.markerCurrent
                        : numbered
                          ? s.marker
                          : s.markerDashed
                    }
                  >
                    {numbered ? (
                      i + 1
                    ) : i === current ? (
                      <Icon name="list" size={14} stroke={3} />
                    ) : null}
                  </span>
                  {step.label}
                </span>
              </li>
            );
          })}
        </ol>
      </nav>
    </>
  );
}
