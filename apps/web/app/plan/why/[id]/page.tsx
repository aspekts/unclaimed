"use client";

import { useParams, useRouter } from "next/navigation";
import { CloseButton, Dialog } from "@/components/Dialog";
import { SAMPLE_NAME, SampleTag } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { EligibilityChip, PERIOD, SourceTag, whyLinkId } from "@/components/PlanView";
import s from "@/components/plan.module.css";
import { actionName, adviserCta, host, referralsFor, sourceTitle } from "@/lib/copy";
import { formatRange } from "@/lib/facts";
import { relevantFacts } from "@/lib/plan-facts";
import { useRules } from "@/lib/plan-rules";
import { useStore } from "@/lib/store";

const date = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "not available");

// S10: evidence for one action. Conditions are the rule's template, not a pass/fail
// verdict for this household (contract Q3: no evaluated predicate trace exists).
export default function Why() {
  const { id } = useParams<{ id: string }>();
  const { result, facts, catalogue, sample } = useStore();
  const router = useRouter();
  const data = result?.data;
  const action = data?.actions.find((a) => a.entitlement_id === id);
  const rules = useRules(action?.rule_ids ?? []);

  if (!data || !action) return null;
  const close = () => router.push("/plan", { scroll: false });
  const route = data.council_tax_liability.route;
  const name = actionName(id, catalogue, route);
  const sources = Object.fromEntries([...result!.provenance, ...data.sources].map((src) => [src.id, src]));
  const loaded = action.rule_ids.map((r) => rules[r]).filter(Boolean);
  const value = formatRange(action.value);
  const adviceUrl = referralsFor(data.referral_urls, facts)[0];

  return (
    <Dialog open onClose={close} variant="drawer" labelledBy="why-title" returnFocus={() => document.getElementById(whyLinkId(id))}>
      <div className={s.drawerInner}>
        <div className={s.drawerHead}>
          <div>
            <p className={s.eyebrow}>Why this? · Step {action.rank}</p>
            <h2 id="why-title">{name}</h2>
            {sample && (
              <p className={s.drawerSample}>
                <SampleTag />
                <span>{SAMPLE_NAME[sample]}, a made-up household</span>
              </p>
            )}
          </div>
          <CloseButton onClick={close} label="Close and go back to my plan" />
        </div>

        <div className={s.drawerBody}>
          {/* The exact notice comes before any amount, because the drawer covers the plan's own notice. */}
          <section className={s.drawerSection} aria-label="Estimate">
            <p className={`notice notice-info ${s.drawerNotice}`}>
              <Icon name="info" size={20} />
              <strong>{data.estimate_notice}</strong>
            </p>
            <div className={s.drawerSummary}>
              <EligibilityChip eligibility={action.eligibility} />
              {value ? (
                <span>
                  <strong>{value}</strong> {PERIOD}
                </span>
              ) : (
                <span>Not enough verified information to estimate</span>
              )}
            </div>
          </section>

          <section className={s.drawerSection} aria-labelledby="told-title">
            <h3 id="told-title">{sample ? "Sample household" : "What you told us"}</h3>
            <p className={s.small}>
              {sample ? `Made-up answers for ${SAMPLE_NAME[sample]} that matter for this step.` : "Only the answers that matter for this step."}
            </p>
            <dl className={s.facts}>
              {relevantFacts(id, facts).map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section className={s.drawerSection} aria-labelledby="rule-title" aria-busy={loaded.length < action.rule_ids.length}>
            <h3 id="rule-title">The rule&apos;s conditions</h3>
            <p className={s.muted}>These are the conditions in the rule. The awarding body checks whether you meet them.</p>
            {loaded.length < action.rule_ids.length && <p className={s.small}>Loading the rule…</p>}
            {loaded.map((r, i) =>
              r === "unavailable" ? (
                <p key={i} className={s.small}>
                  We couldn&apos;t load this rule right now.
                </p>
              ) : (
                <div key={r.id} className={s.drawerSection} style={{ padding: 0, border: 0 }}>
                  <ol className={s.conditions}>
                    {r.predicates.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ol>
                  {r.explanation_template && <p>{r.explanation_template}</p>}
                </div>
              ),
            )}
          </section>

          <section className={s.drawerSection} aria-labelledby="step-title">
            <h3 id="step-title">Why it&apos;s step {action.rank}</h3>
            <p>
              We put what&apos;s worth most over the next 12 months first, and anything another step depends on before it.
              {action.prerequisite_ids.length > 0 &&
                ` This step depends on ${action.prerequisite_ids.map((p) => actionName(p, catalogue, route)).join(" and ")}.`}
            </p>
            {action.assumptions.length > 0 && (
              <>
                <p className={s.listTitle}>We assumed</p>
                <ul className={s.bullets}>
                  {action.assumptions.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              </>
            )}
          </section>

          <section className={s.drawerSection} aria-labelledby="sources-title">
            <h3 id="sources-title">Sources</h3>
            {action.source_ids.map((sid, i) => {
              const src = sources[sid];
              if (!src) return null;
              return (
                <div key={sid} className={s.sourceCard}>
                  <a href={src.url}>
                    <span>
                      {i + 1}. {sourceTitle(sid)}
                    </span>
                    <Icon name="external" size={14} stroke={2.4} />
                    <span className="sr-only"> (opens another website)</span>
                  </a>
                  {sourceTitle(sid) !== sid && <span className={s.sourceId}>Source ID: {sid}</span>}
                  <span>
                    {host(src.url)}
                    {src.licence ? ` · licence ${src.licence}` : ""}
                  </span>
                  <span className={s.provenance}>
                    <SourceTag src={src} />
                  </span>
                  <span>
                    Last checked: {date(src.last_checked_at)} · In force from: {date(src.effective_from)}
                  </span>
                </div>
              );
            })}
          </section>

          <section className={s.drawerSection} aria-labelledby="version-title">
            <h3 id="version-title" style={{ fontSize: 15, color: "var(--text-strong)" }}>
              Version details
            </h3>
            <dl className={s.versions}>
              {action.rule_ids.map((r) => {
                const loadedRule = rules[r];
                return [
                  <dt key={`${r}-k`}>Rule</dt>,
                  <dd key={`${r}-v`}>
                    {r} · {loadedRule && loadedRule !== "unavailable" ? `version ${loadedRule.version}` : "version not available"}
                  </dd>,
                ];
              })}
              <dt>Rule pack</dt>
              <dd>{data.rule_pack_version}</dd>
              <dt>Model</dt>
              <dd>{data.model_version ?? "not available"}</dd>
              <dt>Engine</dt>
              <dd>{result!.engine_version ?? "not available"}</dd>
              <dt>Snapshot</dt>
              <dd>{result!.snapshot_id ?? "not available"}</dd>
            </dl>
          </section>
        </div>

        <div className={s.drawerFoot}>
          <button type="button" className="btn btn-secondary" onClick={close}>
            Back to my plan
          </button>
          {action.apply_url ? (
            <a href={action.apply_url} className="btn btn-primary">
              Apply on {host(action.apply_url).replace(/^www\./, "")}
              <Icon name="external" size={16} stroke={2.4} />
              <span className="sr-only"> (opens official site)</span>
            </a>
          ) : (
            adviceUrl && (
              <a href={adviceUrl} className="btn btn-primary">
                {adviserCta(id, route)}
                <Icon name="external" size={16} stroke={2.4} />
                <span className="sr-only"> (opens another website)</span>
              </a>
            )
          )}
        </div>
      </div>
    </Dialog>
  );
}
