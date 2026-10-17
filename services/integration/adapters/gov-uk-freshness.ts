import type { Source } from "../manifest.ts";

const GOV_UK_ORIGIN = "https://www.gov.uk";
const GOV_UK_CONTENT_API = "https://www.gov.uk/api/content";

/** Minimal shape we care about from the GOV.UK Content API response. */
interface GovUkContentApiResponse {
  public_updated_at: string;
}

export interface FreshnessResult {
  url: string;
  public_updated_at: string | null;
  fetched_at: string;
  error?: string;
}

/**
 * Returns the Content API URL for a GOV.UK page URL, or null if the URL
 * is not on www.gov.uk (mygov.scot and legislation.gov.uk are not covered).
 */
export function toContentApiUrl(pageUrl: string): string | null {
  let parsed: URL;
  try {
    parsed = new URL(pageUrl);
  } catch {
    return null;
  }
  if (parsed.origin !== GOV_UK_ORIGIN) return null;
  return `${GOV_UK_CONTENT_API}${parsed.pathname}`;
}

/**
 * Fetches the GOV.UK Content API for a single page and returns its
 * public_updated_at timestamp. Never throws — returns error string on failure.
 * Outage must not block assessment (ADR-0007 / data-sources.md).
 */
export async function fetchGovUkFreshness(
  pageUrl: string,
  fetchFn: typeof fetch = fetch,
): Promise<FreshnessResult> {
  const fetched_at = new Date().toISOString();
  const apiUrl = toContentApiUrl(pageUrl);

  if (apiUrl === null) {
    return {
      url: pageUrl,
      public_updated_at: null,
      fetched_at,
      error: "Not a GOV.UK URL — freshness unavailable",
    };
  }

  try {
    const response = await fetchFn(apiUrl, {
      headers: { Accept: "application/json" },
      signal: AbortSignal.timeout(5000),
    });

    if (!response.ok) {
      return {
        url: pageUrl,
        public_updated_at: null,
        fetched_at,
        error: `GOV.UK Content API returned ${response.status}`,
      };
    }

    const body = (await response.json()) as GovUkContentApiResponse;
    const public_updated_at = body.public_updated_at ?? null;

    return { url: pageUrl, public_updated_at, fetched_at };
  } catch (err) {
    return {
      url: pageUrl,
      public_updated_at: null,
      fetched_at,
      error: err instanceof Error ? err.message : "Unknown fetch error",
    };
  }
}

/**
 * Fetches freshness for multiple GOV.UK pages in parallel.
 * Non-GOV.UK URLs are silently skipped (returned with error, not thrown).
 */
export async function fetchAllGovUkFreshness(
  pageUrls: string[],
  fetchFn: typeof fetch = fetch,
): Promise<FreshnessResult[]> {
  return Promise.all(pageUrls.map((url) => fetchGovUkFreshness(url, fetchFn)));
}

/**
 * Converts a FreshnessResult into the public Source shape for use in
 * response envelopes. The badge is always "curated_official_rule" and
 * the role is always "freshness_only" — never a decision-changing source.
 */
export function freshnessResultToSource(result: FreshnessResult): Source {
  return {
    id: toSourceId(result.url),
    url: result.url,
    last_checked_at: result.fetched_at,
    verification: "unverified_check_before_build",
    badge: result.error ? "stale" : "curated_official_rule",
    role: "freshness_only",
  };
}

/**
 * Derives a stable source ID from a GOV.UK page URL.
 * e.g. "https://www.gov.uk/universal-credit/eligibility" → "govuk-universal-credit-eligibility"
 */
export function toSourceId(pageUrl: string): string {
  try {
    const { pathname } = new URL(pageUrl);
    const slug = pathname.replace(/^\//, "").replace(/\//g, "-");
    return `govuk-${slug}`;
  } catch {
    return "govuk-unknown";
  }
}
