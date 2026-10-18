"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useStore } from "@/lib/store";
import { CloseButton, Dialog } from "./Dialog";
import { Icon } from "./Icon";
import s from "./shell.module.css";

// S12 "Start again?" — used by every header so answers are never cleared by one click.
export function StartAgain() {
  const [open, setOpen] = useState(false);
  const { reset } = useStore();
  const router = useRouter();

  return (
    <>
      <button type="button" className={`btn btn-utility ${s.startAgain}`} onClick={() => setOpen(true)}>
        <Icon name="refresh" size={18} stroke={2.2} className={s.startAgainIcon} />
        Start again
      </button>
      <Dialog open={open} onClose={() => setOpen(false)} variant="modal" role="alertdialog" labelledBy="reset-title" width={520}>
        <div className={s.modalBody}>
          <div className={s.modalHead}>
            <div>
              <h2 id="reset-title" className={s.modalTitle}>
                Start again?
              </h2>
              <p className={s.muted}>This clears everything from this page. You can&apos;t undo it.</p>
            </div>
            <CloseButton onClick={() => setOpen(false)} />
          </div>
          {/* Neutral, not red: red means a validation error only (Meaning-Only Hue Rule). */}
          <div className={s.clearBox}>
            <Icon name="info" size={20} />
            <div>
              <p>
                <strong>This will clear:</strong>
              </p>
              <ul>
                <li>Your answers about your household, home and money</li>
                <li>Your plan and its estimates</li>
              </ul>
            </div>
          </div>
          <div className={s.modalActions}>
            {/* The safe choice takes focus first. */}
            <button type="button" className="btn btn-lg btn-secondary" data-autofocus onClick={() => setOpen(false)}>
              Keep my answers
            </button>
            <button
              type="button"
              className="btn btn-lg btn-primary"
              onClick={() => {
                setOpen(false);
                reset();
                router.push("/");
              }}
            >
              <Icon name="refresh" size={18} stroke={2.2} />
              Clear and start again
            </button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
