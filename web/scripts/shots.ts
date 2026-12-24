/**
 * Screenshots and cover images, from a running site. Take them from the live site so the frames show its address.
 *   BASE_URL=https://ladebook-document-reader.vercel.app pnpm shots
 *   pnpm shots compose     (re-compose covers from existing screenshots)
 */
import { chromium, type Browser, type BrowserContextOptions, type Page } from "@playwright/test"
import { copyFile, mkdir } from "node:fs/promises"
import path from "node:path"
import { pathToFileURL } from "node:url"

const BASE = process.env.BASE_URL ?? "http://127.0.0.1:3990"
const HOST = "ladebook-document-reader.vercel.app"
const ROOT = process.cwd()
const REPO = path.resolve(ROOT, "..")
const OUT = path.join(REPO, "screenshots")
const UPWORK = path.join(REPO, "upwork")

async function go(page: Page, url: string) {
  await page.goto(BASE + url, { waitUntil: "domcontentloaded" })
  await page.waitForLoadState("networkidle").catch(() => {})
  await page.addStyleTag({ content: "nextjs-portal{display:none!important} *{caret-color:transparent!important}" })
  await page.evaluate(() => document.fonts.ready)
  await page.waitForTimeout(400)
}
const shot = async (page: Page, name: string) => {
  await page.mouse.move(0, 0)
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
  await page.waitForTimeout(300)
  await page.screenshot({ path: path.join(OUT, `${name}.png`) })
  console.log("  ✓", name)
}
async function scrollTo(page: Page, selector: string, offset = 24) {
  await page.locator(selector).first().evaluate((el, o) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - o), offset)
  await page.waitForTimeout(400)
}
async function readSamples(page: Page) {
  await go(page, "/demo")
  await page.getByRole("button", { name: /^Read the sample set/ }).click()
  await page.getByTestId("load-ATL-24829").waitFor({ timeout: 60_000 })
  await page.waitForTimeout(600)
}
async function imagesReady(page: Page) {
  await page.waitForFunction(() => [...document.querySelectorAll(".stage img")].every((i) => (i as HTMLImageElement).complete))
  await page.waitForTimeout(400)
}

async function desktop(browser: Browser) {
  console.log("desktop")
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, reducedMotion: "reduce" })
  const page = await ctx.newPage()
  await go(page, "/")
  await shot(page, "desktop-home")
  await readSamples(page)
  await scrollTo(page, '[data-testid="load-ATL-24817"]', 24)
  await shot(page, "desktop-board")
  await go(page, "/document?d=inv-24817&f=detention")
  await imagesReady(page)
  await scrollTo(page, "h1", 150)
  await shot(page, "desktop-document")
  await go(page, "/review")
  await imagesReady(page)
  await scrollTo(page, '[data-testid="queue-inv-24823"]', 24)
  await shot(page, "desktop-review")
  await scrollTo(page, '[data-testid="queue-pod-24829"]', 24)
  await shot(page, "desktop-review-photo")
  await go(page, "/export")
  await shot(page, "desktop-export")
  await go(page, "/how-it-works")
  await scrollTo(page, "#confidence", 24)
  await shot(page, "desktop-how")
  await ctx.close()
}

const phoneCtx: BrowserContextOptions = {
  viewport: { width: 390, height: 844 },
  deviceScaleFactor: 3,
  isMobile: true,
  hasTouch: true,
  reducedMotion: "reduce",
  userAgent:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
}

async function mobile(browser: Browser) {
  console.log("mobile")
  const ctx = await browser.newContext(phoneCtx)
  const page = await ctx.newPage()
  await go(page, "/")
  await shot(page, "mobile-home")
  await readSamples(page)
  await scrollTo(page, '[data-testid="load-ATL-24817"]', 12)
  await shot(page, "mobile-board")
  await go(page, "/document?d=inv-24817&f=detention")
  await imagesReady(page)
  await scrollTo(page, 'li[data-key="detention"]', 12)
  await shot(page, "mobile-document")
  await go(page, "/review")
  await imagesReady(page)
  await scrollTo(page, '[data-testid="queue-pod-24829"]', 12)
  await shot(page, "mobile-review")
  await ctx.close()
}

