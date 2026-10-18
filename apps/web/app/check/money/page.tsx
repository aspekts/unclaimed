"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { errorFor, FieldErrorText, FormStep, AnnualEquivalent, MoneyInput, NotSure, PeriodChoice } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { PERIODS, validateMoney, type Draft, type FieldError } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useKeepDocumentTitle } from "@/lib/useKeepDocumentTitle";
import { useStore } from "@/lib/store";

export default function MoneyStep() {
  const { draft, updateDraft } = useStore();
  const [errors, setErrors] = useState<FieldError[]>([]);
  const router = useRouter();
  useDocumentTitle("Your home and money", errors.length > 0);
  useKeepDocumentTitle("Your home and money", errors.length > 0);
  const set = (patch: Partial<Draft>) => {
    const fields: string[] = Object.keys(patch).map((field) => field.startsWith("councilTax") ? "ctax" : field.startsWith("rent") ? "rent" : "savings");
    setErrors((errors) => errors.filter((e) => !fields.includes(e.field)));
    updateDraft((d) => ({ ...d, ...patch }));
  };
  const rentError = errorFor(errors, "rent");
  const ctaxError = errorFor(errors, "ctax");
  const savingsError = errorFor(errors, "savings");

  return (
    <FormStep
      eyebrow={stepProgress(3)}
      title="Your home and money"
      lede="Rent and council tax decide how much help with housing costs you could get. If you don't know an amount, tick Not sure."
      errors={errors}
      back="/check/household"
      onSubmit={() => {
        const found = validateMoney(draft);
        setErrors(found);
        if (!found.length) router.push("/check/support");
      }}
    >
      <div className={s.fieldGrid}>
        <fieldset className={`${s.fieldset} ${s.section}`}>
          <legend id="rent-label" className={s.sectionTitle}>Your rent</legend>
          <p id="rent-hint" className={s.help}>
            What you pay your landlord, without bills like energy or broadband. Enter 0 if you don&apos;t pay rent.
          </p>
          <PeriodChoice
            name="rent-period"
            legend="How often"
            value={draft.rentPeriod}
            options={PERIODS}
            onChange={(rentPeriod) => set({ rentPeriod })}
          />
          <div className={s.row}>
            <MoneyInput
              id="rent"
              labelId="rent-label"
              value={draft.rent}
              disabled={draft.rentUnknown}
              error={rentError}
              describedBy="rent-hint"
              onChange={(rent) => set({ rent })}
            />
            <NotSure id="rent-unknown" checked={draft.rentUnknown} onChange={(rentUnknown) => set({ rentUnknown })} />
          </div>
          <AnnualEquivalent value={draft.rent} period={draft.rentPeriod} unknown={draft.rentUnknown} />
          <FieldErrorText id="rent-error" message={rentError} />
        </fieldset>

        <div className={s.section}>
          <label id="ctax-label" htmlFor="ctax" className={s.sectionTitle}>
            Your full yearly council tax charge
          </label>
          <p id="ctax-hint" className={s.help}>
            The full yearly charge before any discount or Council Tax Reduction, excluding water and sewerage. If you only know the amount after a discount or reduction, tick Not sure.
          </p>
          <div className={s.row}>
            <MoneyInput
              id="ctax"
              labelId="ctax-label"
              value={draft.councilTax}
              disabled={draft.councilTaxUnknown}
              error={ctaxError}
              describedBy="ctax-hint"
              suffix="/year"
              onChange={(councilTax) => set({ councilTax })}
            />
            <NotSure
              id="ctax-unknown"
              checked={draft.councilTaxUnknown}
              onChange={(councilTaxUnknown) => set({ councilTaxUnknown })}
            />
          </div>
          <FieldErrorText id="ctax-error" message={ctaxError} />
        </div>

        <div className={s.section}>
          <label id="savings-label" htmlFor="savings" className={s.sectionTitle}>
            Your savings
          </label>
          <p id="savings-hint" className={s.help}>
            Money in bank and savings accounts right now. This is a total, not income.
          </p>
          <div className={s.row}>
            <MoneyInput
              id="savings"
              labelId="savings-label"
              value={draft.savings}
              disabled={draft.savingsUnknown}
              error={savingsError}
              describedBy="savings-hint"
              onChange={(savings) => set({ savings })}
            />
            <NotSure
              id="savings-unknown"
              checked={draft.savingsUnknown}
              onChange={(savingsUnknown) => set({ savingsUnknown })}
            />
          </div>
          <FieldErrorText id="savings-error" message={savingsError} />
          {draft.savingsUnknown && (
            <p className={s.infoNote}>
              <Icon name="info" size={16} />
              We&apos;ll treat your savings as unknown, not £0. Some estimates will show as a range.
            </p>
          )}
        </div>
      </div>
    </FormStep>
  );
}
