"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { formatPence, parsePounds, periodLabel, type Period, type PersonDraft } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useKeepDocumentTitle } from "@/lib/useKeepDocumentTitle";
import { useStore } from "@/lib/store";

const Unknown = () => <span className={s.unknownTag}>Not sure</span>;

function amount(value: string, unknown: boolean, period: Period | "bill" | "total"): ReactNode {
  const pence = unknown ? null : parsePounds(value);
  if (pence === null) return <Unknown />;
  const money = formatPence(pence, pence % 100 !== 0);
  if (period === "bill") return `${money} a year before discounts or reductions, excluding water and sewerage`;
  if (period === "total") return money;
  return `${money} ${periodLabel(period)}`;
}

const RELATION = { self: "You", partner: "Your partner", child: "Your child", other: "Someone else" } as const;

function describe(p: PersonDraft): ReactNode {
  const parts = [p.relationship === "self" ? `Aged ${p.age}` : `${p.relationship ? RELATION[p.relationship] : "Relationship not sure"}, aged ${p.age}`];
  if (p.relationship !== "child") {
    parts.push(p.student === "yes" ? "a full-time student" : p.student === "no" ? "not a full-time student" : "student status not sure");
    const pence = p.earningsUnknown ? null : parsePounds(p.earnings);
    parts.push(pence === null ? "earnings not sure" : `earning ${formatPence(pence)} ${periodLabel(p.earningsPeriod)}`);
  }
  return parts.join(", ");
}

function Summary({ title, edit, rows, onEdit, unknown }: { title: string; edit: string; rows: [string, ReactNode][]; onEdit?: () => void; unknown?: boolean }) {
  return (
    <section className={`card ${s.summary}`} aria-labelledby={`sum-${edit}`}>
      <div className={s.summaryHead}>
        <h2 id={`sum-${edit}`}>{title}{unknown && <> <Unknown /></>}</h2>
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
  const { draft, answers, setQuestionIndex } = useStore();
  useDocumentTitle("Check your answers", false);
  useKeepDocumentTitle("Check your answers", false);

  return (
    <>
      <div className={s.heading}>
        <p className={s.eyebrow}>{stepProgress(6)}</p>
        <h1 className={s.title}>Check your answers</h1>
        <p className={s.lede}>Change anything that&apos;s wrong. &ldquo;Not sure&rdquo; is fine: we&apos;ll show a range where it matters.</p>
      </div>

      <Summary title="Council" edit="council" unknown={draft.councilUnknown || !draft.council} rows={[["Council area", draft.councilUnknown ? <Unknown key="u" /> : draft.council]]} />
      <Summary
        title="Household"
        edit="household"
        unknown={draft.people.some((p) => !p.relationship || (p.relationship !== "child" && (p.student === "unknown" || !p.student || p.earningsUnknown)))}
        rows={draft.people.map((p, i) => [p.relationship === "self" ? "You" : `Person ${i + 1}`, describe(p)])}
      />
      <Summary
        title="Home and money"
        edit="money"
        unknown={draft.rentUnknown || draft.councilTaxUnknown || draft.savingsUnknown}
        rows={[
          ["Rent", amount(draft.rent, draft.rentUnknown, draft.rentPeriod)],
          ["Full yearly council tax charge", amount(draft.councilTax, draft.councilTaxUnknown, "bill")],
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
          onEdit={() => setQuestionIndex(0)}
          unknown={answers.some((a) => a.skipped)}
          rows={answers.map((a) => [a.prompt, a.skipped ? <Unknown key="u" /> : a.display])}
        />
      )}

      <div className={s.reviewFooter}>
        <Link
          href={answers.length ? "/check/questions" : "/check/support"}
          className="btn btn-link"
          onClick={() => answers.length && setQuestionIndex(answers.length - 1)}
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
