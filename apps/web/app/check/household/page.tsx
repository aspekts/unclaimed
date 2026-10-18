"use client";

import { useRouter } from "next/navigation";
import { Fragment, useState } from "react";
import { errorFor, FieldErrorText, FormStep, MoneyInput, NotSure, PeriodChoice } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import {
  MAX_PEOPLE,
  newPerson,
  validateHousehold,
  type FieldError,
  type Period,
  type PersonDraft,
  type Student,
} from "@/lib/facts";
import { useStore } from "@/lib/store";
import type { Relationship } from "@/lib/types";

const PERIODS: { value: Period; label: string }[] = [
  { value: "month", label: "Per month" },
  { value: "year", label: "Per year" },
];

function Pills<T extends string>({
  name,
  legend,
  value,
  options,
  onChange,
  error,
}: {
  name: string;
  legend: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  error?: string;
}) {
  return (
    <fieldset className={s.fieldset}>
      <legend className={s.label}>{legend}</legend>
      <div className={s.pills}>
        {options.map((o, i) => (
          <label key={o.value}>
            <input
              id={i === 0 ? name : undefined}
              type="radio"
              name={name}
              checked={value === o.value}
              onChange={() => onChange(o.value)}
            />
            {o.label}
          </label>
        ))}
      </div>
      <FieldErrorText id={`${name}-error`} message={error} />
    </fieldset>
  );
}

