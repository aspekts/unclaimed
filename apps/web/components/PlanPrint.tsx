"use client";

import type { ReactNode } from "react";
import {
  COUNCILS,
  DECIDES,
  ENTITLEMENTS,
  EXCLUSIVE_GROUPS,
  LIKELIHOOD,
  VALUE_BASIS,
  entitlementName,
  referral,
} from "@/lib/copy";
import { formatPence, formatRange, pounds, toldUs } from "@/lib/facts";
import { useStore } from "@/lib/store";
import type { Action, Assessment, Badge, Envelope, Source } from "@/lib/types";
import { Icon, Logo } from "./Icon";
import { BadgeTag, councilTaxSummary, EligibilityChip, planTitle, ROUTE, totalLabel, totalNote } from "./PlanView";
import p from "./plan.module.css";
import s from "./PlanPrint.module.css";

// The plan as an A4 document, printed by "Save as PDF" (the browser's print dialog). Three
// parts that flow onto as many pages as the plan needs (cards never split): the plan, each step
// in detail, how we worked it out. Everything comes from the result already in memory; nothing is fetched.

const ROLE = { decision_data: "Rules data", calculation_provider: "Calculation", freshness_only: "Freshness check" } as const;

/** Printed URLs drop the scheme so they read and retype cleanly. */
const printUrl = (url: string) => url.replace(/^https?:\/\//, "").replace(/\/$/, "");
const money = (pence: number) => formatPence(pence, true);
const checked = (iso: string | null) =>
  iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "not available";

function PageHead({ created, sample }: { created: string; sample: boolean }) {
  return (
    <div className={s.head}>
      <span className={s.brand}>
        <Logo />
        Unclaimed
      </span>
      <span className={s.meta}>
        {sample && <span className={s.sampleTag}>Sample data</span>}
        Your support plan · Created {created}
      </span>
    </div>
  );
}

function Bullets({ title, items, empty = "None noted." }: { title: string; items: string[]; empty?: string }) {
  return (
    <div className={s.list}>
      <p className={s.label}>{title}</p>
      {items.length ? (
        <ul className={s.bullets}>
          {items.map((item, i) => (
            // Index keys: a static list, and the API can repeat a line (two steps' shared assumption).
            <li key={i}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className={s.none}>{empty}</p>
      )}
    </div>
  );
}

function Value({ action }: { action: Action }) {
  const value = formatRange(action.value);
  return value ? (
    <>
      <p className={s.amount}>{value}</p>
      <p className={s.unit}>in the first year · {VALUE_BASIS[action.value.value_basis]}</p>
    </>
  ) : (
    <p className={s.unit}>Not enough verified information to estimate</p>
  );
}

function StepCard({ action, actions, name, adviceUrl, adjusted }: { action: Action; actions: Action[]; name: (id: string) => string; adviceUrl?: string; adjusted?: string }) {
  const id = action.entitlement_id;
  const { lower, upper } = action.effort_minutes_range;
  const after = action.prerequisite_ids.map((pre) => actions.find((a) => a.entitlement_id === pre));
  const link: ReactNode = action.apply_url ? (
    <>Apply on {printUrl(action.apply_url)}</>
  ) : adviceUrl ? (
    <>
      No checked link yet. {referral(adviceUrl).name} can help: {printUrl(adviceUrl)}
    </>
  ) : (
    "No checked link yet."
  );

  return (
    <li className={s.step}>
      <span className={s.rank}>{action.rank}</span>
      <div>
        <h3 className={s.stepName}>{name(id)}</h3>
        <div className={s.chips}>
          <EligibilityChip eligibility={action.eligibility} />
          {after.map(
            (step, i) =>
              step && (
                <span key={i} className={s.depends}>
                  <Icon name="lock" size={12} stroke={2.4} />
                  Depends on step {step.rank}
                </span>
              ),
          )}
        </div>
      </div>
      <div className={s.value}>
        <Value action={action} />
        <p className={s.unit}>
          Likelihood: <strong>{LIKELIHOOD[action.likelihood]}</strong>
        </p>
      </div>
      {ENTITLEMENTS[id] && <p className={`${s.wide} ${s.blurb}`}>{ENTITLEMENTS[id].blurb}.</p>}
      <ul className={`${s.wide} ${s.facts}`}>
        <li>
          <Icon name="clock" size={14} />
          About {lower}–{upper} minutes to apply
        </li>
        <li>
          <Icon name="hourglass" size={14} />
          {action.waiting_time_note}
        </li>
        <li>{DECIDES[id] ?? "The awarding body decides."}</li>
      </ul>
      {adjusted && (
        <p className={`${s.wide} ${s.adjusted}`}>
          <strong>Adjusted estimate.</strong> {adjusted}
        </p>
      )}
      <div className={s.apply}>
        <p>
          <strong>How to apply:</strong>{" "}
          {action.prerequisite_ids.length > 0 && <>Once you&apos;re awarded {action.prerequisite_ids.map(name).join(" and ")}. </>}
          {link}
        </p>
        <span className={s.tick}>Applied on</span>
      </div>
    </li>
  );
}

function StepDetail({ action, actions, name, sources }: { action: Action; actions: Action[]; name: (id: string) => string; sources: Record<string, Source> }) {
  const id = action.entitlement_id;
  const badges = [...new Set(action.source_ids.map((sid) => sources[sid]?.badge).filter(Boolean))] as Badge[];
  const value = formatRange(action.value);
  return (
    <section className={s.detail}>
      <div className={s.detailHead}>
        <h2>
          <span className={s.rankSm}>{action.rank}</span>
          {name(id)}
        </h2>
        <p>{value ? <><strong>{value}</strong> in the first year</> : "Not enough verified information to estimate"}</p>
      </div>
      {action.prerequisite_ids.map((pre) => {
        const step = actions.find((a) => a.entitlement_id === pre);
        return (
          <p key={pre} className={s.dependency}>
            <Icon name="lock" size={16} />
            <span>
              <strong>Depends on {step ? `step ${step.rank}` : name(pre)}.</strong> Apply once you&apos;re awarded {name(pre)}.
              Applying isn&apos;t the same as being awarded.
            </span>
          </p>
        );
      })}
      {action.exclusive_group && (
        <p className={s.swap}>
          <Icon name="swap" size={16} />
          <span>{EXCLUSIVE_GROUPS[action.exclusive_group] ?? "Only one option in this group can apply."}</span>
        </p>
      )}
      <div className={s.cols}>
        <Bullets title="We assumed" items={action.assumptions} empty="Nothing beyond your answers." />
        <Bullets title="Ongoing duties" items={action.ongoing_obligations} />
        <Bullets title="Risks" items={action.risks} />
      </div>
      <p className={s.provenance}>
        {badges.map((b) => (
          <BadgeTag key={b} badge={b} />
        ))}
        {DECIDES[id] ?? "The awarding body decides."}
      </p>
    </section>
  );
}

export function PlanPrint({ result }: { result: Envelope<Assessment> }) {
  const { sample, facts, catalogue } = useStore();
  const data = result.data!;
  const name = (id: string) => entitlementName(id, catalogue);
  const sources = Object.fromEntries([...result.provenance, ...data.sources].map((src) => [src.id, src]));
  const actions = [...data.actions].sort((a, b) => a.rank - b.rank);
  const n = actions.length;
  const partial = result.errors.length > 0;
  const headline = formatRange(data.headline);
  const created = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const liability = data.council_tax_liability;
  const ctax = councilTaxSummary(liability);
  const reliefStep = actions.find((a) => a.entitlement_id === "council-tax-relief")?.rank;
  const reasons = data.reconciliations.filter((r) => !actions.some((a) => a.entitlement_id === r.entitlement_id));

  return (
    <div className={`print-only ${s.doc}`}>
      <section className={s.part}>
        <PageHead created={created} sample={sample !== null} />
        <div className={s.intro}>
          <h1 className={s.title}>{planTitle(n, partial)}</h1>
          <p className={s.lede}>From your answers{facts.council === "GLASGOW_CITY" ? ", for a household in Glasgow City" : ""}.</p>
        </div>

        <p className="notice notice-info">
          <Icon name="info" size={20} />
          <strong>{data.estimate_notice}</strong>
        </p>

        {partial && (
          <p className="notice notice-caution">
            <Icon name="warning" size={20} />
            <span>
              <strong>Some results are missing.</strong>{" "}
              {data.omitted_entitlement_ids.length
                ? `We couldn't check ${new Intl.ListFormat("en-GB").format(data.omitted_entitlement_ids.map(name))}, so they aren't in this plan.`
                : "Part of our service didn't respond."}{" "}
              What&apos;s here still stands.
            </span>
          </p>
        )}

        <div className={s.hero} data-single={ctax ? undefined : true}>
          <div className={s.heroMain}>
            <p className={s.muted}>{totalLabel(n, partial)}</p>
            {headline ? (
              <p className={s.figure}>
                {headline} <span>a year</span>
              </p>
            ) : (
              <p className={s.unknown}>Not enough verified information to estimate</p>
            )}
            <p className={s.small}>{totalNote(n, "steps")}</p>
          </div>
          {ctax && (
            <div className={s.heroSide}>
              <p className={s.sideTitle}>Your council tax</p>
              {ctax.pay === null ? (
                <p className={s.sideFigure}>Not checked</p>
              ) : (
                <>
                  <p className={s.sideFigure}>
                    {money(ctax.pay)} <span>a year</span>
                  </p>
                  {ctax.paid !== null && (
                    <div className={s.bar} aria-hidden="true">
                      <span style={{ width: `${ctax.paid}%` }} />
                    </div>
                  )}
                </>
              )}
              <p className={s.small}>
                {ctax.pay !== null && ctax.pay < ctax.baseline
                  ? `Down from ${money(ctax.baseline)}${ctax.relief && reliefStep ? ` once you claim step ${reliefStep}` : ctax.ctr ? " if you're awarded Council Tax Reduction" : ""}.`
                  : `Your bill is ${money(ctax.baseline)} a year.`}
                {ctax.pay !== null && ctax.ctr === null && liability.route !== "exempt" && " Or less, after any reduction."}
              </p>
            </div>
          )}
        </div>

        {n > 0 && (
          <>
            <div className={s.sectionHead}>
              <h2 className={s.h2}>{n === 1 ? "Do this" : "Do these in order"}</h2>
              <p className={s.muted}>Tick each one off once you&apos;ve applied.</p>
            </div>
            <ol className={s.steps}>
              {actions.map((a) => (
                <StepCard
                  key={a.entitlement_id}
                  action={a}
                  actions={actions}
                  name={name}
                  adviceUrl={data.referral_urls[0]}
                  adjusted={data.reconciliations.find((r) => r.entitlement_id === a.entitlement_id)?.reason}
                />
              ))}
            </ol>
          </>
        )}
      </section>

      {(n > 0 || ctax) && (
        <section className={s.part}>
          {n > 0 && (
            <div className={s.intro}>
              <h2 className={s.titleSm}>Each step in detail</h2>
              <p className={s.lede}>What we assumed, what you&apos;ll keep doing once awarded, and what could go wrong.</p>
            </div>
          )}
          {actions.map((a) => (
            <StepDetail key={a.entitlement_id} action={a} actions={actions} name={name} sources={sources} />
          ))}
          {ctax && (
            <div className={`${s.section} ${s.keep}`}>
              <div className={s.ctaxHead}>
                <h2 className={s.h2sm}>Your council tax</h2>
                <span className={`tag ${p.tagBlue}`}>{ROUTE[liability.route]}</span>
              </div>
              <table className={s.table}>
                <thead>
                  <tr>
                    <th scope="col">Item</th>
                    <th scope="col">A year</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>
                      Yearly bill <span>· without water and sewerage</span>
                    </td>
                    <td>{money(ctax.baseline)}</td>
                  </tr>
                  {ctax.relief !== null && ctax.relief > 0 && (
                    <tr>
                      <td>
                        {liability.route === "exempt" ? "Exemption" : liability.route === "single_person_discount" ? "Single person discount" : "Discount"}{" "}
                        <span>· {reliefStep ? `once you claim step ${reliefStep}` : "already applied"}</span>
                      </td>
                      <td>−{money(ctax.relief)}</td>
                    </tr>
                  )}
                  {liability.route !== "exempt" && (
                    <tr>
                      <td>
                        Council Tax Reduction{" "}
                        <span>
                          · {ctax.ctr === null ? "we couldn't check this" : ctax.ctr === 0 ? "not expected from your answers" : "if you're awarded it"}
                        </span>
                      </td>
                      <td>{ctax.ctr === null ? "Not checked" : ctax.ctr === 0 ? money(0) : `−${money(ctax.ctr)}`}</td>
                    </tr>
                  )}
                </tbody>
                <tfoot>
                  <tr>
                    <th scope="row">You&apos;d pay</th>
                    <td>{ctax.pay === null ? "Not checked" : money(ctax.pay)}</td>
                  </tr>
                </tfoot>
              </table>
              <p className={s.muted}>Discounts and reductions never add up to more than your bill.</p>
            </div>
          )}
        </section>
      )}

      <section className={s.part}>
        <div className={s.intro}>
          <h2 className={s.titleSm}>How we worked it out</h2>
          <p className={s.lede}>From your answers and the sources below. Anything we couldn&apos;t check is marked, never guessed.</p>
        </div>

        <div className={s.section}>
          <h2 className={s.h2sm}>What you told us</h2>
          <dl className={s.answers}>
            {[["Council area", COUNCILS[facts.council]], ...toldUs(facts), ["Council tax bill", pounds(facts.council_tax_annual_pence)]].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </div>

        {n > 0 && (
          <div className={s.section}>
            <h2 className={s.h2sm}>How we ordered your steps</h2>
            <p className={s.body}>
              We put what&apos;s worth most over the next 12 months first, and anything another step depends on before it. Time to apply only
              breaks ties.
            </p>
            {!data.ranking.calibrated && (
              <p className="notice notice-caution">
                <Icon name="warning" size={18} />
                <span>This order isn&apos;t checked against real award rates yet, so treat close values as a tie.</span>
              </p>
            )}
            <Bullets title="We assumed" items={data.ranking.assumptions} />
            <p className={s.small}>
              <strong>What could change the order:</strong> {data.ranking.sensitivity_note}
            </p>
          </div>
        )}

        {reasons.length > 0 && (
          <div className={s.section}>
            <h2 className={s.h2sm}>Why some support isn&apos;t here</h2>
            <ul className={s.bullets}>
              {reasons.map((r) => (
                <li key={r.entitlement_id}>
                  <strong>{name(r.entitlement_id)}.</strong> {r.reason}
                </li>
              ))}
            </ul>
          </div>
        )}

        {data.omitted_entitlement_ids.length > 0 && (
          <div className={s.section}>
            <h2 className={s.h2sm}>Not included yet</h2>
            <p className={s.small}>
              We couldn&apos;t check {new Intl.ListFormat("en-GB").format(data.omitted_entitlement_ids.map(name))}. Not checked doesn&apos;t mean you
              can&apos;t get {data.omitted_entitlement_ids.length === 1 ? "it" : "them"}.
            </p>
          </div>
        )}

        {data.financial_information.length > 0 && (
          <div className={s.section}>
            <div className={s.intro}>
              <h2 className={s.h2sm}>Other things to know</h2>
              <p className={s.muted}>Not ranked and not in your total.</p>
            </div>
            {data.financial_information.map((f) => (
              <div key={f.id} className={s.box}>
                <strong>{name(f.id)}</strong>
                <p>{f.information}</p>
                <p>
                  <strong>Your own money goes in.</strong> {f.required_contribution_note}
                </p>
                {f.risks.length > 0 && <Bullets title="Risks" items={f.risks} />}
              </div>
            ))}
          </div>
        )}

        <div className={s.split}>
          <div className={s.section}>
            <h2 className={s.h2sm}>Sources</h2>
            {Object.values(sources).map((src) => (
              <div key={src.id} className={s.box}>
                <div className={s.boxHead}>
                  <strong>{src.role ? ROLE[src.role] : "Source"}</strong>
                  <BadgeTag badge={src.badge} />
                </div>
                <span className={s.url}>{printUrl(src.url)}</span>
                <span>Last checked: {checked(src.last_checked_at)}</span>
              </div>
            ))}
          </div>
          {data.referral_urls.length > 0 && (
            <div className={s.section}>
              <h2 className={s.h2sm}>Get free advice</h2>
              {data.referral_urls.map((url) => (
                <div key={url} className={s.box}>
                  <strong>{referral(url).name}</strong>
                  <span>{referral(url).note}</span>
                  <span className={s.url}>{printUrl(url)}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <p className={s.about}>
          Made by Unclaimed on {created} from the answers you gave. Unclaimed doesn&apos;t submit claims for you. This document holds no name, address
          or postcode. Rules: {data.rule_pack_version} · Model: {data.model_version ?? "not available"} · Engine: {result.engine_version ?? "not available"}{" "}
          · Snapshot: {result.snapshot_id ?? "not available"}
        </p>
      </section>
    </div>
  );
}
