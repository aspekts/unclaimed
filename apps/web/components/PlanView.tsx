"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useState, type ReactNode } from "react";
import {
  BADGES,
  DECIDES,
  ELIGIBILITY,
  ENTITLEMENTS,
  EXCLUSIVE_GROUPS,
  LIKELIHOOD,
  VALUE_BASIS,
  entitlementName,
  host,
  referral,
} from "@/lib/copy";
import { formatPence, formatRange } from "@/lib/facts";
import { useStore } from "@/lib/store";
import type { Action, Assessment, Badge, CouncilTaxLiability, Envelope, Reconciliation, Source } from "@/lib/types";
import { Peek } from "./Capybara";
import { EstimateFootnote, Header, SampleBanner } from "./Header";
import { HalfCircle, Icon } from "./Icon";
import s from "./plan.module.css";

const COUNT = ["", "One thing", "Two things", "Three things"];

/** The plan's heading, shared by the screen and the PDF. */
export const planTitle = (n: number, partial: boolean) =>
  n === 0
    ? "We couldn't find something to claim yet"
    : partial
      ? `${COUNT[n]} you can claim now`
      : n === 1
        ? "One thing to claim"
        : `${COUNT[n]} to claim, in this order`;

export const totalLabel = (n: number, partial: boolean) =>
  partial
    ? "Estimated value of what we could check, over the next 12 months"
    : n > 1
      ? `Estimated value of ${n === 2 ? "both" : "all three"} together, over the next 12 months`
      : "Estimated value over the next 12 months";

export const totalNote = (n: number, items = "cards") =>
  n > 1
    ? `A range, not a promise. It isn't the ${items} added up: some support only starts once something else is awarded, and anything we couldn't value isn't counted.`
    : "A range, not a promise. We won't guess an amount we couldn't work out.";

export const ROUTE = {
  exempt: "Exempt",
  single_person_discount: "Single person discount",
  none: "No discount",
  unknown: "Not checked",
} as const;

/** Display arithmetic on backend components only; never a portfolio total. Null baseline: nothing to show. */
export function councilTaxSummary({ baseline_annual_pence: baseline, residual_before_ctr_annual_pence: residual, ctr_annual_pence: ctr }: CouncilTaxLiability) {
  if (baseline === null) return null;
  const relief = residual === null ? null : baseline - residual;
  const pay = residual !== null && ctr !== null ? Math.max(0, residual - ctr) : residual;
  const paid = baseline > 0 && pay !== null ? Math.round((pay / baseline) * 100) : null;
  return { baseline, relief, ctr, pay, paid };
}

export function EligibilityChip({ eligibility }: { eligibility: Action["eligibility"] }) {
  if (eligibility === "eligible") {
    return (
      <span className="chip chip-blue">
        <Icon name="check" size={14} stroke={3} />
        {ELIGIBILITY.eligible}
      </span>
    );
  }
  return (
    <span className={`chip ${eligibility === "conditional" ? "chip-caution" : "chip-neutral"}`}>
      {eligibility === "conditional" ? <HalfCircle /> : <Icon name="info" size={14} stroke={2.4} />}
      {ELIGIBILITY[eligibility]}
    </span>
  );
}

export function BadgeTag({ badge }: { badge: Badge }) {
  const tone = badge === "curated_official_rule" ? s.tagBlue : badge === "stale" || badge === "conflict" ? s.tagCaution : s.tagNeutral;
  return (
    <span className={`tag ${tone}`}>
      {(badge === "stale" || badge === "conflict") && <Icon name="warning" size={12} stroke={2.4} />}
      {BADGES[badge]}
    </span>
  );
}

function Disclosure({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div>
      <button type="button" className={s.disclosure} aria-expanded={open} aria-controls={id} onClick={() => setOpen((o) => !o)}>
        <Icon name="chevronDown" size={18} stroke={2.4} className={s.chevron} />
        {label}
      </button>
      <div id={id} hidden={!open}>
        {children}
      </div>
    </div>
  );
}

