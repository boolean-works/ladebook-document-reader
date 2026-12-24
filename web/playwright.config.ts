import { defineConfig, devices } from "@playwright/test"

/**
 * Local:  LADEBOOK_API_URL=http://127.0.0.1:8790 pnpm build && pnpm test:e2e
 *         (starts the Python API on :8790 and the site on :3990; the site's /api/* is proxied to the API)
 * Live:   BASE_URL=https://ladebook-document-reader.vercel.app pnpm test:e2e
 */
const live = process.env.BASE_URL
const baseURL = live ?? "http://127.0.0.1:3990"

export default defineConfig({
  testDir: "tests",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: true,
  workers: live ? 4 : undefined,
  retries: 0,
  reporter: [["list"]],
  use: { baseURL, trace: "retain-on-failure" },
  webServer: live
    ? undefined
    : [
        {
          command: "cd ../api && uv run uvicorn app.main:app --port 8790",
          url: "http://127.0.0.1:8790/health",
          reuseExistingServer: true,
          timeout: 60_000,
          env: { VIRTUAL_ENV: "" },
        },
        { command: "pnpm exec next start -p 3990 -H 127.0.0.1", url: baseURL, reuseExistingServer: true, timeout: 60_000 },
      ],
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "mobile", use: { ...devices["Pixel 7"], viewport: { width: 360, height: 780 } } },
  ],
})
