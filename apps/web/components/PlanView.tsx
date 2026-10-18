"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useId, useState, type MouseEvent, type ReactNode } from "react";
import {
  BADGES,
  DECIDES,
  ELIGIBILITY,
  ENTITLEMENTS,
  EXCLUSIVE_GROUPS,
  LIKELIHOOD,
  LIKELIHOOD_LABEL,
  VALUE_BASIS,
  actionName,
  adviserCta,
  host,
  reconciliationLead,
  referral,
  sourceTag,
  sourceTitle,
} from "@/lib/copy";
import {
  assessmentRange,
  attribution,
  citations,
  excludedCandidates,
  moneyPoint,
  STATUS_EXPLANATIONS,
} from "@/lib/citations";
import { difference, tradeOffsFor, TRADE_OFF_LABELS } from "@/lib/trade-offs";

import { useRules, type RuleState } from "@/lib/plan-rules";
import { useStore } from "@/lib/store";
import type {
  Action,
  Assessment,
  Badge,
  CouncilTaxLiability,
  Envelope,
  Reconciliation,
  Source,
} from "@/lib/types";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { EstimateFootnote, Header, SAMPLE_NAME, SampleBanner } from "./Header";
import { Peek } from "./Capybara";
import { EstimateNotice } from "./EstimateNotice";
import { HalfCircle, Icon } from "./Icon";
import s from "./plan.module.css";

const COUNT = ["", "One thing", "Two things", "Three things"];
// The single period phrase for every amount (the next 12 months, per ranking assumptions).
export const PERIOD = "in the next 12 months";
export const stepId = (id: string) => `step-${id}`;
export const whyLinkId = (id: string) => `why-${id}`;

/** The plan's heading, shared by the screen and the PDF. */
export const planHeading = (n: number, partial: boolean) =>
  n === 0
    ? "We couldn't find something to claim yet"
    : partial
      ? `${COUNT[n]} to check first`
      : n === 1
        ? "One thing to claim"
        : `${COUNT[n]} to claim, in this order`;

export const totalLabel = (n: number, partial: boolean) =>
  partial
    ? `Estimated value of what we could check, ${PERIOD}`
    : n > 1
      ? `Estimated value of ${n === 2 ? "both" : "all three"} together, ${PERIOD}`
      : `Estimated value ${PERIOD}`;

export const totalNote = (n: number, items = "cards") =>
  n > 1
    ? `A range, not a promise. It isn't the ${items} added up: some support only starts once something else is awarded, and anything we couldn't value isn't counted.`
    : "A range, not a promise. We won't guess an amount we couldn't work out.";

export function EligibilityChip({
  eligibility,
}: {
  eligibility: Action["eligibility"];
}) {
  if (eligibility === "eligible") {
    return (
      <span className="chip chip-blue">
        <Icon name="check" size={14} stroke={3} />
        {ELIGIBILITY.eligible}
      </span>
    );
  }
  return (
    <span
      className={`chip ${eligibility === "conditional" ? "chip-caution" : "chip-neutral"}`}
    >
      {eligibility === "conditional" ? (
        <HalfCircle />
      ) : (
        <Icon name="info" size={14} stroke={2.4} />
      )}
      {ELIGIBILITY[eligibility]}
    </span>
  );
}

export function BadgeTag({ badge }: { badge: Badge }) {
  const tone =
    badge === "curated_official_rule"
      ? s.tagBlue
      : badge === "stale" || badge === "conflict"
        ? s.tagCaution
        : s.tagNeutral;
  return (
    <span className={`tag ${tone}`}>
      {(badge === "stale" || badge === "conflict") && (
        <Icon name="warning" size={12} stroke={2.4} />
      )}
      {BADGES[badge]}
    </span>
  );
}

/** One provenance tag per source: an unverified source gets a single caution tag, never "Official rule" alone. */
export function SourceTag({
  src,
}: {
  src: Pick<Source, "badge" | "verification">;
}) {
  const { label, caution } = sourceTag(src);
  if (!caution) return <BadgeTag badge={src.badge} />;
  return (
    <span className={`tag ${s.tagCaution}`}>
      <Icon name="warning" size={12} stroke={2.4} />
      {label}
    </span>
  );
}

