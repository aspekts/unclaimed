"use client";

import { useState, type SetStateAction } from "react";
import type { FieldError } from "./facts";
import { stepErrors } from "./request-errors";
import { useStore } from "./store";

/** Seed once on arrival; changing a control clears its transient API error too. */
export function useStepErrors(step: string, field?: string) {
  const { linkedErrors, setLinkedErrors } = useStore();
  const [errors, setLocalErrors] = useState(() => stepErrors(linkedErrors, step, field));
  const setErrors = (action: SetStateAction<FieldError[]>) => {
    const next = typeof action === "function" ? action(errors) : action;
    setLocalErrors(next);
    setLinkedErrors(linkedErrors.filter((e) => e.step !== step || (field && e.field !== field)
      || next.some((n) => n.field === e.field)));
  };
  return [errors, setErrors] as const;
}
