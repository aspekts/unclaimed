"use client";

import { useRouter } from "next/navigation";
import { errorFor, FieldErrorText, FormStep, AnnualEquivalent, MoneyInput, NotSure, PeriodChoice } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import {
  MAX_PEOPLE,
  PERIODS,
  addPerson,
  asksStudyAndEarnings,
  validateHousehold,
  type PersonDraft,
  type Student,
} from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useStepErrors } from "@/lib/useStepErrors";
import { useStore } from "@/lib/store";

function Pills<T extends string>({
  name,
  legend,
  value,
  options,
  onChange,
  error,
  describedBy,
}: {
  name: string;
  legend: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  error?: string;
  describedBy?: string;
}) {
  return (
    <fieldset role="radiogroup" className={s.fieldset} aria-invalid={error ? true : undefined} aria-describedby={[describedBy, error ? `${name}-error` : null].filter(Boolean).join(" ") || undefined}>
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
  const { draft, updateDraft, commitDraft } = useStore();
  const [errors, setErrors] = useStepErrors("household");
  const router = useRouter();
  useDocumentTitle("Who lives with you?", errors.length > 0);

  const setPerson = (key: number, patch: Partial<PersonDraft>) => {
    const fields = Object.keys(patch).map((field) => `${field === "relationship" ? "rel" : field.startsWith("earnings") ? "earnings" : field}-${key}`);
    const person = draft.people.find((p) => p.key === key);
    const hidden = person && !asksStudyAndEarnings({ ...person, ...patch });
    setErrors((errors) => errors.filter((e) => !fields.includes(e.field)
      && !(patch.relationship !== undefined && e.field.startsWith("rel-"))
      && !(hidden && [`student-${key}`, `earnings-${key}`].includes(e.field))));
    updateDraft((d) => ({
      ...d,
      people: d.people.map((p) => (p.key === key ? { ...p, ...patch } : p)),
    }));
  };

  return (
    <FormStep
      mascot="household"
      say={
        <>
          <strong>Not sure what someone earns?</strong> Tick Not sure. We&apos;ll treat it as unknown, not £0.
        </>
      }
      eyebrow={stepProgress(2)}
      title="Who lives with you?"
      lede="Support depends on who's in your household. Include everyone who lives in your home, up to 10 people."
      errors={errors}
      back="/check/council"
      onSubmit={() => {
        const found = validateHousehold(draft);
        setErrors(found);
        if (!found.length) {
          commitDraft();
          router.push("/check/money");
        }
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
                  onClick={() => {
                    setErrors((errors) => errors.filter((e) => !e.field.endsWith(`-${p.key}`)));
                    updateDraft((d) => ({
                      ...d,
                      people: d.people.filter((x) => x.key !== p.key),
                    }));
                  }}
                >
                  <Icon name="minusCircle" size={18} />
                  Remove
                </button>
              )}
            </div>

            <div className={s.personFields}>
              {!you && (
                <Pills<PersonDraft["relationship"]>
                  name={`rel-${p.key}`}
                  legend="How are they related to you?"
                  describedBy={!asksStudyAndEarnings(p) ? `hidden-fields-${p.key}` : undefined}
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
                <p id={`hidden-fields-${p.key}`} className={s.help}>We don&apos;t ask about a child&apos;s earnings or studies.</p>
              ) : !asksStudyAndEarnings(p) ? (
                <p id={`hidden-fields-${p.key}`} className={s.help}>We don&apos;t ask about earnings or studies for anyone under 16.</p>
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
                      { value: "unknown", label: "Not sure" },
                    ]}
                  />
                  <div className={s.earnings}>
                    <fieldset className={s.fieldset}>
                      <legend id={`earnings-${p.key}-label`} className={s.label}>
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
                          labelId={`earnings-${p.key}-label`}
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
                      <AnnualEquivalent value={p.earnings} period={p.earningsPeriod} unknown={p.earningsUnknown} />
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
          onClick={() => updateDraft(addPerson)}
        >
          <Icon name="plus" stroke={2.4} />
          Add another person
        </button>
      )}
    </FormStep>
  );
}
