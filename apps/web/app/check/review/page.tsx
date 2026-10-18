"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { Peek } from "@/components/Capybara";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { formatPence, parsePounds, type Period, type PersonDraft } from "@/lib/facts";
import { useStore } from "@/lib/store";

const Unknown = () => <span className={s.unknownTag}>Not sure</span>;

function amount(value: string, unknown: boolean, period: Period | "bill" | "total"): ReactNode {
  const pence = unknown ? null : parsePounds(value);
  if (pence === null) return <Unknown />;
  const money = formatPence(pence, pence % 100 !== 0);
  if (period === "bill") return `${money} a year, without water and sewerage`;
  if (period === "total") return money;
  return `${money} a ${period}`;
}

const RELATION = { self: "You", partner: "Your partner", child: "Your child", other: "Someone else" } as const;

function describe(p: PersonDraft): ReactNode {
  const parts = [p.relationship === "self" ? `Aged ${p.age}` : `${RELATION[p.relationship]}, aged ${p.age}`];
  if (p.relationship !== "child") {
    parts.push(p.student === "yes" ? "a full-time student" : "not a full-time student");
    const pence = p.earningsUnknown ? null : parsePounds(p.earnings);
    parts.push(pence === null ? "earnings not sure" : `earning ${formatPence(pence)} a ${p.earningsPeriod}`);
  }
  return parts.join(", ");
}

function Summary({ title, edit, rows, onEdit }: { title: string; edit: string; rows: [string, ReactNode][]; onEdit?: () => void }) {
  return (
    <section className={`card ${s.summary}`} aria-labelledby={`sum-${edit}`}>
      <div className={s.summaryHead}>
        <h2 id={`sum-${edit}`}>{title}</h2>
        <Link href={`/check/${edit}`} className="btn btn-link" onClick={onEdit}>
          <Icon name="pencil" size={16} />
          Edit<span className="sr-only"> {title.toLowerCase()}</span>
        </Link>
      </div>
      <dl>
        {rows.map(([dt, dd]) => (
          <div key={dt}>
            <dt>{dt}</dt>
            <dd>{dd}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export default function Review() {
  const { draft, answers, setAnswers } = useStore();
  // The questions step resumes at the first unanswered question, so revisit by un-answering.
  const reopenQuestions = (keep: number) => setAnswers(answers.slice(0, keep));

  return (
    <>
      <div className={s.heading}>
        <h1 className={s.title}>Check your answers</h1>
        <p className={s.lede}>Change anything that&apos;s wrong. &ldquo;Not sure&rdquo; is fine: we&apos;ll show a range where it matters.</p>
      </div>

      <Peek pose="review" autoplay>
        <Summary title="Council" edit="council" rows={[["Council area", draft.councilUnknown ? <Unknown key="u" /> : draft.council]]} />
      </Peek>
      <Summary
        title="Household"
        edit="household"
        rows={draft.people.map((p, i) => [p.relationship === "self" ? "You" : `Person ${i + 1}`, describe(p)])}
      />
      <Summary
        title="Home and money"
        edit="money"
        rows={[
          ["Rent", amount(draft.rent, draft.rentUnknown, draft.rentPeriod)],
          ["Council tax bill", amount(draft.councilTax, draft.councilTaxUnknown, "bill")],
          ["Savings", amount(draft.savings, draft.savingsUnknown, "total")],
        ]}
      />
      <Summary
        title="Support you already get"
        edit="support"
        rows={[
          [
            "Already getting",
            draft.claimed.length ? draft.claimed.map((id) => ENTITLEMENTS[id]?.claimLabel ?? ENTITLEMENTS[id]?.name ?? id).join(", ") : "None of these",
          ],
        ]}
      />
      {answers.length > 0 && (
        <Summary
          title="A few questions"
          edit="questions"
          onEdit={() => reopenQuestions(0)}
          rows={answers.map((a) => [a.prompt, a.skipped ? <Unknown key="u" /> : a.display])}
        />
      )}

      <div className={s.reviewFooter}>
        <Link
          href={answers.length ? "/check/questions" : "/check/support"}
          className="btn btn-link"
          onClick={() => answers.length && reopenQuestions(answers.length - 1)}
        >
          <Icon name="arrowLeft" size={18} stroke={2.4} />
          Back
        </Link>
        <Link href="/checking" className="btn btn-primary btn-xl">
          See my plan
          <Icon name="arrowRight" stroke={2.4} />
        </Link>
      </div>
    </>
  );
}
