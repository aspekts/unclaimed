"use client";

import { useEffect, useRef, useState } from "react";
import { stepErrors } from "./request-errors";
import { useStore } from "./store";

/** Consume linked errors once; the mounted step owns its inline messages. */
export function useStepErrors(step: string, field?: string) {
  const { linkedErrors, setLinkedErrors } = useStore();
  const [errors, setErrors] = useState(() => stepErrors(linkedErrors, step, field));
  const seeded = useRef(false);
  useEffect(() => {
    if (seeded.current) return;
    seeded.current = true;
    if (linkedErrors.some((e) => e.step === step && (!field || e.field === field))) {
      setLinkedErrors(linkedErrors.filter((e) => e.step !== step || (field && e.field !== field)));
    }
  }, [linkedErrors, setLinkedErrors, step, field]);
  return [errors, setErrors] as const;
}
