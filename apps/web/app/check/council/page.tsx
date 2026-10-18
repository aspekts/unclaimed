"use client";

import { useRouter } from "next/navigation";
import { Fragment, useEffect, useRef, useState } from "react";
import { errorFor, FieldErrorText, FormStep, RadioCards } from "@/components/Form";
import { Icon } from "@/components/Icon";
import { RetryWait } from "@/components/IntakeFailureDetails";
import s from "@/components/intake.module.css";
import { resolveCouncil } from "@/lib/api";
import { COUNCIL_CHOICES, lookupOutcome, normalisePostcode, postcodeError, withCouncil } from "@/lib/council";
import { validateCouncil, type Draft } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useRetryWait } from "@/lib/useRetryWait";
import { useStepErrors } from "@/lib/useStepErrors";
import { useStore } from "@/lib/store";

type View = "postcode" | "found" | "manual";
const FALLBACK = {
  unmatched: "We couldn't find that postcode.",
  unavailable: "We couldn't look up your postcode just now.",
};
const unanswered = (d: Draft): Draft => ({ ...d, council: "", councilSource: "" });

export default function CouncilStep() {
  const { draft, updateDraft, commitDraft } = useStore();
  const [errors, setErrors] = useStepErrors("council");
  const router = useRouter();
  const [view, setView] = useState<View>(() =>
    draft.councilSource === "manual" ? "manual" : draft.council ? "found" : "postcode",
  );
  // The postcode exists only here, in transient component state. It never reaches the draft,
  // URL or storage, and it is cleared as soon as the lookup answers.
  const [postcode, setPostcode] = useState("");
  const [busy, setBusy] = useState(false);
  const [fallback, setFallback] = useState<keyof typeof FALLBACK | null>(null);
  const [rate, setRate] = useState<{ retryUntil?: number } | null>(null);
  const [status, setStatus] = useState("");
  const wait = useRetryWait(rate?.retryUntil);
  const request = useRef<AbortController | null>(null);
  const focusTarget = useRef<string | null>(null);
  useDocumentTitle("Where do you live?", errors.length > 0);
  const error = errorFor(errors, "council");

  useEffect(() => () => request.current?.abort(), []);
  // Move focus to whatever replaced the control the user just used.
  useEffect(() => {
    if (!focusTarget.current) return;
    document.getElementById(focusTarget.current)?.focus();
    focusTarget.current = null;
  }, [view, fallback]);

  const show = (next: View, focus: string) => {
    focusTarget.current = focus;
    setView(next);
  };

  async function find() {
    if (busy || wait > 0) return;
    const message = postcodeError(postcode);
    if (message) {
      setErrors([{ field: "council", message }]);
      return;
    }
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setErrors([]);
    setRate(null);
    setBusy(true);
    setStatus("Finding your council…");
    let outcome;
    try {
      outcome = lookupOutcome(await resolveCouncil(normalisePostcode(postcode), controller.signal));
    } catch {
      return; // aborted: the step has gone
    }
    setBusy(false);
    if (outcome.kind === "invalid") {
      setStatus("");
      setErrors([{ field: "council", message: outcome.message }]);
      return;
    }
    if (outcome.kind === "rate") {
      setStatus("Too many lookups have been sent. Your postcode is still in the box.");
      setRate(outcome);
      return;
    }
    setPostcode("");
    if (outcome.kind === "found") {
      updateDraft((d) => withCouncil(d, outcome.council, "postcode"));
      setStatus(outcome.council === "GLASGOW_CITY" ? "Council found: Glasgow City." : "Council found: outside Glasgow City.");
      show("found", "council-result");
    } else {
      setStatus(`${FALLBACK[outcome.kind]} Choose your area instead.`);
      setFallback(outcome.kind);
      show("manual", "council-fallback");
    }
  }

  const choose = () => {
    setErrors([]);
    setFallback(null);
    setStatus("");
    show("manual", "council");
  };
  const usePostcode = () => {
    setErrors([]);
    setFallback(null);
    setStatus("");
    updateDraft(unanswered);
    show("postcode", "council");
  };

  return (
    <FormStep
      mascot="pin"
      eyebrow={stepProgress(1)}
      title="Where do you live?"
      lede="Your postcode tells us which council's rules apply. We use it once to find your council, then forget it."
      say={
        draft.council === "GLASGOW_CITY" ? (
          <Fragment key="covered">
            <strong>Fully covered.</strong> We&apos;ll check UK, Scottish and Glasgow City support.
          </Fragment>
        ) : draft.council ? (
          <Fragment key="partial">
            <strong>Some support won&apos;t be checked.</strong> We only cover council tax help in Glasgow City. Your
            plan will show it as not checked.
          </Fragment>
        ) : (
          <Fragment key="ask">
            <strong>Glasgow City is fully covered.</strong> Elsewhere, some council tax help can&apos;t be checked.
          </Fragment>
        )
      }
      errors={errors}
      back="/check/ready"
      busy={busy}
      onSubmit={() => {
        // Enter in the postcode field, or Continue before a lookup, runs the lookup and stays here.
        if (view === "postcode") {
          void find();
          return;
        }
        const found = validateCouncil(draft).map((e) =>
          view === "manual" ? { ...e, message: "Choose where you live, or choose Not sure" } : e,
        );
        setErrors(found);
        if (found.length) return;
        commitDraft();
        router.push("/check/household");
      }}
    >
      <p role="status" className="sr-only">
        {status}
      </p>

      {view === "postcode" && (
        <div className={s.field}>
          <label htmlFor="council" className={s.label}>
            Postcode
          </label>
          <p id="council-hint" className={s.help}>
            For example, G12 8QQ. We never ask for your address.
          </p>
          <div className={s.row}>
            <input
              id="council"
              className={`${s.text} ${s.postcode}`}
              type="text"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck={false}
              value={postcode}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? "council-hint council-error" : "council-hint"}
              onChange={(e) => {
                setErrors([]);
                setPostcode(e.target.value);
              }}
            />
            <button
              type="button"
              className={`btn btn-secondary btn-lg ${s.find}`}
              aria-disabled={busy || wait > 0 || undefined}
              onClick={() => void find()}
            >
              {busy ? "Finding your council…" : "Find my council"}
            </button>
          </div>
          <FieldErrorText id="council-error" message={error} />
          {rate && (
            <div className="notice notice-caution">
              <Icon name="clock" />
              <div>
                <p>
                  <strong>Too many lookups have been sent.</strong> Your postcode is still in the box.
                </p>
                <RetryWait wait={wait} />
              </div>
            </div>
          )}
          <button type="button" className={`btn btn-link ${s.switch}`} onClick={choose}>
            No postcode to hand? Choose your area
          </button>
        </div>
      )}

      {view === "found" && (
        <div className={s.field}>
          <div id="council-result" tabIndex={-1} className={s.councilResult} aria-labelledby="council-result-name">
            <Icon name="pin" size={22} />
            <div>
              <p id="council-result-name" className={s.councilName}>
                {draft.council === "GLASGOW_CITY" ? "Glasgow City" : "Outside Glasgow City"}
              </p>
              <p className={s.help}>From your postcode, which we haven&apos;t kept.</p>
            </div>
          </div>
          <div className={s.row}>
            <button id="council" type="button" className="btn btn-link" onClick={choose}>
              Not right? Choose instead
            </button>
            <button type="button" className="btn btn-link" onClick={usePostcode}>
              Use a different postcode
            </button>
          </div>
        </div>
      )}

      {view === "manual" && (
        <div className={s.field}>
          {fallback && (
            <div id="council-fallback" tabIndex={-1} className={`notice notice-caution ${s.fallback}`}>
              <Icon name="warning" />
              <p>
                <strong>{FALLBACK[fallback]}</strong> Choose where you live instead.
              </p>
            </div>
          )}
          <p className={s.label} aria-hidden="true">
            Choose your area
          </p>
          <RadioCards
            name="council"
            legend="Choose your area"
            value={draft.council || null}
            options={COUNCIL_CHOICES}
            errorId={error ? "council-error" : undefined}
            onChange={(council) => {
              setErrors([]);
              updateDraft((d) => withCouncil(d, council, "manual"));
            }}
          />
          <FieldErrorText id="council-error" message={error} />
          <button type="button" className={`btn btn-link ${s.switch}`} onClick={usePostcode}>
            Use my postcode instead
          </button>
        </div>
      )}
    </FormStep>
  );
}
