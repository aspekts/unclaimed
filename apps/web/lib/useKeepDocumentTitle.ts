"use client";

import { useEffect } from "react";

/** Next's streamed navigation metadata can arrive after the page's title effect. */
export function useKeepDocumentTitle(title: string, hasErrors = false) {
  useEffect(() => {
    const expected = document.title;
    const observer = new MutationObserver(() => {
      if (document.title !== expected) document.title = expected;
    });
    observer.observe(document.head, { childList: true, subtree: true, characterData: true });
    return () => observer.disconnect();
  }, [title, hasErrors]);
}
