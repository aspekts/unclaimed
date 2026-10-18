"use client";

import { useRouter } from "next/navigation";
import { Fragment, useState } from "react";
import { errorFor, FieldErrorText, FormStep, MoneyInput, NotSure, PeriodChoice } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { parsePounds, validateMoney, type Draft, type FieldError } from "@/lib/facts";
import { useStore } from "@/lib/store";

export default function MoneyStep() {
  const { draft, updateDraft } = useStore();
  const [errors, setErrors] = useState<FieldError[]>([]);
  const router = useRouter();
  const set = (patch: Partial<Draft>) => updateDraft((d) => ({ ...d, ...patch }));
  const rentError = errorFor(errors, "rent");
  const ctaxError = errorFor(errors, "ctax");
  const savingsError = errorFor(errors, "savings");
  const rent = draft.rentUnknown ? null : parsePounds(draft.rent);

  // Reacts to what's been typed, never to how much: no comment on the size of a bill or savings.
  const say =
    draft.rentUnknown || draft.councilTaxUnknown || draft.savingsUnknown ? (
      <Fragment key="unknown">
        <strong>No problem.</strong> Unknown stays unknown, never £0.
      </Fragment>
    ) : rent === 0 ? (
      <Fragment key="no-rent">
        <strong>No rent, noted.</strong> Help with council tax may still apply.
      </Fragment>
    ) : rent ? (
      <Fragment key="rent">
        <strong>Renting, noted.</strong> Rent can count towards help with housing costs.
      </Fragment>
    ) : (
      <Fragment key="ask">
        <strong>Rough figures are fine.</strong> You can change them before we check.
      </Fragment>
    );

  return (
    <FormStep
      mascot="money"
      say={say}
      eyebrow="Step 3 of 4"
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
          <legend className={s.sectionTitle}>Your rent</legend>
          <p id="rent-hint" className={s.help}>
            What you pay your landlord, without bills like energy or broadband. Enter 0 if you don&apos;t pay rent.
          </p>
          <PeriodChoice
            name="rent-period"
            legend="How often"
            value={draft.rentPeriod}
            options={[
              { value: "month", label: "Per month" },
              { value: "year", label: "Per year" },
            ]}
            onChange={(rentPeriod) => set({ rentPeriod })}
          />
          <div className={s.row}>
            <MoneyInput
              id="rent"
              label="Rent, in pounds"
              value={draft.rent}
              disabled={draft.rentUnknown}
              error={rentError}
              describedBy="rent-hint"
              onChange={(rent) => set({ rent })}
            />
            <NotSure id="rent-unknown" checked={draft.rentUnknown} onChange={(rentUnknown) => set({ rentUnknown })} />
          </div>
          <FieldErrorText id="rent-error" message={rentError} />
        </fieldset>

        <div className={s.section}>
          <label htmlFor="ctax" className={s.sectionTitle}>
            Your council tax bill
          </label>
          <p id="ctax-hint" className={s.help}>
            The yearly amount on your bill, without water and sewerage charges.
          </p>
          <div className={s.row}>
            <MoneyInput
              id="ctax"
              label="Council tax bill, in pounds a year"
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
          <label htmlFor="savings" className={s.sectionTitle}>
            Your savings
          </label>
          <p id="savings-hint" className={s.help}>
            Money in bank and savings accounts right now. This is a total, not income.
          </p>
          <div className={s.row}>
            <MoneyInput
              id="savings"
              label="Savings, in pounds"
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
