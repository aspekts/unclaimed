"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { CloseButton, Dialog } from "@/components/Dialog";
import { Icon } from "@/components/Icon";
import s from "@/components/plan.module.css";
import shell from "@/components/shell.module.css";
import { sourcesHealth } from "@/lib/api";
import { sourceTitle } from "@/lib/copy";
import type { SourceHealth } from "@/lib/types";

const STATUS = {
  available: { label: "Available", chip: "chip-blue", icon: "check" },
  stale: { label: "Out of date", chip: "chip-caution", icon: "warning" },
  unavailable: { label: "Unavailable", chip: "chip-caution", icon: "warning" },
  unknown: { label: "Not known", chip: "chip-neutral", icon: "info" },
} as const;

const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "Not available";

// S11: public service status only. Never personal eligibility.
export default function Sources() {
  const router = useRouter();
  const [health, setHealth] = useState<SourceHealth | "loading" | "unavailable">("loading");
  const close = () => router.push("/plan", { scroll: false });

  useEffect(() => {
    sourcesHealth().then((r) => setHealth((!r.network && r.envelope.data) || "unavailable"));
  }, []);

  const rows = typeof health === "object" ? health.sources : [];
  const available = rows.filter((r) => r.status === "available").length;

  return (
    <Dialog open onClose={close} variant="modal" labelledBy="sources-title" width={820} returnFocus={() => document.getElementById("sources-link")}>
      <div className={shell.modalBody}>
        <div className={shell.modalHead}>
          <div>
            <h2 id="sources-title" className={shell.modalTitle}>
              Source status
            </h2>
            <p className={shell.muted}>Whether the services behind your plan are working right now.</p>
          </div>
          <CloseButton onClick={close} />
        </div>

        {health === "loading" && <p aria-live="polite">Checking our sources…</p>}
        {health === "unavailable" && (
          <p role="alert" className="notice notice-caution">
            <Icon name="warning" size={20} />
            <span>
              <strong>We can&apos;t check our sources right now.</strong> This doesn&apos;t change your plan.
            </span>
          </p>
        )}
        {typeof health === "object" && (
          <>
            <div className={s.summaryStrip}>
              <strong>
                {available} of {rows.length} sources are available
              </strong>
              {rows.some((r) => r.status === "stale" || r.status === "unavailable") ? (
                <span className={s.muted}>Support that depends on a source we couldn&apos;t use is listed in your plan as not included.</span>
              ) : (
                available < rows.length && <span className={s.muted}>Some sources haven&apos;t reported a status check yet.</span>
              )}
            </div>
            <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Source status table">
              <table className={s.table}>
                <caption className="sr-only">Status of each source</caption>
                <thead>
                  <tr>
                    <th scope="col">Source</th>
                    <th scope="col">Status</th>
                    <th scope="col">Last checked</th>
                    <th scope="col">Version</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const st = STATUS[r.status];
                    return (
                      <tr key={r.source_id}>
                        <th scope="row">
                          {sourceTitle(r.source_id)}
                          {sourceTitle(r.source_id) !== r.source_id && <span className={s.sourceId}>{r.source_id}</span>}
                        </th>
                        <td>
                          <span className={`chip ${st.chip}`}>
                            <Icon name={st.icon} size={14} stroke={2.4} />
                            {st.label}
                          </span>
                        </td>
                        <td>{when(r.checked_at)}</td>
                        <td>{r.version ?? "Not available"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            {/* Same rows, stacked, for narrow screens (the table is hidden there). */}
            <ul className={s.sourceRows} aria-label="Status of each source">
              {rows.map((r) => {
                const st = STATUS[r.status];
                return (
                  <li key={r.source_id}>
                    <strong>
                      {sourceTitle(r.source_id)}
                      {sourceTitle(r.source_id) !== r.source_id && <span className={s.sourceId}>{r.source_id}</span>}
                    </strong>
                    <span>
                      <span className={`chip ${st.chip}`}>
                        <Icon name={st.icon} size={14} stroke={2.4} />
                        {st.label}
                      </span>
                    </span>
                    <dl>
                      <dt>Last checked</dt>
                      <dd>{when(r.checked_at)}</dd>
                      <dt>Version</dt>
                      <dd>{r.version ?? "Not available"}</dd>
                    </dl>
                  </li>
                );
              })}
            </ul>
          </>
        )}

        <p className={s.infoLine}>
          <Icon name="info" size={16} />
          This is service status, not your eligibility. A working source doesn&apos;t mean an estimate is right.
        </p>
        <div className={shell.modalActions}>
          <button type="button" className="btn btn-primary btn-lg" onClick={close} style={{ flex: "0 1 auto" }}>
            Close
          </button>
        </div>
      </div>
    </Dialog>
  );
}
