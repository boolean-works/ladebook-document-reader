import AxeBuilder from "@axe-core/playwright"
import { expect, type Page } from "@playwright/test"

export const PAGES = ["/", "/demo", "/review", "/export", "/how-it-works"]

export async function noSidewaysScroll(page: Page) {
  const [sw, cw] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
  expect(sw, "page scrolls sideways").toBeLessThanOrEqual(cw)
}

/** Buttons, form controls and stand-alone links must be at least 44px tall; links inside sentences are exempt (WCAG 2.5.8 inline exception). */
export async function tapTargets(page: Page) {
  const small = await page.locator("body").evaluate((root) => {
    const out: string[] = []
    for (const el of root.querySelectorAll<HTMLElement>(
      "button, a, input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]), select, textarea, [role=button], [role=tab]",
    )) {
      const r = el.getBoundingClientRect()
      if (!r.width || !r.height) continue
      if (getComputedStyle(el).visibility === "hidden" || el.closest("[aria-hidden=true], [hidden]")) continue
      if (el.tagName === "A" && el.closest("p, li, td, dd, figcaption")) continue
      if (el.classList.contains("skip-link")) continue
      // Reshaped keeps a native <select> under its styled trigger; measure the visible trigger instead.
      if (el.tagName === "SELECT" && el.parentElement && el.parentElement.getBoundingClientRect().height >= 44) continue
      if (r.height < 44 - 0.5) out.push(`${el.tagName.toLowerCase()} "${(el.innerText || el.getAttribute("aria-label") || el.id).slice(0, 40)}" ${Math.round(r.width)}x${Math.round(r.height)}`)
    }
    return out
  })
  expect(small, "tap targets under 44px").toEqual([])
}

export async function audit(page: Page) {
  const wcag = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze()
  const structure = await new AxeBuilder({ page })
    .withRules(["heading-order", "empty-heading", "page-has-heading-one", "landmark-one-main", "region", "landmark-unique"])
    .analyze()
  const v = [...wcag.violations, ...structure.violations].map((x) => `${x.id}: ${x.nodes.map((n) => n.target.join(" ")).slice(0, 3).join(", ")}`)
  expect(v, "WCAG 2.2 AA and structural violations").toEqual([])
}

/** Read the 16 sample documents through the real API and wait for the four loads. */
export async function readSamples(page: Page) {
  await page.goto("/demo")
  await page.getByRole("button", { name: /^Read the sample set/ }).click()
  for (const l of ["ATL-24811", "ATL-24817", "ATL-24823", "ATL-24829"]) await expect(page.getByTestId(`load-${l}`)).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId("summary")).toContainText("16 documents · 4 loads · 1 ready, 2 on hold, 1 to check")
}