async function compose(browser: Browser) {
  console.log("compose")
  const html = pathToFileURL(path.join(ROOT, "scripts", "cover.html")).href
  const frame = (shot: string, code: string, title: string, sub: string, out: string, url: string) => ({
    mode: "frame",
    out: path.join(UPWORK, out),
    w: 1600,
    h: 1200,
    q: { shot, code, title, sub, url: `${HOST}${url}` },
  })
  const jobs: { mode: string; out: string; w: number; h: number; q?: Record<string, string> }[] = [
    { mode: "cover", out: path.join(OUT, "cover.png"), w: 1600, h: 1200 },
    { mode: "og", out: path.join(ROOT, "public", "og.png"), w: 1200, h: 630 },
    frame(
      "desktop-board",
      "02",
      "Four documents per load, checked against each other",
      "Rate confirmation, bill of lading, proof of delivery and carrier invoice. The sample set: one load ready to pay, a $175 detention charge with no approval number held, two pallets short held, a mistyped load number flagged.",
      "02-board.png",
      "/demo",
    ),
    frame(
      "desktop-document",
      "03",
      "Every value boxed on the page, with how sure the reader is",
      "Click a value and its box lights up on the document. Each one lists why it scored what it did: which template read it, whether it parsed, whether the totals add up.",
      "03-document.png",
      "/document",
    ),
    frame(
      "desktop-review",
      "04",
      "Anything under 90% waits for a person, shown as printed",
      "An invoice layout with no template is read by its labels and every value goes to review, each with a close-up of where it came from. Typed corrections go through the same tidy-up rules.",
      "04-review.png",
      "/review",
    ),
    frame(
      "desktop-review-photo",
      "05",
      "A photographed delivery receipt, typed in beside the image",
      "No text layer, so with Claude switched off nothing is guessed. Once the values are in, the receipt files under its load and the checks run again.",
      "05-photo.png",
      "/review",
    ),
    {
      mode: "phones",
      out: path.join(UPWORK, "06-mobile.png"),
      w: 1600,
      h: 1200,
      q: {
        shots: "mobile-board,mobile-document,mobile-review",
        code: "06",
        title: "Works on a phone, at the dock or in the cab",
        sub: "The load board, a value checked against its close-up, and the review queue, at 390px with 44px tap targets and no sideways scrolling.",
      },
    },
    frame(
      "desktop-how",
      "07",
      "The scoring rules are on the page, not in a black box",
      "Template, labels or Claude: which reader ran is labelled on every document, and the confidence formula is published. CSV export for any TMS; a Google Sheets adapter is built but switched off.",
      "07-rules.png",
      "/how-it-works",
    ),
  ]
  for (const job of jobs) {
    const ctx = await browser.newContext({ viewport: { width: job.w, height: job.h }, deviceScaleFactor: 1 })
    const page = await ctx.newPage()
    await page.goto(`${html}?${new URLSearchParams({ mode: job.mode, ...(job.q ?? {}) })}`)
    await page.evaluate(() => document.fonts.ready)
    await page.waitForFunction(() => [...document.images].every((i) => i.complete))
    await page.waitForTimeout(500)
    await page.screenshot({ path: job.out })
    await ctx.close()
    console.log("  ✓", path.relative(REPO, job.out))
  }
  await copyFile(path.join(OUT, "cover.png"), path.join(UPWORK, "01-cover.png"))
}

async function main() {
  const only = process.argv[2]
  await mkdir(OUT, { recursive: true })
  await mkdir(UPWORK, { recursive: true })
  const browser = await chromium.launch()
  if (!only || only === "screens") {
    await desktop(browser)
    await mobile(browser)
  }
  if (!only || only === "compose") await compose(browser)
  await browser.close()
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