export function Disclosure({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div>
      <button
        type="button"
        className={s.disclosure}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((o) => !o)}
      >
        <Icon name="chevronDown" size={18} stroke={2.4} className={s.chevron} />
        {label}
      </button>
      <div id={id} hidden={!open}>
        {children}
      </div>
    </div>
  );
}

export function EvidenceCitations({
  ids,
  data,
}: {
  ids: string[];
  data: Assessment;
}) {
  return (
    <div className={s.evidence}>
      {ids.length === 0 && (
        <p>Evidence gap: no source references were supplied.</p>
      )}
      {citations(ids, data).map(({ id, source }) => (
        <div key={id} className={s.sourceCard}>
          {source ? (
            <>
              <a href={source.url}>{sourceTitle(id)} (opens another website)</a>
              <span>Source ID: {id}</span>
              <SourceTag src={source} />
              <p>{STATUS_EXPLANATIONS[source.badge]}</p>
              <span>
                Last checked: {source.last_checked_at ?? "not supplied"}.
                Retrieved: not supplied.
              </span>
              <span>
                Effective: {source.effective_from ?? "not supplied"} to{" "}
                {source.effective_to ?? "not supplied"}.
              </span>
              <span>
                {attribution(source)}{" "}
                {source.role &&
                  `Evidence role: ${source.role.replaceAll("_", " ")}.`}
              </span>
            </>
          ) : (
            <p role="note">
              Evidence gap: source {id} is missing from the assessment source
              register.
            </p>
          )}
        </div>
      ))}
      <p className={s.small}>
        Rule pack: {data.rule_pack_version}. Evidence is linked to this step as
        a whole. Separate references for each figure and condition were not
        supplied.
      </p>
    </div>
  );
}

