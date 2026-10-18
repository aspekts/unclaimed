"use client";

import { useRouter } from "next/navigation";
import { useState, type CSSProperties, type ReactNode } from "react";
import type { Pose } from "@/components/Capybara";
import { FormStep } from "@/components/Form";
import s from "./ready.module.css";

// A warm-up before step 1, not a step: nothing here feeds the check. Low confidence is his favourite
// answer, never a sad one.
const LEVELS: { label: string; pose: Pose; say: ReactNode }[] = [
  { label: "Not sure at all", pose: "cheer", say: <><strong>Ooh, my favourite kind of search!</strong> Let&apos;s find what&apos;s yours.</> },
  { label: "Not very sure", pose: "cheer", say: <><strong>Great, plenty to dig into.</strong> I&apos;ll check it all with you.</> },
  { label: "Somewhat sure", pose: "ponder", say: <><strong>Let&apos;s fill in the gaps.</strong> Small things often add up.</> },
  { label: "Fairly sure", pose: "support", say: <><strong>Nice.</strong> I&apos;ll look for anything that slipped through.</> },
  { label: "Very sure", pose: "review", say: <><strong>Brilliant.</strong> A second look never hurts, so let&apos;s make sure.</> },
];
const MAX = LEVELS.length - 1;
const MARKS = [
  { at: 0, label: "Not sure" },
  { at: 2, label: "Somewhat" },
  { at: MAX, label: "Very sure" },
];

export default function ReadyStep() {
  const [level, setLevel] = useState(2);
  const router = useRouter();
  const current = LEVELS[level];

  return (
    <FormStep
      mascot={current.pose}
      eyebrow="Before we start"
      title="How sure are you that you get all the support you're entitled to?"
      lede="There's no wrong answer. It just helps us know where to start."
      say={<span key={level}>{current.say}</span>}
      back="/"
      onSubmit={() => router.push("/check/council")}
    >
      <div className={s.meter}>
        <p className={s.readout} aria-hidden="true">
          {current.label}
        </p>
        <input
          type="range"
          className={s.range}
          min={0}
          max={MAX}
          step={1}
          value={level}
          aria-label="How sure you are"
          aria-valuetext={current.label}
          style={{ "--fill": level / MAX } as CSSProperties}
          onChange={(e) => setLevel(Number(e.target.value))}
        />
        <div className={s.marks} aria-hidden="true">
          {MARKS.map((m) => (
            <span key={m.at} data-on={m.at === level || undefined}>
              {m.label}
            </span>
          ))}
        </div>
      </div>
    </FormStep>
  );
}
