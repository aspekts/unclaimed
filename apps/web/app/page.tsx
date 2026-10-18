"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Peek } from "@/components/Capybara";
import { EstimateFootnote, Header, PrivacyStrip } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { ExamplePlan } from "@/components/landing/ExamplePlan";
import { TradeOffs } from "@/components/landing/TradeOffs";
import { ENTITLEMENTS } from "@/lib/copy";
import type { Sample } from "@/lib/samples";
import { useStore } from "@/lib/store";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import s from "./start.module.css";

const PERSONAS: { id: Sample; name: string; tag: string; text: string }[] = [
  {
    id: "jamie",
    name: "Jamie, 24",
    tag: "The example above",
    text: "Single parent in Glasgow with a child aged 3. Works about 20 hours a week.",
  },
  {
    id: "alex",
    name: "Alex, 20",
    tag: "Same engine, different answer",
    text: "Full-time University of Glasgow student sharing a flat with other students.",
  },
];

function StartLink() {
  return (
    <Link href="/check/ready" className="btn btn-primary btn-xl">
      Start
      <Icon name="arrowRight" stroke={2.4} />
    </Link>
  );
}

export default function Start() {
  const [pick, setPick] = useState<Sample>("jamie");
  const { startSample } = useStore();
  const router = useRouter();
  useDocumentTitle("Which three should I claim first?");

  return (
    <>
      <Header variant="start" />
      <PrivacyStrip />
      <main id="main" className={s.main}>
        <section aria-labelledby="hero-title" className={`container ${s.hero}`}>
          <div className={s.heroCopy}>
            <span className={s.location}>
              <Icon name="pin" size={14} stroke={2.4} />
              Glasgow City first
            </span>
            <h1 id="hero-title" className={s.title}>
              Which three should I claim first?
            </h1>
            <p className={s.lede}>
              We compare every combination of support you could claim together. Then we show the best three, the order to
              do them in, and why the others were left out.
            </p>
            <div className={s.cta}>
              <StartLink />
              <p className={s.small}>
                About 10 minutes. No account needed. Every figure is an estimate, and the awarding body decides.{" "}
                <a href="#estimate-note">
                  Read the estimate notice<span aria-hidden="true">¹</span>
                </a>
              </p>
            </div>
          </div>
          <div className={s.heroExample}>
            <Peek pose="wave" autoplay={5000}>
              <ExamplePlan />
            </Peek>
          </div>
        </section>

        <TradeOffs />

        <section aria-labelledby="sample-title" className={`container ${s.samples}`}>
          <div>
            <h2 id="sample-title" className={s.sectionTitle}>
              Or look around with a sample household
            </h2>
            <p className={s.muted}>Sample households use made-up figures. Every screen says so.</p>
          </div>
          <fieldset className={s.fieldset}>
            <legend className="sr-only">Choose a sample household</legend>
            <div className={s.personas}>
              {PERSONAS.map((p) => (
                <label key={p.id} className={s.persona}>
                  <input type="radio" name="sample" value={p.id} checked={pick === p.id} onChange={() => setPick(p.id)} />
                  <span className={s.personaText}>
                    <span className={s.personaHead}>
                      <strong>{p.name}</strong>
                      <span className={s.personaTag}>{p.tag}</span>
                    </span>
                    <span className={s.muted}>{p.text}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <div>
            <button
              type="button"
              className="btn btn-secondary btn-lg"
              onClick={() => {
                startSample(pick);
                router.push("/checking");
              }}
            >
              See the sample plan
              <Icon name="arrowRight" stroke={2.4} />
            </button>
          </div>
        </section>

        <div className={`container ${s.closing}`}>
          <Peek pose="pin">
            <section aria-labelledby="own-title" className={`card ${s.own}`}>
              <h2 id="own-title" className={s.sectionTitle}>
                Check your own household
              </h2>
              <p className={s.ownLede}>We compare six kinds of support, all at once:</p>
              <ul className={s.groups}>
                {Object.values(ENTITLEMENTS).map((e) => (
                  <li key={e.name}>
                    <Icon name={e.icon} size={22} />
                    <span>
                      <strong>{e.name}</strong>
                      {e.blurb}
                    </span>
                  </li>
                ))}
              </ul>
              <div className="notice notice-info">
                <Icon name="info" size={22} />
                <p>
                  <strong>Glasgow City is fully covered.</strong> Elsewhere in Scotland we show UK and Scotland-wide support
                  only, and tell you what we couldn&apos;t check.
                </p>
              </div>
              <div>
                <StartLink />
              </div>
            </section>
          </Peek>
        </div>
      </main>
      <EstimateFootnote />
    </>
  );
}