function List({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div>
      <p className={s.listTitle}>{title}</p>
      <ul className={s.bullets}>
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function ActionCard({
  action,
  actions,
  name,
  sources,
  reconciliation,
  adviceUrl,
  last,
}: {
  action: Action;
  actions: Action[];
  name: (id: string) => string;
  sources: Record<string, Source>;
  reconciliation?: Reconciliation;
  adviceUrl?: string;
  last: boolean;
}) {
  const id = action.entitlement_id;
  const value = formatRange(action.value);
  const badges = [...new Set(action.source_ids.map((sid) => sources[sid]?.badge).filter(Boolean))] as Badge[];
  const { lower, upper } = action.effort_minutes_range;

  return (
    <li className={s.step}>
      <div aria-hidden="true" className={s.rail}>
        <span className={s.stepNumber}>{action.rank}</span>
        {!last && <span className={s.railLine} />}
      </div>
      <article aria-labelledby={`a-${id}`} className={`card ${s.actionCard}`} data-last={last || undefined}>
        <div className={s.actionHead}>
          <div className={s.actionTitleBlock}>
            <h3 id={`a-${id}`} className={s.actionTitle}>
              <span className="sr-only">Step {action.rank}: </span>
              {name(id)}
            </h3>
            <div className={s.chips}>
              <EligibilityChip eligibility={action.eligibility} />
              <span className={s.likelihood}>
                Likelihood: <strong>{LIKELIHOOD[action.likelihood]}</strong>
              </span>
            </div>
          </div>
          <div className={s.actionValue}>
            {value ? (
              <>
                <span className={s.amount}>{value}</span>
                <span className={s.unit}>in the first year · {VALUE_BASIS[action.value.value_basis]}</span>
              </>
            ) : (
              <span className={s.unknownValue}>Not enough verified information to estimate</span>
            )}
          </div>
        </div>

        {ENTITLEMENTS[id] && <p className={s.description}>{ENTITLEMENTS[id].blurb}.</p>}

        {action.prerequisite_ids.map((pre) => {
          const step = actions.find((a) => a.entitlement_id === pre);
          return (
            <p key={pre} className={s.dependency}>
              <Icon name="lock" size={18} />
              <span>
                <strong>Depends on {step ? `step ${step.rank}` : name(pre)}.</strong> Apply once you&apos;re awarded {name(pre)}.
                Applying isn&apos;t the same as being awarded.
              </span>
            </p>
          );
        })}

        {action.exclusive_group && (
          <p className={s.swap}>
            <Icon name="swap" size={18} />
            <span>{EXCLUSIVE_GROUPS[action.exclusive_group] ?? "Only one option in this group can apply."}</span>
          </p>
        )}

        <ul className={s.meta}>
          <li>
            <Icon name="clock" size={17} />
            About {lower}–{upper} minutes to apply (our estimate)
          </li>
          <li>
            <Icon name="hourglass" size={17} />
            {action.waiting_time_note}
          </li>
        </ul>

        {reconciliation && (
          <p role="note" className={`notice notice-caution ${s.cardNotice}`}>
            <Icon name="warning" size={20} />
            <span>
              <strong>Adjusted estimate.</strong> {reconciliation.reason}
            </span>
          </p>
        )}

        <Disclosure label="Assumptions, ongoing duties and risks">
          <div className={s.details}>
            <List title="We assumed" items={action.assumptions} />
            <List title="Ongoing duties" items={action.ongoing_obligations} />
            <List title="Risks" items={action.risks} />
          </div>
        </Disclosure>

        <div className={s.actionFooter}>
          <p className={s.provenance}>
            {badges.map((b) => (
              <BadgeTag key={b} badge={b} />
            ))}
            <span>
              {action.apply_url ? `Opens ${host(action.apply_url).replace(/^www\./, "")}. ` : ""}
              {DECIDES[id] ?? "The awarding body decides."}
            </span>
          </p>
          <div className={s.buttons}>
            <Link href={`/plan/why/${id}`} className="btn btn-secondary" scroll={false}>
              Why this?<span className="sr-only"> {name(id)}</span>
            </Link>
            {action.apply_url ? (
              <a href={action.apply_url} className="btn btn-primary">
                Apply on {host(action.apply_url).replace(/^www\./, "")}
                <Icon name="external" size={16} stroke={2.4} />
                <span className="sr-only"> (opens official site)</span>
              </a>
            ) : (
              adviceUrl && (
                <a href={adviceUrl} className="btn btn-primary">
                  Ask an adviser how to apply
                  <Icon name="external" size={16} stroke={2.4} />
                  <span className="sr-only"> (opens another website)</span>
                </a>
              )
            )}
          </div>
        </div>
        {!action.apply_url && <p className={s.noLink}>We haven&apos;t checked an official application link for this yet.</p>}
      </article>
    </li>
  );
}

function CouncilTaxPanel({ liability, reliefStep }: { liability: CouncilTaxLiability; reliefStep?: number }) {
  const summary = councilTaxSummary(liability);
  if (!summary) return null;
  const { baseline, relief, ctr, pay, paid } = summary;
  const { route } = liability;
  const money = (p: number) => formatPence(p, true);

  return (
    <section aria-labelledby="ctax-title" className={`card ${s.ctax}`}>
      <div className={s.ctaxHead}>
        <h2 id="ctax-title" className={s.sectionTitleSm}>
          Your council tax
        </h2>
        <span className={`tag ${s.tagBlue}`}>{ROUTE[route]}</span>
      </div>
      {paid !== null && (
        <div className={s.bar} aria-hidden="true">
          <span style={{ width: `${paid}%` }} />
        </div>
      )}
      <dl className={s.ctaxRows}>
        <div>
          <dt>
            Yearly bill<span>Without water and sewerage</span>
          </dt>
          <dd>{money(baseline)}</dd>
        </div>
        {relief !== null && relief > 0 && (
          <div>
            <dt>
              {route === "exempt" ? "Exemption" : route === "single_person_discount" ? "Single person discount" : "Discount"}
              <span>{reliefStep ? `Once you claim step ${reliefStep}` : "Already applied"}</span>
            </dt>
            <dd>−{money(relief)}</dd>
          </div>
        )}
        {route !== "exempt" && (
          <div>
            <dt>
              Council Tax Reduction
              <span>{ctr === null ? "We couldn't check this" : ctr === 0 ? "Not expected from your answers" : "If you're awarded it"}</span>
            </dt>
            <dd>{ctr === null ? <span className="chip chip-caution">Not checked</span> : ctr === 0 ? money(0) : `−${money(ctr)}`}</dd>
          </div>
        )}
        <div className={s.ctaxTotal}>
          <dt>You&apos;d pay</dt>
          <dd>
            {pay === null ? "Not checked" : money(pay)}
            {pay !== null && ctr === null && route !== "exempt" && <span>or less, after any reduction</span>}
          </dd>
        </div>
      </dl>
      <p className={s.small}>Discounts and reductions never add up to more than your bill.</p>
    </section>
  );
}

export function PlanView({ result }: { result: Envelope<Assessment> }) {
  const { sample, catalogue, startSample, reset } = useStore();
  const router = useRouter();
  const data = result.data!;
  const name = (id: string) => entitlementName(id, catalogue);
  const sources = Object.fromEntries([...result.provenance, ...data.sources].map((src) => [src.id, src]));
  const actions = [...data.actions].sort((a, b) => a.rank - b.rank);
  const partial = result.errors.length > 0;
  const headline = formatRange(data.headline);
  const n = actions.length;
  const reliefStep = actions.find((a) => a.entitlement_id === "council-tax-relief")?.rank;
  const reasons = data.reconciliations.filter((r) => !actions.some((a) => a.entitlement_id === r.entitlement_id));

  return (
    <>
      {sample && (
        <SampleBanner
          sample={sample}
          onOwnAnswers={() => {
            reset();
            router.push("/check/council");
          }}
          onSwitch={() => {
            startSample("jamie");
            router.push("/checking");
          }}
        />
      )}
      <Header variant="plan" />
      <main className={`container ${s.main}`}>
        <p className="notice notice-info">
          <Icon name="info" size={22} />
          <strong>{data.estimate_notice}</strong>
        </p>

        {partial && (
          <div role="status" className={`notice notice-caution ${s.partial}`}>
            <Icon name="warning" size={22} />
            <div className={s.partialBody}>
              <p>
                <strong>Some results are missing.</strong>{" "}
                {data.omitted_entitlement_ids.length
                  ? `We couldn't check ${new Intl.ListFormat("en-GB").format(data.omitted_entitlement_ids.map(name))}, so they aren't in this plan.`
                  : "Part of our service didn't respond."}{" "}
                What&apos;s below still stands.
              </p>
              <button type="button" className="btn btn-caution" onClick={() => router.push("/checking")}>
                <Icon name="refresh" size={18} stroke={2.4} />
                Try again
              </button>
            </div>
          </div>
        )}

        <div className={s.heroRow}>
          <div className={s.heroMain}>
            <div>
              <p className={s.eyebrow}>Your plan for this week</p>
              <h1 className={s.title}>{planTitle(n, partial)}</h1>
            </div>

            <Peek pose={n === 0 ? "search" : "proud"}>
              <section aria-labelledby="total-label" className={`card ${s.total}`}>
                <p id="total-label" className={s.totalLabel}>
                  {totalLabel(n, partial)}
                </p>
                {headline ? (
                  <p className={s.figure}>
                    {headline} <span>a year</span>
                  </p>
                ) : (
                  <p className={s.figureUnknown}>Not enough verified information to estimate</p>
                )}
                <p className={s.totalNote}>{totalNote(n)}</p>
                <div className={s.totalDetails}>
                  <Disclosure label="How we ordered these">
                    <div className={s.how}>
                      <p>
                        We put what&apos;s worth most over the next 12 months first, and anything another step depends on before it.
                        Time to apply only breaks ties.
                      </p>
                      {!data.ranking.calibrated && (
                        <p className={s.cautionLine}>
                          <Icon name="warning" size={18} />
                          This order isn&apos;t checked against real award rates yet, so treat close values as a tie.
                        </p>
                      )}
                      <List title="We assumed" items={data.ranking.assumptions} />
                      <p>
                        <strong>What could change the order:</strong> {data.ranking.sensitivity_note}
                      </p>
                    </div>
                  </Disclosure>
                </div>
              </section>
            </Peek>

            <div className={s.links}>
              {!sample && (
                <Link href="/check/review" className="btn btn-link">
                  <Icon name="pencil" size={18} />
                  Edit your answers
                </Link>
              )}
              <Link href="/plan/sources" className="btn btn-link" scroll={false}>
                <Icon name="pulse" size={18} />
                Source status
              </Link>
              <button type="button" className="btn btn-link" onClick={() => window.print()}>
                <Icon name="download" size={18} />
                Save as PDF
              </button>
            </div>
          </div>
          <CouncilTaxPanel liability={data.council_tax_liability} reliefStep={reliefStep} />
        </div>

        {n > 0 && (
          <section aria-labelledby="steps-title" className={s.steps}>
            <div>
              <h2 id="steps-title" className={s.sectionTitle}>
                {n === 1 ? "Do this" : "Do these in order"}
              </h2>
              <p className={s.muted}>Each step shows what it could be worth, how long it takes, and what it depends on.</p>
            </div>
            <ol className={s.stepList}>
              {actions.map((a, i) => (
                <ActionCard
                  key={a.entitlement_id}
                  action={a}
                  actions={actions}
                  name={name}
                  sources={sources}
                  reconciliation={data.reconciliations.find((r) => r.entitlement_id === a.entitlement_id)}
                  adviceUrl={data.referral_urls[0]}
                  last={i === n - 1}
                />
              ))}
            </ol>
          </section>
        )}

        {reasons.length > 0 && (
          <section aria-labelledby="why-not-title" className={`card ${s.callout}`}>
            <h2 id="why-not-title" className={s.sectionTitleSm}>
              Why some support isn&apos;t here
            </h2>
            <ul className={s.reasons}>
              {reasons.map((r) => (
                <li key={r.entitlement_id}>
                  <strong>{name(r.entitlement_id)}.</strong> {r.reason}
                </li>
              ))}
            </ul>
            {!sample && (
              <div>
                <Link href="/check/review" className="btn btn-secondary">
                  Check my answers
                </Link>
              </div>
            )}
          </section>
        )}

        <div className={s.lower}>
          {data.omitted_entitlement_ids.length > 0 && (
            <section aria-labelledby="omitted-title" className={s.lowerCol}>
              <div>
                <h2 id="omitted-title" className={s.sectionTitleSm}>
                  Not included yet
                </h2>
                <p className={s.muted}>Not checked doesn&apos;t mean you can&apos;t get these.</p>
              </div>
              <ul className={s.tiles}>
                {data.omitted_entitlement_ids.map((id) => (
                  <li key={id} className={`card ${s.tile}`}>
                    <span className={s.tileIcon}>
                      <Icon name={ENTITLEMENTS[id]?.icon ?? "info"} size={20} />
                    </span>
                    <span>
                      <strong>{name(id)}</strong>
                      <span className={s.muted}>
                        Not checked: {partial ? "part of our service didn't respond." : "we couldn't confirm this from the information we have."}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {data.referral_urls.length > 0 && (
            <section aria-labelledby="advice-title" className={s.lowerCol}>
              <div>
                <h2 id="advice-title" className={s.sectionTitleSm}>
                  Get free advice
                </h2>
                <p className={s.muted}>An adviser can check what we couldn&apos;t.</p>
              </div>
              <ul className={s.tiles}>
                {data.referral_urls.map((url) => (
                  <li key={url}>
                    <a href={url} className={`card ${s.adviceCard}`}>
                      <span>
                        <strong>{referral(url).name}</strong>
                        <span className={s.muted}>{referral(url).note}</span>
                      </span>
                      <Icon name="external" size={18} stroke={2.4} />
                      <span className="sr-only"> (opens another website)</span>
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        {data.financial_information.length > 0 && (
          <section aria-labelledby="other-title" className={s.steps}>
            <div className={s.otherHead}>
              <h2 id="other-title" className={s.sectionTitleSm}>
                Other things to know
              </h2>
              <span className="chip chip-neutral">Not ranked · not in your total</span>
            </div>
            <ul className={s.otherGrid}>
              {data.financial_information.map((f) => (
                <li key={f.id} className={`card ${s.other}`}>
                  <strong>{name(f.id)}</strong>
                  <p>{f.information}</p>
                  <p>
                    <strong>Your own money goes in.</strong> {f.required_contribution_note}
                  </p>
                  <List title="Risks" items={f.risks} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
      <EstimateFootnote
        meta={`Rules: ${data.rule_pack_version} · Model: ${data.model_version ?? "not available"} · Snapshot: ${result.snapshot_id ?? "not available"}`}
      />
    </>
  );
}
