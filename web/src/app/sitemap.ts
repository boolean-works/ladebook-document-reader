import type { MetadataRoute } from "next"

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", "/demo", "/review", "/export", "/how-it-works"].map((p) => ({
    url: `https://ladebook-document-reader.vercel.app${p}`,
    changeFrequency: "monthly" as const,
    priority: p ? 0.7 : 1,
  }))
}
