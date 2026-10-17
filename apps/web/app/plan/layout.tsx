"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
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
  return (
    <>
      <PlanView result={result} />
      {children}
    </>
  );
}
