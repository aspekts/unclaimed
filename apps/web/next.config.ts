import type { NextConfig } from "next";

// The API has no CORS and the browser must not call providers directly, so the
// browser only talks to this origin and Next proxies /api/v1/* to the Python service.
const api = process.env.UNCLAIMED_API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${api}/v1/:path*` }];
  },
};

export default nextConfig;
