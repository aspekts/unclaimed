import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  toContentApiUrl,
  toSourceId,
  fetchGovUkFreshness,
  fetchAllGovUkFreshness,
  freshnessResultToSource,
} from "../adapters/gov-uk-freshness.ts";

describe("toContentApiUrl", () => {
  it("converts a GOV.UK page URL to a Content API URL", () => {
    assert.equal(
      toContentApiUrl("https://www.gov.uk/universal-credit/eligibility"),
      "https://www.gov.uk/api/content/universal-credit/eligibility",
    );
  });

  it("converts a root GOV.UK page URL", () => {
    assert.equal(
      toContentApiUrl("https://www.gov.uk/universal-credit"),
      "https://www.gov.uk/api/content/universal-credit",
    );
  });

  it("returns null for mygov.scot URLs", () => {
    assert.equal(
      toContentApiUrl("https://www.mygov.scot/scottish-child-payment"),
      null,
    );
  });

  it("returns null for legislation.gov.uk URLs", () => {
    assert.equal(
      toContentApiUrl(
        "https://www.legislation.gov.uk/ssi/2021/249/regulation/20",
      ),
      null,
    );
  });

  it("returns null for malformed URLs", () => {
    assert.equal(toContentApiUrl("not-a-url"), null);
  });
});

describe("toSourceId", () => {
  it("derives a stable ID from a GOV.UK URL", () => {
    assert.equal(
      toSourceId("https://www.gov.uk/universal-credit/eligibility"),
      "govuk-universal-credit-eligibility",
    );
  });

  it("handles a single-segment path", () => {
    assert.equal(
      toSourceId("https://www.gov.uk/lifetime-isa"),
      "govuk-lifetime-isa",
    );
  });

  it("returns govuk-unknown for malformed URLs", () => {
    assert.equal(toSourceId("not-a-url"), "govuk-unknown");
  });
});

describe("fetchGovUkFreshness", () => {
  it("returns public_updated_at on a successful response", async () => {
    const mockFetch = async () =>
      new Response(
        JSON.stringify({ public_updated_at: "2026-09-01T10:00:00Z" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );

    const result = await fetchGovUkFreshness(
      "https://www.gov.uk/universal-credit/eligibility",
      mockFetch as typeof fetch,
    );

    assert.equal(result.public_updated_at, "2026-09-01T10:00:00Z");
    assert.equal(result.url, "https://www.gov.uk/universal-credit/eligibility");
    assert.equal(result.error, undefined);
  });

  it("returns null public_updated_at and an error on non-200", async () => {
    const mockFetch = async () => new Response(null, { status: 503 });

    const result = await fetchGovUkFreshness(
      "https://www.gov.uk/universal-credit/eligibility",
      mockFetch as typeof fetch,
    );

    assert.equal(result.public_updated_at, null);
    assert.match(result.error ?? "", /503/);
  });

  it("returns null and an error when fetch throws — never rethrows", async () => {
    const mockFetch = async () => {
      throw new Error("network failure");
    };

    const result = await fetchGovUkFreshness(
      "https://www.gov.uk/universal-credit/eligibility",
      mockFetch as typeof fetch,
    );

    assert.equal(result.public_updated_at, null);
    assert.equal(result.error, "network failure");
  });

  it("returns null for a non-GOV.UK URL without calling fetch", async () => {
    const mockFetch = async () => {
      throw new Error("should not be called");
    };

    const result = await fetchGovUkFreshness(
      "https://www.mygov.scot/scottish-child-payment",
      mockFetch as typeof fetch,
    );

    assert.equal(result.public_updated_at, null);
    assert.ok(result.error?.includes("Not a GOV.UK URL"));
  });
});

describe("fetchAllGovUkFreshness", () => {
  it("fetches all URLs in parallel and returns one result per URL", async () => {
    const mockFetch = async (url: string) =>
      new Response(
        JSON.stringify({ public_updated_at: "2026-09-01T10:00:00Z" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );

    const urls = [
      "https://www.gov.uk/universal-credit/eligibility",
      "https://www.gov.uk/lifetime-isa",
    ];

    const results = await fetchAllGovUkFreshness(
      urls,
      mockFetch as typeof fetch,
    );

    assert.equal(results.length, 2);
    assert.equal(results[0].url, urls[0]);
    assert.equal(results[1].url, urls[1]);
  });

  it("does not throw when one URL fails", async () => {
    const mockFetch = async (url: RequestInfo | URL) => {
      if (String(url).includes("lifetime-isa")) {
        throw new Error("timeout");
      }
      return new Response(
        JSON.stringify({ public_updated_at: "2026-09-01T10:00:00Z" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    const results = await fetchAllGovUkFreshness(
      [
        "https://www.gov.uk/universal-credit/eligibility",
        "https://www.gov.uk/lifetime-isa",
      ],
      mockFetch as typeof fetch,
    );

    assert.equal(results[0].error, undefined);
    assert.equal(results[1].error, "timeout");
    assert.equal(results[1].public_updated_at, null);
  });
});

describe("freshnessResultToSource", () => {
  it("maps a successful result to a Source with role freshness_only", () => {
    const source = freshnessResultToSource({
      url: "https://www.gov.uk/universal-credit/eligibility",
      public_updated_at: "2026-09-01T10:00:00Z",
      fetched_at: "2026-10-17T12:00:00Z",
    });

    assert.equal(source.id, "govuk-universal-credit-eligibility");
    assert.equal(source.role, "freshness_only");
    assert.equal(source.badge, "curated_official_rule");
    assert.equal(source.last_checked_at, "2026-10-17T12:00:00Z");
  });

  it("uses stale badge when result has an error", () => {
    const source = freshnessResultToSource({
      url: "https://www.gov.uk/universal-credit/eligibility",
      public_updated_at: null,
      fetched_at: "2026-10-17T12:00:00Z",
      error: "GOV.UK Content API returned 503",
    });

    assert.equal(source.badge, "stale");
    assert.equal(source.role, "freshness_only");
  });
});
