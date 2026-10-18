// Own API only, through the same-origin /api/v1 rewrite (next.config.ts).
import { isResponseData, isSource } from "./response-shapes.ts";
import type { Assessment, Catalogue, Envelope, Facts, Mode, NextQuestion, Rule, SourceHealth } from "./types";

export type Result<T> =
  | { network: false; status: number; envelope: Envelope<T>; retryAfterSeconds?: number }
  | { network: true; invalid?: boolean }; // no response, or not our envelope: never fabricate one

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const nullableString = (value: unknown) => value === null || typeof value === "string";

/** The shared six-field wire envelope, including fatal responses with null data. */
export function isEnvelope(value: unknown): value is Envelope<unknown> {
  if (!object(value) || !("data" in value) || !(value.data === null || object(value.data))) return false;
  if (
    typeof value.degraded !== "boolean" ||
    !nullableString(value.engine_version) ||
    !nullableString(value.snapshot_id)
  )
    return false;
  if (
    !Array.isArray(value.errors) ||
    !value.errors.every(
      (e) =>
        object(e) &&
        typeof e.code === "string" &&
        typeof e.message === "string" &&
        Array.isArray(e.details) &&
        e.details.every((d) => object(d) && typeof d.path === "string" && typeof d.message === "string"),
    )
  )
    return false;
  if (!Array.isArray(value.provenance) || !value.provenance.every(isSource)) return false;
  return true;
}

/** Only integer delta-seconds are supported; missing/invalid headers imply no invented wait. */
export function parseRetryAfter(value: string | null): number | undefined {
  if (value === null || !/^\d+$/.test(value.trim())) return undefined;
  const seconds = Number(value.trim());
  return Number.isSafeInteger(seconds) ? seconds : undefined;
}

const rateLimits = new Map<string, { until: number; result: Extract<Result<unknown>, { network: false }> }>();

async function call<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<Result<T>> {
  const limited = rateLimits.get(path);
  if (limited && limited.until > Date.now())
    return { ...limited.result, retryAfterSeconds: Math.ceil((limited.until - Date.now()) / 1000) } as Result<T>;
  try {
    const res = await fetch(`/api/v1${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
      signal,
    });
    let envelope: unknown;
    try {
      envelope = await res.json();
    } catch {
      return res.ok ? { network: true, invalid: true } : { network: true };
    }
    if (!isEnvelope(envelope) || (envelope.data !== null && !isResponseData(path, envelope.data)))
      return res.ok ? { network: true, invalid: true } : { network: true };
    const result = {
      network: false as const,
      status: res.status,
      envelope: envelope as Envelope<T>,
      ...(res.status === 429 ? { retryAfterSeconds: parseRetryAfter(res.headers.get("Retry-After")) } : {}),
    };
    if (result.retryAfterSeconds !== undefined && result.retryAfterSeconds > 0)
      rateLimits.set(path, { until: Date.now() + result.retryAfterSeconds * 1000, result });
    return result;
  } catch (e) {
    if (signal?.aborted) throw e;
    return { network: true };
  }
}

export const today = () => new Date().toISOString().slice(0, 10);

export const nextQuestion = (mode: Mode, facts: Facts, skipped: string[], signal?: AbortSignal) =>
  call<NextQuestion>(
    "/questions/next",
    { assessment_date: today(), mode, facts, skipped_question_ids: skipped },
    signal,
  );

export const assess = (mode: Mode, facts: Facts, signal?: AbortSignal) =>
  call<Assessment>(
    "/assessments",
    { assessment_date: today(), mode, facts, consent_hosted_calculation: false },
    signal,
  );

export const entitlements = () => call<Catalogue>("/entitlements");
export const rule = (id: string) => call<Rule>(`/rules/${encodeURIComponent(id)}`);
export const sourcesHealth = () => call<SourceHealth>("/sources/health");
