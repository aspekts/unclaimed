"use client";

import { useRouter } from "next/navigation";
import { FormStep } from "@/components/Form";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useKeepDocumentTitle } from "@/lib/useKeepDocumentTitle";
import { useStore } from "@/lib/store";

export default function SupportStep() {
  const { draft, updateDraft } = useStore();
  const router = useRouter();
  useDocumentTitle("Do you already get any of these?", false);
  useKeepDocumentTitle("Do you already get any of these?", false);

  const toggle = (id: string, on: boolean) =>
    updateDraft((d) => ({ ...d, claimed: on ? [...d.claimed, id] : d.claimed.filter((x) => x !== id) }));

  return (
    <FormStep
      eyebrow={stepProgress(4)}
      title="Do you already get any of these?"
      lede="We'll leave out anything you already get, so we don't suggest it twice. Tick all that apply."
      back="/check/money"
      submitLabel={draft.claimed.length ? "Continue" : "I don’t get any of these"}
      onSubmit={() => router.push("/check/questions")}
    >
      <fieldset className={s.checklist}>
        <legend className="sr-only">Support you already get</legend>
        {Object.entries(ENTITLEMENTS).map(([id, e]) => (
          <label key={id}>
            <input
              id={id === Object.keys(ENTITLEMENTS)[0] ? "claimed" : undefined}
              type="checkbox"
              name="claimed"
              value={id}
              checked={draft.claimed.includes(id)}
              onChange={(ev) => toggle(id, ev.target.checked)}
            />
            <span>
              <strong>{e.claimLabel ?? e.name}</strong>
              {e.claimHint && <span className={s.hint}>{e.claimHint}</span>}
            </span>
          </label>
        ))}
      </fieldset>
    </FormStep>
  );
}
