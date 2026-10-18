"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { PlanPrint } from "@/components/PlanPrint";
import { PlanView } from "@/components/PlanView";
import { useStore } from "@/lib/store";

export default function PlanLayout({ children }: LayoutProps<"/plan">) {
  const { result } = useStore();
  const router = useRouter();

  // Results live only in memory: after a reload or an edit there is nothing to show.
  useEffect(() => {
    if (!result?.data) router.replace("/");
  }, [result, router]);

  if (!result?.data) return null;
  // The screen plan and its overlays never print; PlanPrint is the A4 document "Save as PDF" prints instead.
  return (
    <>
      <div className="no-print">
        <PlanView result={result} />
        {children}
      </div>
      <PlanPrint result={result} />
    </>
  );
}