export function TradeOffs({
  data,
  name,
  actionId,
}: {
  data: Assessment;
  name: (id: string) => string;
  actionId?: string;
}) {
  const items = tradeOffsFor(data.trade_offs, actionId);
  return (
    <>
      {items.map((item) => (
        <div
          key={item.entitlement_id}
          id={actionId ? undefined : `comparison-${item.entitlement_id}`}
          className={s.comparison}
        >
          <h3>Why not {name(item.entitlement_id)}?</h3>
          <p>
            <strong>{TRADE_OFF_LABELS[item.reason]}</strong>
          </p>
          <p>{item.explanation}</p>
          <p>
            Compared with:{" "}
            {item.versus_entitlement_ids.map(name).join(", ") ||
              "No selected action specified"}
            .
          </p>
          <p>
            Best plan including it:{" "}
            {item.best_plan_with_it === null
              ? "No feasible plan supplied"
              : item.best_plan_with_it.map(name).join(", ") || "Empty plan"}
            .
          </p>
          <p>
            First-year base-scenario difference:{" "}
            {difference(item.base_difference_first_year_pence)}.
          </p>
          {data.reconciliations
            .filter((r) => r.entitlement_id === item.entitlement_id)
            .map((r, index) => (
              <div key={index}>
                <p>{r.reason}</p>
                <p>
                  Model annual diagnostic: {moneyPoint(r.model_annual_pence)}.
                  Adjusted annual diagnostic:{" "}
                  {moneyPoint(r.adjusted_annual_pence)}. Status: {r.status}.
                </p>
                <p>Rules: {r.rule_ids.join(", ") || "none supplied"}.</p>
              </div>
            ))}
          <p className={s.small}>
            Evidence gap: no source or rule references were supplied for this
            comparison.
          </p>
        </div>
      ))}
    </>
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

/**
 * Plain words first (entitlement and status), then the rule's own explanation, fetched lazily.
 * The raw engine `reason` is diagnostic text, so it sits behind "Technical detail" (ADR 0011).
 */
function ReconciliationText({
  r,
  name,
  inPlan,
  rules,
  data,
}: {
  data: Assessment;
  r: Reconciliation;
  name: string;
  inPlan: boolean;
  rules: Record<string, RuleState>;
}) {
  const explanations = [
    ...new Set(
      r.rule_ids
        .map((id) => rules[id])
        .flatMap((rule) =>
          rule && rule !== "unavailable" && rule.explanation_template
            ? [rule.explanation_template]
            : [],
        ),
    ),
  ];
  return (
    <div className={s.reconText}>
      <p>
        {inPlan ? (
          <>
            <strong>Adjusted estimate.</strong>{" "}
            {reconciliationLead(r, name, true)}
          </>
        ) : (
          <strong>{reconciliationLead(r, name, false)}</strong>
        )}
      </p>
      {explanations.map((e) => (
        <p key={e}>{e}</p>
      ))}
      {r.rule_ids.map((id) => {
        const rule = rules[id];
        return (
          <div key={id}>
            <p className={s.small}>
              Rule {id}:{" "}
              {rule && rule !== "unavailable"
                ? `version ${rule.version}`
                : rule === "unavailable"
                  ? "could not be loaded"
                  : "loading"}
              .
            </p>
            {rule && rule !== "unavailable" && (
              <EvidenceCitations
                ids={rule.sources.map((source) => source.id)}
                data={data}
              />
            )}
          </div>
        );
      })}
      {r.status === "unresolved" && (
        <p>{DECIDES[r.entitlement_id] ?? "The awarding body decides."}</p>
      )}
      <p>
        Model annual diagnostic: {moneyPoint(r.model_annual_pence)}. Adjusted
        annual diagnostic: {moneyPoint(r.adjusted_annual_pence)}. These are
        annual diagnostics, not additional first-year awards.
      </p>
      <Disclosure label="Reconciliation reason">
        <p className={s.technical}>{r.reason}</p>
      </Disclosure>
    </div>
  );
}

function ActionCard({
  action,
  actions,
  name,
  sources,
  reconciliation,
  rules,
  adviceUrl,
  cta,
  last,
  data,
}: {
  action: Action;
  actions: Action[];
  name: (id: string) => string;
  sources: Record<string, Source>;
  reconciliation?: Reconciliation;
  rules: Record<string, RuleState>;
  adviceUrl?: string;
  cta: string;
  last: boolean;
  data: Assessment;
}) {
  const id = action.entitlement_id;
  const value = assessmentRange(action.value);
  // One tag per distinct label, so two unverified official sources show one caution tag.
  const tags = [
    ...new Map(
      action.source_ids
        .map((sid) => sources[sid])
        .filter(Boolean)
        .map((src) => [sourceTag(src).label, src] as const),
    ).values(),
  ];
  const { lower, upper, basis } = action.effort_minutes_range;
  const duty = action.ongoing_obligations[0];

  return (
    <li className={s.step}>
      <div aria-hidden="true" className={s.rail}>
        <span className={s.stepNumber}>{action.rank}</span>
        {!last && <span className={s.railLine} />}
      </div>
      {/* Focus target for the "Start with" link under the headline. */}
      <article
        id={stepId(id)}
        tabIndex={-1}
        aria-labelledby={`a-${id}`}
        className={`card ${s.actionCard}`}
        data-last={last || undefined}
      >
        <div className={s.actionHead}>
          <div className={s.actionTitleBlock}>
            <h3 id={`a-${id}`} className={s.actionTitle}>
              <span className="sr-only">Step {action.rank}: </span>
              {name(id)}
            </h3>
            <div className={s.chips}>
              <EligibilityChip eligibility={action.eligibility} />
              <span className={s.likelihood}>
                {LIKELIHOOD_LABEL}:{" "}
                <strong>{LIKELIHOOD[action.likelihood]}</strong>
              </span>
            </div>
          </div>
          <div className={s.actionValue}>
            {value ? (
              <>
                <span className={s.amount}>{value}</span>
                <span className={s.unit}>
                  {PERIOD} · {VALUE_BASIS[action.value.value_basis]}
                </span>
              </>
            ) : (
              <span className={s.unknownValue}>
                Not enough verified information to estimate
              </span>
            )}
            {duty && (
              <span className={s.duty}>
                <span className={s.dutyLabel}>Ongoing:</span> {duty}
              </span>
            )}
          </div>
        </div>

        {ENTITLEMENTS[id] && (
          <p className={s.description}>{ENTITLEMENTS[id].blurb}.</p>
        )}

        {action.prerequisite_ids.map((pre) => {
          const step = actions.find((a) => a.entitlement_id === pre);
          return (
            <p key={pre} className={s.dependency}>
              <Icon name="lock" size={18} />
              <span>
                <strong>
                  Depends on {step ? `step ${step.rank}` : name(pre)}.
                </strong>{" "}
                Apply once you&apos;re awarded {name(pre)}. Applying isn&apos;t
                the same as being awarded.
              </span>
            </p>
          );
        })}

        {action.exclusive_group && (
          <p className={s.swap}>
            <Icon name="swap" size={18} />
            <span>
              {EXCLUSIVE_GROUPS[action.exclusive_group] ??
                "Only one option in this group can apply."}
            </span>
          </p>
        )}

        <ul className={s.meta}>
          <li>
            <Icon name="clock" size={17} />
            <span>
              About {lower}–{upper} minutes to apply
              {basis && <span className={s.basis}> · {basis}</span>}
            </span>
          </li>
          <li>
            <Icon name="hourglass" size={17} />
            {action.waiting_time_note}
          </li>
        </ul>

        {reconciliation && (
          <div role="note" className={`notice notice-caution ${s.cardNotice}`}>
            <Icon name="warning" size={20} />
            <ReconciliationText
              r={reconciliation}
              name={name(id)}
              inPlan
              rules={rules}
              data={data}
            />
          </div>
        )}

        <Disclosure label="Assumptions, ongoing duties and risks">
          <div className={s.details}>
            <List title="We assumed" items={action.assumptions} />
            <List title="Ongoing duties" items={action.ongoing_obligations} />
            <List title="Risks" items={action.risks} />
          </div>
        </Disclosure>

        <Disclosure label="Figures and their evidence">
          <p>
            Base scenario, first year:{" "}
            {moneyPoint(action.base_scenario_first_year_value_pence)}
          </p>
          <p>
            Expected first-year value:{" "}
            {moneyPoint(action.expected_first_year_value_pence)}
          </p>
          <EvidenceCitations ids={action.source_ids} data={data} />
        </Disclosure>
        {tradeOffsFor(data.trade_offs, id).map((item) => (
          <p key={item.entitlement_id} className={s.small}>
            <a href={`#comparison-${item.entitlement_id}`}>
              Why not {name(item.entitlement_id)}?
            </a>{" "}
            {TRADE_OFF_LABELS[item.reason]}
          </p>
        ))}
        <div className={s.actionFooter}>
          <p className={s.provenance}>
            {tags.map((src) => (
              <SourceTag key={sourceTag(src).label} src={src} />
            ))}
            <span>
              {action.apply_url
                ? `Opens ${host(action.apply_url).replace(/^www\./, "")}. `
                : ""}
              {DECIDES[id] ?? "The awarding body decides."}
            </span>
          </p>
          <div className={s.buttons}>
            <Link
              id={whyLinkId(id)}
              href={`/plan/why/${id}`}
              className="btn btn-secondary"
              scroll={false}
            >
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
                  {cta}
                  <Icon name="external" size={16} stroke={2.4} />
                  <span className="sr-only"> (opens another website)</span>
                </a>
              )
            )}
          </div>
        </div>
        {!action.apply_url && (
          <p className={s.noLink}>
            We haven&apos;t checked an official application link for this yet,
            so we won&apos;t guess one.
          </p>
        )}
      </article>
    </li>
  );
}

