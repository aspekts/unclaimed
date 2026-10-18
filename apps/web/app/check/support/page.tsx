"use client";

import { useRouter } from "next/navigation";
import { Fragment } from "react";
import { FormStep } from "@/components/Form";
import s from "@/components/intake.module.css";
import { ENTITLEMENTS } from "@/lib/copy";
import { useStore } from "@/lib/store";

export default function SupportStep() {
  const { draft, updateDraft } = useStore();
  const router = useRouter();

  const toggle = (id: string, on: boolean) =>
    updateDraft((d) => ({ ...d, claimed: on ? [...d.claimed, id] : d.claimed.filter((x) => x !== id) }));

  const ticked = draft.claimed.length;
  const say =
    ticked === Object.keys(ENTITLEMENTS).length ? (
      <Fragment key="all">
        <strong>You&apos;re well on top of this.</strong> We&apos;ll check nothing else has slipped through.
      </Fragment>
    ) : ticked ? (
      <Fragment key={ticked === 1 ? "one" : "some"}>
        <strong>Good to know.</strong> We won&apos;t suggest {ticked === 1 ? "it" : "those"} twice.
      </Fragment>
    ) : (
      <Fragment key="ask">
        <strong>Not sure if you get one?</strong> Leave it unticked. At worst, we&apos;ll suggest something you
        already get.
      </Fragment>
    );

  return (
    <FormStep
      mascot="support"
      say={say}
      eyebrow="Step 4 of 4"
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
