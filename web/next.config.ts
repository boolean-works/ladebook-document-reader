import type { NextConfig } from "next"

/** Ladebook's Python API. The browser only talks to this site's /api/*, which is proxied there. */
const API = process.env.LADEBOOK_API_URL ?? "https://ladebook-document-reader-api.vercel.app"

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  transpilePackages: ["reshaped"],
  experimental: { optimizePackageImports: ["reshaped"] },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/:path*` }]
  },
}

export default nextConfig
