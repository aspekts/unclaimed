"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef } from "react";
import { PlanPrint } from "@/components/PlanPrint";
import { PlanView } from "@/components/PlanView";
import { useStore } from "@/lib/store";

export default function PlanLayout({ children }: LayoutProps<"/plan">) {
  const { result } = useStore();
  const router = useRouter();
  // Set when the user leaves on purpose, so clearing the result doesn't also send them to the start.
  const exitTo = useRef<string | null>(null);

  // Results live only in memory: after a reload or an edit there is nothing to show.
  useEffect(() => {
    if (result?.data) return;
    if (exitTo.current) router.push(exitTo.current);
    else router.replace("/");
  }, [result, router]);

  /** Clear the plan (no stale results), then go to `href` instead of the start page. */
  const exit = useCallback((href: string, clear: () => void) => {
    exitTo.current = href;
    clear();
  }, []);

  if (!result?.data) return null;
  // The screen plan and its overlays never print; PlanPrint is the A4 document "Save as PDF" prints instead.
  return (
    <>
      <div className="no-print">
        <PlanView result={result} onExit={exit} />
        {children}
      </div>
      <PlanPrint result={result} />
    </>
  );
}
