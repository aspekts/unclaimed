// Own API only, through the same-origin /api/v1 rewrite (next.config.ts).
import type { Assessment, Catalogue, Envelope, Facts, Mode, NextQuestion, Rule, SourceHealth } from "./types";

export type Result<T> =
  | { network: false; status: number; envelope: Envelope<T> }
  | { network: true }; // no response, or not our envelope: never fabricate one

async function call<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<Result<T>> {
  try {
    const res = await fetch(`/api/v1${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
      signal,
    });
    const envelope = (await res.json()) as Envelope<T>;
    if (!envelope || !Array.isArray(envelope.errors)) return { network: true };
    return { network: false, status: res.status, envelope };
  } catch (e) {
    if (signal?.aborted) throw e;
    return { network: true };
  }
}

export const today = () => new Date().toISOString().slice(0, 10);

export const nextQuestion = (mode: Mode, facts: Facts, skipped: string[], signal?: AbortSignal) =>
  call<NextQuestion>("/questions/next", { assessment_date: today(), mode, facts, skipped_question_ids: skipped }, signal);

export const assess = (mode: Mode, facts: Facts, signal?: AbortSignal) =>
  call<Assessment>("/assessments", { assessment_date: today(), mode, facts, consent_hosted_calculation: false }, signal);

export const entitlements = () => call<Catalogue>("/entitlements");
export const rule = (id: string) => call<Rule>(`/rules/${encodeURIComponent(id)}`);
export const sourcesHealth = () => call<SourceHealth>("/sources/health");
