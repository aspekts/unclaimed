"use client";

import { useRouter } from "next/navigation";
import { FormStep, FieldErrorText } from "@/components/Form";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useStepErrors } from "@/lib/useStepErrors";
import { validateDraft } from "@/lib/facts";
import { useStore } from "@/lib/store";

export default function SupportStep() {
  const { draft, updateDraft, commitDraft } = useStore();
  const [errors, setErrors] = useStepErrors("support");
  const router = useRouter();
  useDocumentTitle("Do you already get any of these?", errors.length > 0);

  const toggle = (id: string, on: boolean) => {
    setErrors([]);
    updateDraft((d) => ({ ...d, claimed: on ? [...d.claimed, id] : d.claimed.filter((x) => x !== id) }));
  };

  return (
    <FormStep
      mascot="support"
      say={
        <>
          <strong>Not sure if you get one?</strong> Leave it unticked. At worst, we&apos;ll suggest something you
          already get.
        </>
      }
      eyebrow={stepProgress(4)}
      title="Do you already get any of these?"
      lede="We'll leave out anything you already get, so we don't suggest it twice. Tick all that apply."
      errors={errors}
      back="/check/money"
      submitLabel={draft.claimed.length ? "Continue" : "I don’t get any of these"}
      onSubmit={() => {
        if (validateDraft(draft).length) {
          router.push("/check/review");
          return;
        }
        commitDraft();
        router.push("/check/questions");
      }}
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
              aria-invalid={errors.length ? true : undefined}
              aria-describedby={errors.length ? "claimed-error" : undefined}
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
      <FieldErrorText id="claimed-error" message={errors[0]?.message} />
    </FormStep>
  );
}
