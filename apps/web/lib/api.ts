// Own API only, through the same-origin /api/v1 rewrite (next.config.ts).
import { isResponseData, isSource } from "./response-shapes.ts";
import type { Assessment, Catalogue, CouncilResolution, Envelope, Facts, Mode, NextQuestion, Rule, SourceHealth } from "./types";

export type Result<T> =
  | { network: false; status: number; envelope: Envelope<T>; retryAfterSeconds?: number }
  | { network: true; invalid?: boolean }; // no response, or not our envelope: never fabricate one

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const onlyKeys = (value: Record<string, unknown>, keys: string[]) => Object.keys(value).every((key) => keys.includes(key));
const ERROR_CODES = new Set(["INVALID_REQUEST", "NOT_FOUND", "UNSUPPORTED_MEDIA_TYPE", "PAYLOAD_TOO_LARGE", "RATE_LIMITED", "UNAVAILABLE", "INTERNAL_ERROR", "ADAPTER_ERROR", "SOURCE_UNAVAILABLE", "RULE_CONFLICT"]);
const nullableString = (value: unknown) => value === null || typeof value === "string";

/** The shared six-field wire envelope, including fatal responses with null data. */
export function isEnvelope(value: unknown): value is Envelope<unknown> {
  if (!object(value) || !onlyKeys(value, ["data", "errors", "degraded", "provenance", "engine_version", "snapshot_id"]) || !("data" in value) || !(value.data === null || object(value.data))) return false;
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
        onlyKeys(e, ["code", "message", "details"]) &&
        typeof e.code === "string" && ERROR_CODES.has(e.code) &&
        typeof e.message === "string" &&
        Array.isArray(e.details) &&
        e.details.every((d) => object(d) && onlyKeys(d, ["path", "message"]) && typeof d.path === "string" && typeof d.message === "string"),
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

// The API rate-limits per client, never per payload (services/decision/rate_limit.py). Every
// request draws from a general bucket, and the expensive POSTs also draw from a shared stricter
// one. So a 429 on any expensive POST pauses all of them, and a 429 on a GET (general bucket
// empty) pauses everything. A POST's 429 can't say which bucket ran out, so GETs keep trying.
type Bucket = "general" | "post";
const EXPENSIVE_POSTS = new Set(["/assessments", "/questions/next", "/councils/resolve"]);
type Limit = { until: number; result: Extract<Result<unknown>, { network: false }> };
const rateLimits = new Map<Bucket, Limit>();
const bucketsFor = (path: string, post: boolean): Bucket[] =>
  post && EXPENSIVE_POSTS.has(path) ? ["general", "post"] : ["general"];

async function call<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<Result<T>> {
  const buckets = bucketsFor(path, body !== undefined);
  let limited: Limit | undefined;
  for (const limit of buckets.map((bucket) => rateLimits.get(bucket)))
    if (limit && limit.until > Date.now() && limit.until > (limited?.until ?? 0)) limited = limit;
  if (limited)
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
      rateLimits.set(buckets.at(-1)!, { until: Date.now() + result.retryAfterSeconds * 1000, result });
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

export const entitlements = (signal?: AbortSignal) => call<Catalogue>("/entitlements", undefined, signal);
export const rule = (id: string, signal?: AbortSignal) => call<Rule>(`/rules/${encodeURIComponent(id)}`, undefined, signal);
export const sourcesHealth = (signal?: AbortSignal) => call<SourceHealth>("/sources/health", undefined, signal);

/** The postcode travels only in this request body: never a URL, log or store (PRODUCT.md). */
export const resolveCouncil = (postcode: string, signal?: AbortSignal) =>
  call<CouncilResolution>("/councils/resolve", { postcode }, signal);
