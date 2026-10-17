"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { Icon } from "./Icon";
import s from "./shell.module.css";

// Native modal <dialog>: focus containment, Escape and focus return come from the browser.
export function Dialog({
  open,
  onClose,
  variant,
  labelledBy,
  role,
  width,
  children,
}: {
  open: boolean;
  onClose: () => void;
  variant: "drawer" | "modal";
  labelledBy: string;
  role?: "alertdialog";
  width?: number;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const d = ref.current!;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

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

export function CloseButton({ onClick, label = "Close" }: { onClick: () => void; label?: string }) {
  return (
    <button type="button" className={s.close} onClick={onClick} aria-label={label}>
      <Icon name="close" size={22} />
    </button>
  );
}
