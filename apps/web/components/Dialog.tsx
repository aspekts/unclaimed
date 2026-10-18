"use client";

import { useEffect, useEffectEvent, useRef, type ReactNode } from "react";
import { Icon } from "./Icon";
import s from "./shell.module.css";

// Native modal <dialog>: focus containment and Escape come from the browser.
// Focus return is ours: route-based overlays unmount instead of closing, and the
// browser only restores focus on close(). Every close path ends here.
export function Dialog({
  open,
  onClose,
  variant,
  labelledBy,
  role,
  width,
  returnFocus,
  children,
}: {
  open: boolean;
  onClose: () => void;
  variant: "drawer" | "modal";
  labelledBy: string;
  role?: "alertdialog";
  width?: number;
  /** Where focus goes if the opener is gone, e.g. after arriving by browser history. */
  returnFocus?: () => HTMLElement | null;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  // Who opened it, captured once per opening. Null after close, so a later unmount does nothing.
  const opener = useRef<{ el: HTMLElement | null; fallback?: () => HTMLElement | null } | null>(null);

  // Reads the returnFocus passed at the moment of opening without making it an effect dependency.
  const captureOpener = useEffectEvent(() => {
    const active = document.activeElement;
    opener.current = { el: active instanceof HTMLElement && active !== document.body ? active : null, fallback: returnFocus };
  });

  useEffect(() => {
    const d = ref.current!;
    if (open && !d.open) {
      captureOpener();
      d.showModal();
      // React's autoFocus runs before showModal, which would then move focus to the first control.
      d.querySelector<HTMLElement>("[data-autofocus]")?.focus();
    }
    if (!open && d.open) {
      d.close();
      restore(opener);
    }
  }, [open]);

  // A route-based overlay unmounts while open (X, footer, Escape, backdrop and browser Back all
  // navigate away). Strict Mode's rehearsal leaves the element in the document, so it's skipped.
  useEffect(() => {
    const d = ref.current!;
    return () => {
      if (!d.isConnected) restore(opener);
    };
  }, []);

  return (
    <dialog
      ref={ref}
      role={role}
      aria-labelledby={labelledBy}
      className={variant === "drawer" ? s.drawer : s.modal}
      style={width ? { width: `min(${width}px, calc(100% - 32px))` } : undefined}
      onClose={onClose}
      // A click whose target is the <dialog> itself landed on the backdrop.
      onClick={(e) => e.target === ref.current && onClose()}
    >
      {open && children}
    </dialog>
  );
}

function restore(opener: { current: { el: HTMLElement | null; fallback?: () => HTMLElement | null } | null }) {
  const o = opener.current;
  if (!o) return;
  opener.current = null;
  const target = o.el?.isConnected ? o.el : o.fallback?.();
  // preventScroll keeps the page where it was when the overlay opened.
  target?.focus({ preventScroll: true });
}

export function CloseButton({ onClick, label = "Close" }: { onClick: () => void; label?: string }) {
  return (
    <button type="button" className={s.close} onClick={onClick} aria-label={label}>
      <Icon name="close" size={22} />
    </button>
  );
}
