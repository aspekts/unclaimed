/**
 * Public source shape — appears in API response envelopes (provenance[], sources[]).
 * All fields match the OpenAPI Source schema exactly.
 * Do not add internal-only fields here; use SourceManifestEntry instead.
 */
export interface Source {
  id: string;
  url: string;
  last_checked_at: string | null;
  verification: SourceVerification;
  badge: SourceBadge;
  effective_from?: string;
  effective_to?: string;
  licence?: string;
  role?: SourceRole;
}

/**
 * Internal manifest entry — never serialised into API responses.
 * Extends the public Source shape with provenance fields required for
 * two-person review and snapshot integrity checks.
 */
export interface SourceManifestEntry extends Source {
  publisher: string;
  jurisdiction: SourceJurisdiction;
  retrieved_at: string;
  hash: string;
  version: string;
  owner: string;
  reviewer: string;
  verification_status: ManifestVerificationStatus;
}

export type SourceVerification = "verified" | "unverified_check_before_build";

export type SourceBadge =
  | "model_estimate"
  | "curated_official_rule"
  | "stale"
  | "synthetic"
  | "conflict";

export type SourceRole =
  "calculation_provider" | "decision_data" | "freshness_only";

export type SourceJurisdiction = "UK" | "SCOTLAND" | "GLASGOW_CITY";

export type ManifestVerificationStatus =
  "reviewed" | "pending_review" | "stale";

/**
 * Per-source status entry in the GET /v1/sources/health response.
 */
export interface SourceHealthEntry {
  source_id: string;
  status: SourceStatus;
  checked_at: string | null;
  version: string | null;
}

export type SourceStatus = "available" | "stale" | "unavailable" | "unknown";

/**
 * Full GET /v1/sources/health response payload.
 */
export interface SourceHealthPayload {
  sources: SourceHealthEntry[];
}
