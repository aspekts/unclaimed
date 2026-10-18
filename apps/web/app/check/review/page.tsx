"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { hasUncommittedFacts } from "@/lib/draft-update";
import { useEffect, useRef, type ReactNode } from "react";
import { Peek } from "@/components/Capybara";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { councilSummary } from "@/lib/council";
import { asksStudyAndEarnings, formatPence, parsePounds, periodLabel, validateDraft, type Period, type PersonDraft } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { MissingAnswers } from "@/components/IntakeFailureDetails";
import { useStore } from "@/lib/store";

const Unanswered = ({ step }: { step: string }) => <Link href={`/check/${step}`}>Not answered</Link>;
const Unknown = () => <span className={s.unknownTag}>Not sure</span>;

function amount(value: string, unknown: boolean, period: Period | "bill" | "total"): ReactNode {
  const pence = unknown ? null : parsePounds(value);
  if (pence === null) return unknown ? <Unknown /> : <Unanswered step="money" />;
  const money = formatPence(pence, pence % 100 !== 0);
  if (period === "bill") return `${money} a year before discounts or reductions, excluding water and sewerage`;
  if (period === "total") return money;
  return `${money} ${periodLabel(period)}`;
}

const RELATION = { self: "You", partner: "Your partner", child: "Your child", other: "Someone else" } as const;

function describe(p: PersonDraft): ReactNode {
  const age: ReactNode = p.age.trim() ? p.age : <Unanswered step="household" />;
  const relationship: ReactNode = p.relationship ? RELATION[p.relationship] : <Unanswered step="household" />;
  const student: ReactNode = p.student === "yes" ? "a full-time student" : p.student === "no" ? "not a full-time student"
    : p.student === "unknown" ? "student status Not sure" : <>student status <Unanswered step="household" /></>;
  const pence = p.earningsUnknown ? null : parsePounds(p.earnings);
  const earnings: ReactNode = p.earningsUnknown ? "earnings Not sure" : pence === null
    ? <>earnings <Unanswered step="household" /></>
    : `earning ${formatPence(pence, pence % 100 !== 0)} ${periodLabel(p.earningsPeriod)}`;
  return <>{p.relationship === "self" ? "Aged " : <>{relationship}, aged </>}{age}
    {asksStudyAndEarnings(p) && <>, {student}, {earnings}</>}
  </>;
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
  const store = useStore();
  const { draft, answers, followUps, setFollowUps, commitDraft } = store;
  const pending = hasUncommittedFacts(store);
  const router = useRouter();
  const returningToQuestions = useRef(false);
  const missing = validateDraft(draft);
  useDocumentTitle("Check your answers", missing.length > 0);
  useEffect(() => {
    if (pending && !missing.length) {
      returningToQuestions.current = true;
      commitDraft();
      router.replace("/check/questions");
    } else if (!pending && !returningToQuestions.current && followUps.last === null && !missing.length) {
      router.replace("/check/questions");
    }
  }, [pending, missing.length, commitDraft, followUps.last, router]);

  return (
    <>
      <div className={s.heading}>
        <p className={`${s.eyebrow} ${s.stepCount}`}>{stepProgress(6)}</p>
        <h1 className={s.title}>Check your answers</h1>
        <p className={s.lede}>Change anything that&apos;s wrong. &ldquo;Not sure&rdquo; is fine: we&apos;ll show a range where it matters.</p>
      </div>

      <MissingAnswers issues={missing} />
      <Peek pose="review" autoplay>
        <Summary title="Council" edit="council" unknown={draft.council === "UNKNOWN"} rows={[["Council area", draft.council === "UNKNOWN" ? <Unknown key="u" /> : councilSummary(draft) ?? <Unanswered step="council" />]]} />
      </Peek>
      <Summary
        title="Household"
        edit="household"
        unknown={draft.people.some((p) => asksStudyAndEarnings(p) && (p.student === "unknown" || p.earningsUnknown))}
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
      {!pending && answers.length > 0 && (
        <section className={s.summary} aria-label="A few questions">
          <div className={s.summaryHead}><h2>A few questions</h2></div>
          <dl>{answers.map(a => <div key={a.question_id}>
            <dt>{a.prompt}</dt>
            <dd>{a.skipped ? <Unknown /> : a.display} <Link href="/check/questions" onClick={() => setFollowUps(f => ({ ...f, cursor: a.question_id }))}>Edit<span className="sr-only"> {a.prompt}</span></Link></dd>
          </div>)}</dl>
        </section>
      )}

      <div className={s.reviewFooter}>
        <Link
          href={answers.length ? "/check/questions" : "/check/support"}
          className="btn btn-link"
          onClick={() => answers.length && setFollowUps(f => ({ ...f, cursor: f.path.at(-1) ?? null }))}
        >
          <Icon name="arrowLeft" size={18} stroke={2.4} />
          Back
        </Link>
        <Link
          href="/checking"
          aria-disabled={missing.length > 0 || pending || followUps.last === null || undefined}
          onClick={(event) => {
            if (missing.length) {
              event.preventDefault();
              document.getElementById("missing-answers")?.focus();
            } else if (pending || followUps.last === null) {
              event.preventDefault();
              commitDraft();
              router.replace("/check/questions");
            }
          }}
          className="btn btn-primary btn-xl"
        >
          See my plan
          <Icon name="arrowRight" stroke={2.4} />
        </Link>
      </div>
    </>
  );
}
