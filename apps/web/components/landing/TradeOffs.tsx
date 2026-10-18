"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { Capybara, type Pose } from "@/components/Capybara";
import { SampleTag } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { formatPence, formatRange } from "@/lib/facts";
import { JAMIE_EXAMPLE as J } from "@/lib/landing-example";
import s from "./landing.module.css";

const discount = J.actions[2];

// The four structural trade-offs from ADR 0012, in the order Jamie's example meets them. Each pose
// acts out its point: weighing two routes, counting slots, re-checking a sum, holding only what's new.
const STEPS: { id: string; pose: Pose; title: string; body: ReactNode; example?: true }[] = [
  {
    id: "routes",
    pose: "ponder",
    title: "Some support can't be combined",
    body: (
      <>
        A full council tax exemption and the single person discount can&apos;t both apply, so each combination has one of
        them at most. Council Tax Reduction is then worked out on what&apos;s left of the bill, so nothing comes off twice.
      </>
    ),
    example: true,
  },
  {
    id: "slots",
    pose: "count",
    title: "Some support needs another claim first",
    body: (
      <>
        Scottish Child Payment is only counted if Universal Credit is awarded first. A claim you need first takes one of
        your three places, so we count what it unlocks when we compare it with whatever else could go there.
      </>
    ),
  },
  {
    id: "interactions",
    pose: "review",
    title: "One claim can change another",
    body: (
      <>
        Universal Credit can lower Council Tax Reduction. We work out the whole household again for each combination,
        rather than adding up separate estimates.
      </>
    ),
  },
  {
    id: "net",
    pose: "money",
    title: "Only what's new counts",
    body: (
      <>
        Support you already get adds nothing. Costs, such as a fee for leaving a broadband contract, come off. First-year
        figures don&apos;t count the weeks before the first payment arrives.
      </>
    ),
  },
];

/** "Why the single person discount, not Council Tax Reduction?", from Jamie's recorded result. */
function WhyNot() {
  return (
    <aside aria-labelledby="why-not-title" className={s.whyNot}>
      <p className={s.whyNotTag}>
        <SampleTag />
        <span>Example estimate for a sample household</span>
      </p>
      <h4 id="why-not-title" className={s.whyNotTitle}>
        Why the single person discount, not Council Tax Reduction?
      </h4>
      <p>
        Both lower the same bill. The discount takes 25% off Jamie&apos;s {formatPence(J.councilTaxBillPence)} council tax.
        Council Tax Reduction would be worked out on the {formatPence(J.afterDiscountPence)} left, but we couldn&apos;t
        verify an estimate for it. An unknown amount can&apos;t win a place, and it isn&apos;t counted as £0 either.
      </p>
      <dl className={s.versus}>
        <div>
          <dt>Single person discount</dt>
          <dd className={s.versusValue}>{formatRange(discount.value)}</dd>
          <dd>
            <span className="chip chip-blue">
              <Icon name="check" size={16} stroke={2.4} />
              In the plan
            </span>
          </dd>
        </div>
        <div>
          <dt>Council Tax Reduction</dt>
          <dd className={s.versusUnknown}>Not enough verified information to estimate</dd>
          <dd>
            <span className="chip chip-neutral">Left out, with the reason</span>
          </dd>
        </div>
      </dl>
      <p className={s.whyNotQuote}>
        <span>Exact wording on the plan:</span> {J.ctrExplanation}
      </p>
    </aside>
  );
}

export function TradeOffs() {
  const [active, setActive] = useState(0);
  const steps = useRef<(HTMLLIElement | null)[]>([]);

  // The guide follows whichever step crosses the middle of the viewport. No scroll listener.
  useEffect(() => {
    const seen = new IntersectionObserver(
      (entries) => {
        for (const e of entries) if (e.isIntersecting) setActive(Number((e.target as HTMLElement).dataset.step));
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    for (const el of steps.current) if (el) seen.observe(el);
    return () => seen.disconnect();
  }, []);

  return (
    <section aria-labelledby="tradeoffs-title" className={s.band}>
      <div className={`container ${s.tradeoffs}`}>
        <div className={s.tradeoffsIntro}>
          <h2 id="tradeoffs-title" className={s.sectionTitle}>
            Why these three, and not others
          </h2>
          <p className={s.sectionLede}>
            Claims affect each other, so adding up separate estimates can count money twice. We work out every combination
            that could be claimed together, compare them, and keep the best one. For anything left out, the plan says why.
          </p>
        </div>
        <div className={s.guideLayout}>
          <div className={s.guide} aria-hidden="true">
            {/* One capybara, never remounted: a pose change swaps only his face, arms and props (see Capybara). */}
            <div className={s.guideStage}>
              <Capybara pose={STEPS[active].pose} size={168} idle />
            </div>
          </div>
          <ol className={s.steps}>
            {STEPS.map((step, i) => (
              <li
                key={step.id}
                ref={(el) => {
                  steps.current[i] = el;
                }}
                data-step={i}
                className={s.step}
              >
                <Capybara pose={step.pose} size={64} className={s.stepPose} />
                <div className={s.stepText}>
                  <h3 className={s.stepTitle}>{step.title}</h3>
                  <p>{step.body}</p>
                </div>
                {step.example && <WhyNot />}
              </li>
            ))}
          </ol>
          <p className={s.tradeoffsClose}>
            For Jamie, that meant comparing {J.feasiblePortfolioCount} combinations. Three is a deliberate limit, so the
            plan stays short enough to act on this week.
          </p>
        </div>
      </div>
    </section>
  );
}
