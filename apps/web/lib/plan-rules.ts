"use client";

// Lazy public rule lookup (GET /v1/rules/{id}), shared by the plan and the Why drawer.
// Rules are public reference data, so a session cache holds no household facts.
import { useEffect, useState } from "react";
import { rule } from "./api";
import type { Rule } from "./types";

export type RuleState = Rule | "unavailable";

const cache = new Map<string, Promise<RuleState>>();

function load(id: string) {
  let hit = cache.get(id);
  if (!hit) {
    hit = rule(id).then((res) => (!res.network && res.envelope.data) || "unavailable");
    // A failed lookup can be retried next time the rule is needed.
    hit.then((r) => r === "unavailable" && cache.delete(id));
    cache.set(id, hit);
  }
  return hit;
}

/** Loaded rules by ID; an ID is missing while it loads. */
export function useRules(ids: string[]) {
  const key = [...new Set(ids)].join(",");
  const [rules, setRules] = useState<Record<string, RuleState>>({});

  useEffect(() => {
    if (!key) return;
    let live = true;
    Promise.all(key.split(",").map((id) => load(id).then((r) => [id, r] as const))).then((entries) => {
      if (live) setRules(Object.fromEntries(entries));
    });
    return () => {
      live = false;
    };
  }, [key]);

  return rules;
}