export const ROUTE = {
  exempt: "Exempt",
  single_person_discount: "Single person discount",
  none: "No discount",
  unknown: "Not checked",
} as const;

function CouncilTaxPanel({
  liability,
}: {
  liability: CouncilTaxLiability;
  reliefStep?: number;
}) {
  return (
    <section aria-labelledby="ctax-title" className={`card ${s.ctax}`}>
      <h2 id="ctax-title" className={s.sectionTitleSm}>
        Your council tax
      </h2>
      <p>Annual liability · {ROUTE[liability.route]}</p>
      <dl className={s.ctaxRows}>
        <div>
          <dt>Full bill, without water and sewerage</dt>
          <dd>{moneyPoint(liability.baseline_annual_pence)}</dd>
        </div>
        <div>
          <dt>Residual bill before Council Tax Reduction</dt>
          <dd>{moneyPoint(liability.residual_before_ctr_annual_pence)}</dd>
        </div>
        <div>
          <dt>Council Tax Reduction</dt>
          <dd>{moneyPoint(liability.ctr_annual_pence)}</dd>
        </div>
      </dl>
      <p className={s.small}>
        The liability figures supplied with your assessment. Check the council
        tax actions and their evidence before relying on these figures.
      </p>
    </section>
  );
}

/** Evidence and coverage, separate from operational errors: degraded can be true with errors: []. */
function DegradedNotice({ sources }: { sources: Source[] }) {
  const unverified = sources.filter(
    (src) => src.verification !== "verified",
  ).length;
  return (
    <p role="note" className="notice notice-caution">
      <Icon name="warning" size={22} />
      {unverified > 0 ? (
        <span>
          <strong>Our sources haven&apos;t all been re-checked yet.</strong>{" "}
          {unverified === sources.length
            ? `None of the ${sources.length} sources behind this plan has been re-checked yet`
            : `${unverified} of the ${sources.length} sources behind this plan haven't been re-checked yet`}
          , so treat these estimates as provisional. &ldquo;Why this?&rdquo;
          shows which sources each step uses.
        </span>
      ) : (
        <span>
          <strong>
            Some evidence or coverage behind this plan is limited.
          </strong>{" "}
          What&apos;s below still stands, but check with the awarding body
          before relying on it.
        </span>
      )}
    </p>
  );
}