export default function HouseholdStep() {
  const { draft, updateDraft } = useStore();
  const [errors, setErrors] = useState<FieldError[]>([]);
  const router = useRouter();

  const setPerson = (key: number, patch: Partial<PersonDraft>) =>
    updateDraft((d) => ({
      ...d,
      people: d.people.map((p) => (p.key === key ? { ...p, ...patch } : p)),
    }));
  const children = draft.people.filter((p) => p.relationship === "child").length;

  // He reacts to the answer that matters most so far; the key re-pops the bubble only when the message changes.
  const say = draft.people.some((p) => p.relationship !== "child" && p.earningsUnknown) ? (
    <Fragment key="unknown">
      <strong>That&apos;s fine.</strong> We&apos;ll treat it as unknown, not £0.
    </Fragment>
  ) : draft.people[0].student === "yes" ? (
    <Fragment key="student">
      <strong>Studying, noted.</strong> Student rules work differently, so we&apos;ll check them carefully.
    </Fragment>
  ) : children > 1 ? (
    <Fragment key="children">
      <strong>A full house!</strong> Some support is paid for each child, so count everyone.
    </Fragment>
  ) : children ? (
    <Fragment key="child">
      <strong>A family home.</strong> Some support is only for households with children.
    </Fragment>
  ) : draft.people.some((p) => p.relationship === "partner") ? (
    <Fragment key="partner">
      <strong>Two of you, noted.</strong> Some support looks at both your incomes together.
    </Fragment>
  ) : (
    <Fragment key="ask">
      <strong>Not sure what someone earns?</strong> Tick Not sure. We&apos;ll treat it as unknown, not £0.
    </Fragment>
  );

  return (
    <FormStep
      mascot="household"
      say={say}
      eyebrow="Step 2 of 4"
      title="Who lives with you?"
      lede="Support depends on who's in your household. Include everyone who lives in your home, up to 10 people."
      errors={errors}
      back="/check/council"
      onSubmit={() => {
        const found = validateHousehold(draft);
        setErrors(found);
        if (!found.length) router.push("/check/money");
      }}
    >
      {draft.people.map((p, i) => {
        const you = p.relationship === "self";
        const ageError = errorFor(errors, `age-${p.key}`);
        const earningsError = errorFor(errors, `earnings-${p.key}`);
        return (
          <section key={p.key} className={s.person} aria-labelledby={`person-${p.key}`}>
            <div className={s.personHead}>
              <h2 id={`person-${p.key}`}>
                <span className={s.avatar} data-you={you || undefined} aria-hidden="true">
                  <Icon name="person" size={18} />
                </span>
                {you ? "Person 1 · You" : `Person ${i + 1}`}
              </h2>
              {!you && (
                <button
                  type="button"
                  className={s.remove}
                  aria-label={`Remove person ${i + 1}`}
                  onClick={() =>
                    updateDraft((d) => ({
                      ...d,
                      people: d.people.filter((x) => x.key !== p.key),
                    }))
                  }
                >
                  <Icon name="minusCircle" size={18} />
                  Remove
                </button>
              )}
            </div>

            <div className={s.personFields}>
              {!you && (
                <Pills<Relationship>
                  name={`rel-${p.key}`}
                  legend="How are they related to you?"
                  value={p.relationship}
                  error={errorFor(errors, `rel-${p.key}`)}
                  onChange={(relationship) => setPerson(p.key, { relationship })}
                  options={[
                    { value: "partner", label: "Partner" },
                    { value: "child", label: "Child" },
                    { value: "other", label: "Someone else" },
                  ]}
                />
              )}

              <div className={s.field}>
                <label htmlFor={`age-${p.key}`} className={s.label}>
                  {you ? "Your age" : "Their age"}
                </label>
                <input
                  id={`age-${p.key}`}
                  className={s.text}
                  inputMode="numeric"
                  autoComplete="off"
                  value={p.age}
                  aria-invalid={ageError ? true : undefined}
                  aria-describedby={ageError ? `age-${p.key}-error` : undefined}
                  onChange={(e) => setPerson(p.key, { age: e.target.value })}
                />
                <FieldErrorText id={`age-${p.key}-error`} message={ageError} />
              </div>

              {p.relationship === "child" ? (
                <p className={s.help}>We don&apos;t ask about a child&apos;s earnings or studies.</p>
              ) : (
                <>
                  <Pills<Student>
                    name={`student-${p.key}`}
                    legend={you ? "Are you a full-time student?" : "Are they a full-time student?"}
                    value={p.student}
                    error={errorFor(errors, `student-${p.key}`)}
                    onChange={(student) => setPerson(p.key, { student })}
                    options={[
                      { value: "yes", label: "Yes" },
                      { value: "no", label: "No" },
                    ]}
                  />
                  <div className={s.earnings}>
                    <fieldset className={s.fieldset}>
                      <legend className={s.label}>
                        {you ? "Your earnings from work" : "Their earnings from work"}
                      </legend>
                      <p id={`earnings-${p.key}-hint`} className={s.help}>
                        Before tax. If it changes from week to week, give your best guess.
                      </p>
                      <div className={s.row}>
                        <PeriodChoice
                          name={`earnings-period-${p.key}`}
                          legend="How often"
                          value={p.earningsPeriod}
                          options={PERIODS}
                          onChange={(earningsPeriod) => setPerson(p.key, { earningsPeriod })}
                        />
                        <MoneyInput
                          id={`earnings-${p.key}`}
                          label="Earnings from work, in pounds"
                          value={p.earnings}
                          disabled={p.earningsUnknown}
                          error={earningsError}
                          describedBy={`earnings-${p.key}-hint`}
                          onChange={(earnings) => setPerson(p.key, { earnings })}
                        />
                        <NotSure
                          id={`earnings-unknown-${p.key}`}
                          checked={p.earningsUnknown}
                          onChange={(earningsUnknown) => setPerson(p.key, { earningsUnknown })}
                        />
                      </div>
                      <FieldErrorText id={`earnings-${p.key}-error`} message={earningsError} />
                    </fieldset>
                  </div>
                </>
              )}
            </div>
          </section>
        );
      })}

      {draft.people.length < MAX_PEOPLE && (
        <button
          type="button"
          className={s.add}
          onClick={() =>
            updateDraft((d) => ({
              ...d,
              people: [...d.people, newPerson(Math.max(...d.people.map((p) => p.key)) + 1, "child")],
            }))
          }
        >
          <Icon name="plus" stroke={2.4} />
          Add another person
        </button>
      )}
    </FormStep>
  );
}
