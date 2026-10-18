"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Peek } from "@/components/Capybara";
import { EstimateFootnote, Header, PrivacyStrip } from "@/components/Header";
import { Icon } from "@/components/Icon";
import { ENTITLEMENTS } from "@/lib/copy";
import type { Sample } from "@/lib/samples";
import { useStore } from "@/lib/store";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import s from "./start.module.css";

const PERSONAS: { id: Sample; initial: string; name: string; tag: string; text: string }[] = [
  {
    id: "jamie",
    initial: "J",
    name: "Jamie, 24",
    tag: "Main example",
    text: "Single parent in Glasgow with a child aged 3. Works about 20 hours a week.",
  },
  {
    id: "alex",
    initial: "A",
    name: "Alex, 20",
    tag: "Same engine, different answer",
    text: "Full-time University of Glasgow student sharing a flat with other students.",
  },
];

export default function Start() {
  const [pick, setPick] = useState<Sample>("jamie");
  const { startSample } = useStore();
  const router = useRouter();
  useDocumentTitle("Which three should I claim first?");

  return (
    <>
      <Header variant="start" />
      <PrivacyStrip />
      <main id="main" className={`container ${s.main}`}>
        <Peek pose="wave" autoplay={5000}>
          <section aria-labelledby="hero-title" className={`card ${s.hero}`}>
            <div className={s.heroCopy}>
              <span className={s.location}>
                <Icon name="pin" size={14} stroke={2.4} />
                Glasgow City first
              </span>
              <h1 id="hero-title" className={s.title}>
                Which three should I claim first?
              </h1>
              <p className={s.lede}>
                Tell us about your household. We&apos;ll show up to three things to claim this week, the order to do them in,
                and why.
              </p>
              <ol aria-label="How it works" className={s.how}>
                <li>
                  <span>Your household</span>
                  <Icon name="arrowRight" size={18} style={{ color: "var(--text-subtle)" }} />
                </li>
                <li>
                  <span>A few questions</span>
                  <Icon name="arrowRight" size={18} style={{ color: "var(--text-subtle)" }} />
                </li>
                <li>Your plan</li>
                <li className={s.time}>
                  <Icon name="clock" size={16} />
                  About 10 minutes
                </li>
              </ol>
              <div className={s.cta}>
                <Link href="/check/ready" className="btn btn-primary btn-xl">
                  Start
                  <Icon name="arrowRight" stroke={2.4} />
                </Link>
                <p className={s.small}>
                  No account needed. Every figure is an estimate; the awarding body always decides.{" "}
                  <a href="#estimate-note">
                    Read the estimate notice<span aria-hidden="true">¹</span>
                  </a>
                </p>
              </div>
              <div className="notice notice-info">
                <Icon name="info" size={22} />
                <p>
                  <strong>Glasgow City is fully covered.</strong> Elsewhere in Scotland we show UK and Scotland-wide support only,
                  and tell you what we couldn&apos;t check.
                </p>
              </div>
            </div>

            <div className={s.checks}>
              <h2 className={s.checksTitle}>What we check</h2>
              <p className={s.small}>Six kinds of support, checked together so nothing is counted twice.</p>
              <ul>
                {Object.values(ENTITLEMENTS).map((e) => (
                  <li key={e.name}>
                    <span className={s.groupTile}>
                      <Icon name={e.icon} size={22} />
                    </span>
                    <span className={s.groupText}>
                      <strong>{e.name}</strong>
                      <span>{e.blurb}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </Peek>

        <section aria-labelledby="sample-title" className={s.samples}>
          <div>
            <h2 id="sample-title" className={s.samplesTitle}>
              Or look around with a sample household
            </h2>
            <p className={s.muted}>Sample households use made-up figures. Every screen says so.</p>
          </div>
          <fieldset className={s.fieldset}>
            <legend className="sr-only">Choose a sample household</legend>
            <div className={s.personas}>
              {PERSONAS.map((p) => (
                <label key={p.id} className={s.persona}>
                  <span aria-hidden="true" className={s.avatar} data-alt={p.id === "alex" || undefined}>
                    {p.initial}
                  </span>
                  <span className={s.personaText}>
                    <span className={s.personaHead}>
                      <strong>{p.name}</strong>
                      <span className={s.personaTag}>{p.tag}</span>
                    </span>
                    <span className={s.muted}>{p.text}</span>
                  </span>
                  <input type="radio" name="sample" value={p.id} checked={pick === p.id} onChange={() => setPick(p.id)} />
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
      </main>
      <EstimateFootnote />
    </>
  );
}
