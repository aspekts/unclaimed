"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { CloseButton, Dialog } from "@/components/Dialog";
import shell from "@/components/shell.module.css";
import { entitlements, sourcesHealth, type Result } from "@/lib/api";
import { sourceTitle } from "@/lib/copy";
import { useStore } from "@/lib/store";
import type { Catalogue, SourceHealth } from "@/lib/types";
import { ATTRIBUTION, BADGES, POSTCODE_ATTRIBUTION, PURPOSE, sourceRows } from "./evidence";
import s from "./sources.module.css";

const STATUS = { available: "Available", stale: "Out of date", unavailable: "Unavailable", unknown: "Not known" };
const ROLE = { calculation_provider: "Calculation provider", decision_data: "Decision data", freshness_only: "Freshness check only — not a legal effective date" };
const when = (iso: string | null | undefined) => iso ? new Date(iso).toLocaleString("en-GB", { timeZone: "Europe/London", day: "numeric", month: "short", year: "numeric", ...(iso.includes("T") ? { hour: "2-digit", minute: "2-digit" } : {}) }) : "Not supplied";

export default function Sources() {
  const router = useRouter();
  const { result, catalogue: names } = useStore();
  const [health, setHealth] = useState<Result<SourceHealth> | null>(null);
  const [catalogue, setCatalogue] = useState<Result<Catalogue> | null>(null);
  const close = () => router.push("/plan", { scroll: false });
  useEffect(() => {
    let active = true;
    sourcesHealth().then((r) => { if (active) setHealth(r); });
    entitlements().then((r) => { if (active) setCatalogue(r); });
    return () => { active = false; };
  }, []);
  const healthEnvelope = health && !health.network ? health.envelope : null;
  const catalogueEnvelope = catalogue && !catalogue.network ? catalogue.envelope : null;
  const rows = sourceRows([
    ...(result?.data?.sources ?? []), ...(result?.provenance ?? []),
    ...(healthEnvelope?.provenance ?? []), ...(catalogueEnvelope?.data?.sources ?? []), ...(catalogueEnvelope?.provenance ?? []),
  ], healthEnvelope?.data?.sources ?? []);
  const reports = [["Your assessment", result], ["Source status", healthEnvelope], ["Entitlement catalogue", catalogueEnvelope]] as const;
  return (
    <Dialog open onClose={close} variant="modal" labelledBy="sources-title" width={820} returnFocus={() => document.getElementById("sources-link")}>
      <div className={shell.modalBody}>
        <div className={shell.modalHead}>
          <div><h2 id="sources-title" className={shell.modalTitle}>Sources behind your plan</h2><p className={shell.muted}>Evidence used for your estimate, alongside the latest service status.</p></div>
          <CloseButton onClick={close} />
        </div>
        <p className={s.notice}>Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.</p>
        {!result && <p>No assessment is held in this session. These are the sources reported by the public services.</p>}
        {!health && <p role="status">Checking our sources…</p>}
        {health && !healthEnvelope?.data && <p role="alert">We can&apos;t check source status right now. Assessment evidence is still shown below; current availability is unknown.{!health.network && health.status === 429 && (health.retryAfterSeconds === undefined ? " The service has not supplied a wait time." : ` Try again after ${health.retryAfterSeconds} seconds.`)}</p>}
        {catalogue && !catalogueEnvelope?.data && <p>Catalogue evidence could not be loaded. Sources reported by the assessment and health check are still shown.</p>}
        {reports.some(([, envelope]) => envelope && (envelope.degraded || envelope.errors.length)) && <div className={s.caution}>
          <strong>Some checks have limitations</strong>
          <ul>{reports.map(([label, envelope]) => envelope && (envelope.degraded || envelope.errors.length > 0) && <li key={label}>
            {label}: {envelope.degraded ? "degraded" : "reported problems"}.
            {envelope.errors.length ? <ul>{envelope.errors.map((error, i) => <li key={i}>{error.message} <span className={s.muted}>({error.code})</span>{error.details.length > 0 && <ul>{error.details.map((detail, j) => <li key={j}>{detail.message}</li>)}</ul>}</li>)}</ul> : " No reason was supplied."}
          </li>)}</ul>
        </div>}
        <ul className={s.sources} aria-label="Sources and evidence">
          {rows.map((row) => {
            const usedBy = [...(result?.data?.actions ?? []), ...(result?.data?.financial_information ?? []), ...(catalogueEnvelope?.data?.entitlements ?? [])].filter((item) => item.source_ids.includes(row.id));
            return <li key={row.id} className={s.source}>
              <h3>{sourceTitle(row.id)}</h3>
              <p className={s.id}>{row.id}</p>
              <p><strong>Used for:</strong> {Array.from(new Set(usedBy.map((item) => "name" in item ? item.name : "entitlement_id" in item ? names[item.entitlement_id] ?? item.entitlement_id : names[item.id] ?? item.id))).join(", ") || PURPOSE[row.id] || "Purpose not supplied"}</p>
              {row.health.length ? row.health.map((observation, i) => <dl key={i} className={s.facts}>
                <dt>Service status</dt><dd>{STATUS[observation.status]}</dd>
                <dt>Status checked</dt><dd>{when(observation.checked_at)}</dd>
                <dt>Version</dt><dd>{observation.version ?? "Not supplied"}</dd>
              </dl>) : <p>Service status: not reported</p>}
              {row.evidence.map((source, i) => <div key={i} className={s.evidence}>
                <p>{BADGES[source.badge]}</p>
                <p>{source.verification === "verified" ? "Verified evidence" : "Unverified — check before relying on this evidence"}</p>
                <dl className={s.facts}>
                  <dt>Role</dt><dd>{source.role ? ROLE[source.role] : "Not supplied"}</dd>
                  <dt>Evidence checked</dt><dd>{when(source.last_checked_at)}</dd>
                  <dt>Effective from</dt><dd>{when(source.effective_from)}</dd>
                  <dt>Effective to</dt><dd>{when(source.effective_to)}</dd>
                  <dt>Licence reported</dt><dd>{source.licence ?? "Not supplied"}</dd>
                </dl>
                {/^https?:\/\//i.test(source.url) ? <a href={source.url}>Read source<span className="sr-only">: {row.id} (opens another website)</span></a> : <p>Source reference: {source.url}</p>}
              </div>)}
              {row.id === "gov-scot-council-tax-by-band-2026-27" && <p>The Scottish Government, Council Tax by band 2026-27. Contains public sector information licensed under the Open Government Licence v3.0.</p>}
              {!row.evidence.length && <p>Evidence URL, verification, licence and effective dates were not supplied for this status entry.</p>}
              {row.id.startsWith("ofcom-") && <p>Social tariff information © Ofcom copyright, from Ofcom&apos;s social tariffs page. Ofcom material is not covered by OGL.</p>}
              {row.id === "postcodes-io" && <p>{POSTCODE_ATTRIBUTION} Lookup software: postcodes.io (MIT).</p>}
              {row.id === "policyengine" && <p>Estimates use PolicyEngine UK (AGPL-3.0).</p>}
            </li>;
          })}
        </ul>
        <p className={s.muted}>A working source does not establish eligibility or verify an estimate. Retrieved dates and per-source failure reasons are not supplied by this API.</p>
        <p className={s.attribution}>{ATTRIBUTION}</p>
        {rows.some((row) => row.id === "postcodes-io") && <p className={s.attribution}>{POSTCODE_ATTRIBUTION}</p>}
        <div className={shell.modalActions}><button type="button" className="btn btn-primary btn-lg" onClick={close}>Close</button></div>
      </div>
    </Dialog>
  );
}
