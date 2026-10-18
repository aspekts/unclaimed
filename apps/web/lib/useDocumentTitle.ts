"use client";

import { useEffect } from "react";

// One title per route (WCAG 2.4.2). Prefix "Error: " while a form shows errors.
export function useDocumentTitle(title: string, hasErrors = false) {
  useEffect(() => {
    const page = title ? `${title} – Unclaimed` : "Unclaimed";
    document.title = hasErrors ? `Error: ${page}` : page;
  }, [title, hasErrors]);
}
