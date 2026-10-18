"use client";

import { useRouter } from "next/navigation";
import { errorFor, FieldErrorText, FormStep, NotSure } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { matchCouncil, SCOTTISH_COUNCILS, validateCouncil } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useStepErrors } from "@/lib/useStepErrors";
import { useStore } from "@/lib/store";

export default function CouncilStep() {
  const { draft, updateDraft, commitDraft } = useStore();
  const [errors, setErrors] = useStepErrors("council");
  const router = useRouter();
  useDocumentTitle("Which council area do you live in?", errors.length > 0);
  const error = errorFor(errors, "council");
  const match = matchCouncil(draft.council);

  return (
    <FormStep
      eyebrow={stepProgress(1)}
      title="Which council area do you live in?"
      lede="We use this to pick the Scottish and local rules that apply to you. We never ask for your address."
      errors={errors}
      back="/"
      onSubmit={() => {
        const found = validateCouncil(draft);
        setErrors(found);
        if (found.length) return;
        if (match && match !== draft.council) updateDraft((d) => ({ ...d, council: match }));
        commitDraft();
        router.push("/check/household");
      }}
    >
      <div className={s.field}>
        <label htmlFor="council" className={s.label}>
          Council area
        </label>
        <p id="council-hint" className={s.help}>
          Start typing, then pick from the list. It&apos;s on your council tax bill.
        </p>
        <div className={s.row}>
          {/* Native combobox: the datalist filters as you type and keeps keyboard/screen-reader support. */}
          <input
            id="council"
            className={`${s.text} ${s.wide}`}
            list="council-list"
            autoComplete="off"
            value={draft.councilUnknown ? "" : draft.council}
            disabled={draft.councilUnknown}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? "council-hint council-error" : "council-hint"}
            onChange={(e) => { setErrors([]); updateDraft((d) => ({ ...d, council: e.target.value })); }}
          />
          <datalist id="council-list">
            {SCOTTISH_COUNCILS.map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
          <NotSure
            id="council-unknown"
            checked={draft.councilUnknown}
            onChange={(councilUnknown) => { setErrors([]); updateDraft((d) => ({ ...d, councilUnknown })); }}
          />
        </div>
        <FieldErrorText id="council-error" message={error} />
      </div>
      {match === "Glasgow City" && !draft.councilUnknown ? (
        <div role="status" className="notice notice-info">
          <Icon name="info" size={22} />
          <p>
            <strong>Fully covered.</strong> We&apos;ll check UK, Scottish and Glasgow City support.
          </p>
        </div>
      ) : (
        (match || draft.councilUnknown) && (
          <div role="status" className="notice notice-info">
            <Icon name="info" size={22} />
            <p>
              <strong>Some support won&apos;t be checked.</strong> Council Tax Reduction and council tax discounts
              depend on local rules we only cover for Glasgow City. Your plan will list them as not checked.
            </p>
          </div>
        )
      )}
    </FormStep>
  );
}
