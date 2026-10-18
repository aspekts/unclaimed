"use client";

import Link from "next/link";
import { useEffect, useRef, type FormEvent, type ReactNode } from "react";
import type { FieldError } from "@/lib/facts";
import { Peek, type Pose } from "./Capybara";
import { Icon } from "./Icon";
import s from "./intake.module.css";

export function ErrorSummary({ errors }: { errors: FieldError[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (errors.length) ref.current?.focus();
  }, [errors]);
  if (!errors.length) return null;
  return (
    <div ref={ref} role="alert" tabIndex={-1} className={s.errorSummary} aria-labelledby="error-summary-title">
      <Icon name="warning" size={22} />
      <div>
        <h2 id="error-summary-title">
          There&apos;s a problem with {errors.length === 1 ? "1 answer" : `${errors.length} answers`}
        </h2>
        <ul>
          {errors.map((e) => (
            <li key={e.field}>
              <a
                href={`#${e.field}`}
                onClick={(ev) => {
                  ev.preventDefault();
                  document.getElementById(e.field)?.focus();
                }}
              >
                {e.message}
              </a>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

/** Intake card: heading block, optional error summary, fields and a Back/Continue footer. */
export function FormStep({
  eyebrow,
  title,
  lede,
  errors = [],
  back,
  submitLabel = "Continue",
  onSubmit,
  busy,
  mascot,
  say,
  children,
}: {
  eyebrow: string;
  title: string;
  lede?: ReactNode;
  errors?: FieldError[];
  back: string | (() => void);
  submitLabel?: string;
  onSubmit: () => void;
  busy?: boolean;
  /** Pose for the capybara peeking over the card. It turns to "oops" while there are errors. */
  mascot?: Pose;
  /** A clarification the capybara says in a speech bubble (see Peek). */
  say?: ReactNode;
  children: ReactNode;
}) {
  const handle = (e: FormEvent) => {
    e.preventDefault();
    if (!busy) onSubmit();
  };
  const card = (
    <div className={`card ${s.formCard}`}>
      <p className={s.cardHead}>{eyebrow}</p>
      <div className={s.cardBody}>{children}</div>
    </div>
  );
  return (
    <form className={s.formStep} onSubmit={handle} noValidate>
      <ErrorSummary errors={errors} />
      <div className={s.heading}>
        <h1 className={s.title}>{title}</h1>
        {lede && <p className={s.lede}>{lede}</p>}
      </div>
      {mascot ? (
        <Peek pose={errors.length ? "oops" : mascot} autoplay say={say}>
          {card}
        </Peek>
      ) : (
        card
      )}
      <div className={s.formFooter}>
        {typeof back === "string" ? (
          <Link href={back} className="btn btn-secondary btn-lg">
            <Icon name="arrowLeft" size={18} stroke={2.4} />
            Back
          </Link>
        ) : (
          <button type="button" className="btn btn-secondary btn-lg" onClick={back}>
            <Icon name="arrowLeft" size={18} stroke={2.4} />
            Back
          </button>
        )}
        <button type="submit" className="btn btn-primary btn-lg" aria-disabled={busy || undefined}>
          {submitLabel}
          <Icon name="arrowRight" stroke={2.4} />
        </button>
      </div>
    </form>
  );
}

export const errorFor = (errors: FieldError[], field: string) => errors.find((e) => e.field === field)?.message;

export function FieldErrorText({ id, message }: { id: string; message?: string }) {
  if (!message) return null;
  return (
    <p id={id} className={s.fieldError}>
      <Icon name="alert" size={18} />
      {message}
    </p>
  );
}

export function MoneyInput({
  id,
  label,
  value,
  onChange,
  disabled,
  error,
  describedBy,
  suffix,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  disabled?: boolean;
  error?: string;
  describedBy?: string;
  suffix?: string;
}) {
  const ids = [describedBy, error ? `${id}-error` : null].filter(Boolean).join(" ") || undefined;
  return (
    <span className={s.money} data-invalid={error ? true : undefined} data-disabled={disabled || undefined}>
      <span aria-hidden="true" className={s.affix}>
        £
      </span>
      <input
        id={id}
        type="text"
        inputMode="decimal"
        autoComplete="off"
        aria-label={label}
        aria-invalid={error ? true : undefined}
        aria-describedby={ids}
        value={disabled ? "" : value}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value)}
      />
      {suffix && (
        <span aria-hidden="true" className={s.affix}>
          {suffix}
        </span>
      )}
    </span>
  );
}

export function NotSure({ id, checked, onChange }: { id: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className={s.notSure} htmlFor={id}>
      <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      Not sure
    </label>
  );
}

export function PeriodChoice<T extends string>({
  name,
  legend,
  value,
  options,
  onChange,
}: {
  name: string;
  legend: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <fieldset className={s.inlineRadios}>
      <legend className="sr-only">{legend}</legend>
      {options.map((o) => (
        <label key={o.value}>
          <input type="radio" name={name} checked={value === o.value} onChange={() => onChange(o.value)} />
          {o.label}
        </label>
      ))}
    </fieldset>
  );
}

/** Big radio cards (S1, S6). Selection styling comes from :has(:checked). */
export function RadioCards<T extends string>({
  name,
  legend,
  value,
  options,
  onChange,
}: {
  name: string;
  legend: ReactNode;
  value: T | null;
  options: { value: T; label: string; hint?: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <fieldset className={s.radioCards}>
      <legend className="sr-only">{legend}</legend>
      {options.map((o, i) => (
        <label key={o.value} className={s.radioCard} data-hint={o.hint ? true : undefined}>
          {/* The first input carries the group's id so error-summary links can focus it. */}
          <input
            id={i === 0 ? name : undefined}
            type="radio"
            name={name}
            value={o.value}
            checked={value === o.value}
            onChange={() => onChange(o.value)}
          />
          <span>
            <strong>{o.label}</strong>
            {o.hint && <span className={s.hint}>{o.hint}</span>}
          </span>
        </label>
      ))}
    </fieldset>
  );
}
