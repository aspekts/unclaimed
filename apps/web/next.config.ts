import type { NextConfig } from "next";
import { PHASE_PRODUCTION_BUILD } from "next/constants";

// The API has no CORS and the browser must not call providers directly, so the
// browser only talks to this origin and Next proxies /api/v1/* to the Python service.
// The rewrite is baked into the build output, so a production build must name the API
// explicitly; only `next dev` falls back to a local service.
function apiOrigin(phase: string): string {
  const configured = process.env.UNCLAIMED_API_URL?.trim();
  if (!configured) {
    if (phase === PHASE_PRODUCTION_BUILD)
      throw new Error(
        "UNCLAIMED_API_URL is not set. A production build would proxy /api/v1 to localhost. " +
          "Set it to the API origin, e.g. UNCLAIMED_API_URL=http://localhost:8000 npm run build.",
      );
    return "http://localhost:8000";
  }
  const protocol = URL.canParse(configured) ? new URL(configured).protocol : "";
  if (protocol !== "http:" && protocol !== "https:")
    throw new Error(`UNCLAIMED_API_URL must be an http(s) URL, got "${configured}".`);
  return configured.replace(/\/+$/, "");
}

export default function config(phase: string): NextConfig {
  const api = apiOrigin(phase);
  return {
    // Self-contained server for the container image (apps/web/Dockerfile).
    output: "standalone",
    async rewrites() {
      return [
        { source: "/api/docs", destination: `${api}/docs` },
        { source: "/api/redoc", destination: `${api}/redoc` },
        { source: "/api/openapi.json", destination: `${api}/openapi.json` },
        { source: "/api/v1/:path*", destination: `${api}/v1/:path*` },
      ];
    },
  };
}
