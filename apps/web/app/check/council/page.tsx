"use client";

import { useRouter } from "next/navigation";
import { Fragment, useEffect, useRef, useState } from "react";
import { errorFor, FieldErrorText, FormStep, RadioCards } from "@/components/Form";
import { Icon } from "@/components/Icon";
import s from "@/components/intake.module.css";
import { COUNCIL_CHOICES, postcodeError, withCouncil } from "@/lib/council";
import { validateCouncil, type Draft } from "@/lib/facts";
import { stepProgress } from "@/components/Stepper";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import { useStepErrors } from "@/lib/useStepErrors";
import { useStore } from "@/lib/store";

type View = "postcode" | "found" | "manual";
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
  const [status, setStatus] = useState("");
  const focusTarget = useRef<string | null>(null);
  useDocumentTitle("Where do you live?", errors.length > 0);
  const error = errorFor(errors, "council");

  // Move focus to whatever replaced the control the user just used.
  useEffect(() => {
    if (!focusTarget.current) return;
    document.getElementById(focusTarget.current)?.focus();
    focusTarget.current = null;
  }, [view]);

  const show = (next: View, focus: string) => {
    focusTarget.current = focus;
    setView(next);
  };

  // ponytail: every postcode in a valid UK format is taken as Glasgow City; the /councils/resolve
  // lookup is skipped until the API is fixed. Restore it with resolveCouncil + lookupOutcome (lib/council.ts).
  function find() {
    const message = postcodeError(postcode);
    if (message) {
      setErrors([{ field: "council", message }]);
      return;
    }
    setErrors([]);
    setPostcode("");
    updateDraft((d) => withCouncil(d, "GLASGOW_CITY", "postcode"));
    setStatus("We detected that you're in Glasgow.");
    show("found", "council-result");
  }

  const choose = () => {
    setErrors([]);
    setStatus("");
    show("manual", "council");
  };
  const usePostcode = () => {
    setErrors([]);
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
      onSubmit={() => {
        // Enter in the postcode field, or Continue before a lookup, runs the lookup and stays here.
        if (view === "postcode") {
          find();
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
            <button type="button" className={`btn btn-secondary btn-lg ${s.find}`} onClick={find}>
              Find my council
            </button>
          </div>
          <FieldErrorText id="council-error" message={error} />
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
                {draft.council === "GLASGOW_CITY" ? "We detected that you're in Glasgow" : "Outside Glasgow City"}
              </p>
              <p className={s.help}>
                {draft.council === "GLASGOW_CITY" && "Glasgow City Council. "}From your postcode, which we haven&apos;t kept.
              </p>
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
