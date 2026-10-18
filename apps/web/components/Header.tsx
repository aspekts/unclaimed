"use client";

import Link from "next/link";
import { COUNCILS } from "@/lib/copy";
import type { Sample } from "@/lib/samples";
import { useStore } from "@/lib/store";
import { Icon, Logo } from "./Icon";
import { StartAgain } from "./ResetDialog";
import s from "./shell.module.css";

export function Header({ variant }: { variant: "start" | "intake" | "plan" }) {
  const { facts, draft, sample } = useStore();
  return (
    <header className={s.header}>
      <div className={`container ${s.headerRow}`}>
        <Link href="/" aria-label="Unclaimed, back to start" className={s.wordmark}>
          <Logo />
          <span>Unclaimed</span>
        </Link>
        {variant === "start" ? (
          <a href="https://www.cas.org.uk/" className={s.advice}>
            <Icon name="advice" />
            Get free advice
          </a>
        ) : (
          <div className={s.headerTools}>
            {variant === "plan" && (
              <span className={s.councilChip}>
                <Icon name="pin" size={16} />
                {sample || draft.councilUnknown ? COUNCILS[facts.council] : draft.council}
              </span>
            )}
            <StartAgain />
          </div>
        )}
      </div>
    </header>
  );
}

// Skip link (WCAG 2.4.1). Pages own their <main>, so it targets whichever is on screen.
export function SkipLink() {
  return (
    <a
      href="#main"
      className="skip-link"
      onClick={(e) => {
        const main = document.querySelector<HTMLElement>("main");
        if (!main) return;
        // No hash in the URL, and no scroll jump past a sample banner.
        e.preventDefault();
        if (!main.hasAttribute("tabindex")) main.setAttribute("tabindex", "-1");
        main.focus();
      }}
    >
      Skip to main content
    </a>
  );
}

export function PrivacyStrip() {
  return (
    <div role="note" className={s.privacy}>
      <div className="container">
        <Icon name="shield" />
        <span>
          <strong>Nothing you enter is saved.</strong> Close this page or choose Start again and it&apos;s gone.
        </span>
      </div>
    </div>
  );
}

export const SAMPLE_NAME: Record<Sample, string> = { jamie: "Jamie", alex: "Alex" };

/** Slate "SAMPLE DATA" tag (No-Hue Sample Rule). */
export function SampleTag() {
  return <span className={s.sampleTag}>Sample data</span>;
}

const SAMPLE_LINE: Record<Sample, string> = {
  jamie: "a made-up household. Figures come from a recorded synthetic calculation, not your answers.",
  alex: "a made-up student. Same engine as Jamie, different answer.",
};

export function SampleBanner({ sample, onOwnAnswers, onSwitch }: { sample: Sample; onOwnAnswers: () => void; onSwitch: () => void }) {
  const name = SAMPLE_NAME[sample];
  return (
    <div role="note" className={s.sampleBanner}>
      <div className={`container ${s.sampleRow}`}>
        <SampleTag />
        <span className={s.sampleText}>
          You&apos;re looking at <strong>{name}</strong>, {SAMPLE_LINE[sample]}
        </span>
        <span className={s.sampleLinks}>
          {sample === "alex" && (
            <button type="button" className={s.sampleLink} onClick={onSwitch}>
              See Jamie&apos;s plan
            </button>
          )}
          <button type="button" className={s.sampleLink} onClick={onOwnAnswers}>
            Use my own answers
          </button>
        </span>
      </div>
    </div>
  );
}

export function EstimateFootnote({ meta }: { meta?: string }) {
  return (
    <footer className={s.footer}>
      <div className={`container ${s.footerRow}`}>
        <p id="estimate-note" className={s.footerNote}>
          <strong>¹ Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.</strong>{" "}
          Unclaimed doesn&apos;t submit claims for you.
        </p>
        {meta ? (
          <p className={s.footerMeta}>{meta}</p>
        ) : (
          <nav aria-label="Free advice" className={s.footerLinks}>
            <a href="https://www.cas.org.uk/">Citizens Advice Scotland</a>
            <a href="https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/">UofG Money Advice</a>
          </nav>
        )}
      </div>
    </footer>
  );
}