/** Title for the plan and its overlays (WCAG 2.4.2), set here because the layout outlives each overlay. */
function planTitle(
  pathname: string,
  name: (id: string) => string,
  sample: string | null,
) {
  if (pathname === "/plan/sources") return "Source status";
  if (pathname.startsWith("/plan/why/"))
    return `Why this? ${name(decodeURIComponent(pathname.slice("/plan/why/".length)))}`;
  return sample ? `Sample plan for ${sample}` : "Your plan";
}

export function PlanView({
  result,
  onExit,
}: {
  result: Envelope<Assessment>;
  onExit: (href: string, clear: () => void) => void;
}) {
  const { sample, catalogue, startSample, reset } = useStore();
  const router = useRouter();
  const pathname = usePathname();
  const data = result.data!;
  const name = (id: string) =>
    actionName(id, catalogue, data.council_tax_liability.route);
  const sources = Object.fromEntries(
    [...result.provenance, ...data.sources].map((src) => [src.id, src]),
  );
  const actions = [...data.actions].sort((a, b) => a.rank - b.rank);
  const partial = result.degraded || result.errors.length > 0;
  const headline = assessmentRange(data.headline);
  const n = actions.length;
  const reliefStep = actions.find(
    (a) => a.entitlement_id === "council-tax-relief",
  )?.rank;
  const omissions = excludedCandidates(data).filter(
    (item) => item.tradeOff === null,
  );
  const reasons = data.reconciliations.filter(
    (r) =>
      !actions.some((a) => a.entitlement_id === r.entitlement_id) &&
      !excludedCandidates(data).some((item) => item.id === r.entitlement_id),
  );
  const referrals = data.referral_urls;
  const rules = useRules(data.reconciliations.flatMap((r) => r.rule_ids));
  useDocumentTitle(planTitle(pathname, name, sample && SAMPLE_NAME[sample]));

  const jumpToFirst = (e: MouseEvent<HTMLAnchorElement>) => {
    const card = document.getElementById(stepId(actions[0].entitlement_id));
    if (!card) return;
    // No fragment in the URL; move focus so keyboard and screen reader users land on the step.
    e.preventDefault();
    card.scrollIntoView({ block: "start" });
    card.focus({ preventScroll: true });
  };

  return (
    <>
      {sample && (
        <SampleBanner
          sample={sample}
          onOwnAnswers={() => onExit("/check/council", reset)}
          onSwitch={() => onExit("/checking", () => startSample("jamie"))}
        />
      )}
      <Header variant="plan" />
      <main id="main" className={`container ${s.main}`}>
        <EstimateNotice text={data.estimate_notice} />

        {partial && (
          <div role="status" className={`notice notice-caution ${s.partial}`}>
            <Icon name="warning" size={22} />
            <div className={s.partialBody}>
              <p>
                <strong>Partial results.</strong>{" "}
                {data.omitted_entitlement_ids.length
                  ? `We couldn't check ${new Intl.ListFormat("en-GB").format(data.omitted_entitlement_ids.map(name))}, so they aren't in this plan.`
                  : result.errors.length
                    ? "Part of our service didn't respond."
                    : "Some evidence or coverage is limited."}{" "}
                These are provisional estimates for the information we could
                check.
              </p>
              <button
                type="button"
                className="btn btn-utility"
                onClick={() => router.push("/checking")}
              >
                <Icon name="refresh" size={18} stroke={2.4} />
                Try again
              </button>
            </div>
          </div>
        )}

        {result.degraded && <DegradedNotice sources={Object.values(sources)} />}

        <div className={s.heroRow}>
          <div className={s.heroMain}>
            <div>
              <p className={s.eyebrow}>Your plan for this week</p>
              <h1 className={s.title}>{planHeading(n, partial)}</h1>
              {n > 0 && (
                <p className={s.startWith}>
                  <span>Start with:</span>
                  <a
                    href={`#${stepId(actions[0].entitlement_id)}`}
                    className="btn btn-link"
                    onClick={jumpToFirst}
                  >
                    {name(actions[0].entitlement_id)}
                    <Icon name="arrowDown" size={18} stroke={2.4} />
                  </a>
                </p>
              )}
            </div>

            <Peek pose={n === 0 ? "search" : "proud"}>
              <section
                aria-labelledby="total-label"
                className={`card ${s.total}`}
              >
                <p id="total-label" className={s.totalLabel}>
                  {totalLabel(n, partial)}
                </p>
                {headline ? (
                  <p className={s.figure}>{headline}</p>
                ) : (
                  <p className={s.figureUnknown}>
                    Not enough verified information to estimate
                  </p>
                )}
                <p className={s.totalNote}>{totalNote(n)}</p>
                <div className={s.totalDetails}>
                  <Disclosure label="How we ordered these">
                    <div className={s.how}>
                      <p>
                        We put what&apos;s worth most over the next 12 months
                        first, and anything another step depends on before it.
                        Time to apply only breaks ties.
                      </p>
                      {!data.ranking.calibrated && (
                        <p className={s.cautionLine}>
                          <Icon name="warning" size={18} />
                          This order isn&apos;t checked against real award rates
                          yet, so treat close values as a tie.
                        </p>
                      )}
                      <p>
                        Objective: {data.ranking.objective.replaceAll("_", " ")}
                        . Quick-wins limit:{" "}
                        {data.ranking.quick_wins_max_minutes === null
                          ? "not applied"
                          : `${data.ranking.quick_wins_max_minutes} minutes`}
                        .
                      </p>
                      <List
                        title="We assumed"
                        items={data.ranking.assumptions}
                      />
                      <p>
                        <strong>What could change the order:</strong>{" "}
                        {data.ranking.sensitivity_note}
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
              <Link
                id="sources-link"
                href="/plan/sources"
                className="btn btn-link"
                scroll={false}
              >
                <Icon name="pulse" size={18} />
                Source status
              </Link>
              <button type="button" className="btn btn-link" onClick={() => window.print()}>
                <Icon name="download" size={18} />
                Save as PDF
              </button>
            </div>
          </div>
          <CouncilTaxPanel
            liability={data.council_tax_liability}
            reliefStep={reliefStep}
          />
        </div>

        {n > 0 && (
          <section aria-labelledby="steps-title" className={s.steps}>
            <div>
              <h2 id="steps-title" className={s.sectionTitle}>
                {n === 1 ? "Do this" : "Do these in order"}
              </h2>
              <p className={s.muted}>
                Each step shows what it could be worth, how long it takes, and
                what it depends on.
              </p>
            </div>
            <ol className={s.stepList}>
              {actions.map((a, i) => (
                <ActionCard
                  key={a.entitlement_id}
                  data={data}
                  action={a}
                  actions={actions}
                  name={name}
                  sources={sources}
                  reconciliation={data.reconciliations.find(
                    (r) => r.entitlement_id === a.entitlement_id,
                  )}
                  rules={rules}
                  adviceUrl={referrals[0]}
                  cta={adviserCta(
                    a.entitlement_id,
                    data.council_tax_liability.route,
                  )}
                  last={i === n - 1}
                />
              ))}
            </ol>
          </section>
        )}

        {(data.trade_offs !== undefined ||
          data.ranking.feasible_portfolio_count !== undefined) && (
          <section
            className={`card ${s.callout}`}
            aria-labelledby="compared-title"
          >
            <h2 id="compared-title" className={s.sectionTitleSm}>
              What we compared
            </h2>
            {data.ranking.feasible_portfolio_count !== undefined && (
              <p>
                We compared {data.ranking.feasible_portfolio_count} feasible
                combinations, including the empty plan.
              </p>
            )}
            <TradeOffs data={data} name={name} />
          </section>
        )}
        {data.earnings_scenarios.length > 0 && (
          <section className={`card ${s.callout}`}>
            <h2 className={s.sectionTitleSm}>Earnings scenarios</h2>
            <p>
              Annual earnings and net household income, supplied with your
              assessment. Unreconciled points are not estimates to rely on.
            </p>
            <ul className={s.bullets}>
              {data.earnings_scenarios.map((point, i) => (
                <li key={i}>
                  Earnings: {moneyPoint(point.employment_income_annual_pence)};
                  net household income:{" "}
                  {moneyPoint(point.net_household_income_annual_pence)}.{" "}
                  {point.reconciled ? "Reconciled" : "Not reconciled"}.
                </li>
              ))}
            </ul>
          </section>
        )}
        {reasons.length > 0 && (
          <section
            aria-labelledby="why-not-title"
            className={`card ${s.callout}`}
          >
            <h2 id="why-not-title" className={s.sectionTitleSm}>
              Why some support isn&apos;t here
            </h2>
            <ul className={s.reasons}>
              {reasons.map((r) => (
                <li key={r.entitlement_id}>
                  <ReconciliationText
                    r={r}
                    name={name(r.entitlement_id)}
                    inPlan={false}
                    rules={rules}
                    data={data}
                  />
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
                  What we left out
                </h2>
                <p className={s.muted}>
                  Not checked doesn&apos;t mean you can&apos;t get these.
                </p>
              </div>
              <ul className={s.tiles}>
                {omissions.map(({ id }) => (
                  <li key={id} className={`card ${s.tile}`}>
                    <span className={s.tileIcon}>
                      <Icon name={ENTITLEMENTS[id]?.icon ?? "info"} size={20} />
                    </span>
                    <div>
                      <strong>{name(id)}</strong>
                      <span className={s.muted}>
                        No separate reason was supplied for leaving this out.
                      </span>
                      {data.reconciliations
                        .filter((r) => r.entitlement_id === id)
                        .map((r, i) => (
                          <ReconciliationText
                            key={i}
                            r={r}
                            name={name(id)}
                            inPlan={false}
                            rules={rules}
                            data={data}
                          />
                        ))}
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {referrals.length > 0 && (
            <section aria-labelledby="advice-title" className={s.lowerCol}>
              <div>
                <h2 id="advice-title" className={s.sectionTitleSm}>
                  Get free advice
                </h2>
                <p className={s.muted}>
                  An adviser can check what we couldn&apos;t.
                </p>
              </div>
              <ul className={s.tiles}>
                {referrals.map((url) => (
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
              <span className="chip chip-neutral">
                Not ranked · not in your total
              </span>
            </div>
            <ul className={s.otherGrid}>
              {data.financial_information.map((f) => (
                <li key={f.id} className={`card ${s.other}`}>
                  <strong>{name(f.id)}</strong>
                  <p>{f.information}</p>
                  <p>
                    <strong>Your own money goes in.</strong>{" "}
                    {f.required_contribution_note}
                  </p>
                  <List title="Risks" items={f.risks} />
                  <EvidenceCitations ids={f.source_ids} data={data} />
                </li>
              ))}
            </ul>
          </section>
        )}
        <p className={s.small}>
          Contains public sector information licensed under the Open Government
          Licence v3.0. Sources: GOV.UK, legislation.gov.uk, mygov.scot,
          Transport Scotland and The Scottish Government (Council Tax by band
          2026-27). Social tariff information © Ofcom copyright, from
          Ofcom&apos;s social tariffs page. Estimates use PolicyEngine UK
          (AGPL-3.0). Unclaimed is not official advice.
        </p>
      </main>
      <EstimateFootnote
        meta={`Rules: ${data.rule_pack_version} · Model: ${data.model_version ?? "not available"} · Snapshot: ${result.snapshot_id ?? "not available"}`}
      />
    </>
  );
}
