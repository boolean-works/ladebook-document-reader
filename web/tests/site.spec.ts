import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { expect, test } from "@playwright/test"
import { audit, noSidewaysScroll, PAGES, readSamples, tapTargets } from "./helpers"

const sample = (name: string) => fileURLToPath(new URL(`../../api/samples/${name}`, import.meta.url))

for (const path of PAGES) {
  test(`${path}: one h1, footer, no sideways scroll, 44px targets, WCAG 2.2 AA (with the sample set read)`, async ({ page }) => {
    if (path !== "/" && path !== "/how-it-works") await readSamples(page)
    await page.goto(path)
    await expect(page.locator("h1")).toHaveCount(1)
    await expect(page.getByText("Ladebook is a Boolean Works product")).toBeVisible()
    await expect(page.getByText("Business details shown are sample content.")).toBeVisible()
    if (path === "/review") await expect(page.getByTestId("queue-count")).toContainText("15 values to check on 2 documents")
    await noSidewaysScroll(page)
    await tapTargets(page)
    await audit(page)
  })
}

test("/document: the viewer passes the same checks with a field open", async ({ page }) => {
  await readSamples(page)
  await page.goto("/document?d=inv-24823&f=total")
  await expect(page.locator("h1")).toContainText("Carrier invoice")
  await expect(page.getByText("Labels only (no template)").first()).toBeVisible()
  await expect(page.getByTestId("page-1").locator("img")).toBeVisible()
  await noSidewaysScroll(page)
  await tapTargets(page)
  await audit(page)
})

test("the sample set: one load ready, the $175 detention without approval held, short pallets held, the typo and factoring flagged", async ({ page }) => {
  await readSamples(page)
  await expect(page.getByTestId("load-ATL-24811")).toContainText("Ready to pay $2,060.00")
  const held = page.getByTestId("load-ATL-24817")
  await expect(held).toContainText("$175.00 over the agreed rate")
  await expect(held).toContainText("detention $175.00, which the rate confirmation allows only with an approval number on the invoice")
  await expect(held).toContainText("Billed$1,765.00")
  await expect(page.getByTestId("load-ATL-24823")).toContainText("2 pallets short")
  const typo = page.getByTestId("load-ATL-24829")
  await expect(typo).toContainText("The carrier invoice says ATL-24892")
  await expect(typo).toContainText("Payable to Pinecone Ledger Factoring, not the carrier")
  await expect(typo).toContainText("Proof of delivery: missing")
  await expect(page.getByText("Not matched to a load")).toBeVisible()
  // Which reader ran is labelled on every document.
  await expect(page.getByText("Labels only (no template)")).toBeVisible()
  await expect(page.getByText("Not read: type it in")).toBeVisible()
})

test("a finding links to the value on the page, and clicking a field highlights its box", async ({ page }) => {
  await readSamples(page)
  await page.getByTestId("load-ATL-24817").getByRole("link", { name: "Invoice: Detention" }).click()
  await expect(page).toHaveURL(/\/document\?d=inv-24817&f=detention$/)
  await expect(page.locator('.box[data-key="detention"]')).toHaveAttribute("data-active", "true")
  await expect(page.locator('li[data-key="detention"]')).toContainText("$175.00")
  await expect(page.locator('li[data-key="detention"]')).toContainText("Valid amount")
  await expect(page.locator('li[data-key="detention"]').getByRole("img", { name: "Detention as printed on the page" })).toBeVisible()
  await page.locator('li[data-key="total"]').getByRole("button").first().click()
  await expect(page.locator('.box[data-key="total"]')).toHaveAttribute("data-active", "true")
  await expect(page.locator('.box[data-key="detention"]')).toHaveAttribute("data-active", "false")
  await expect(page.locator('li[data-key="total"]')).toContainText("Equals linehaul + fuel surcharge + detention")
})

test("review: typing in the photographed receipt files it under ATL-24829 and the checks run again", async ({ page }) => {
  await readSamples(page)
  await page.goto("/review")
  const card = page.getByTestId("queue-pod-24829")
  await expect(card.locator("img")).toBeVisible()
  const values: [string, string][] = [
    ["load_number", "ATL-24829"],
    ["delivered_date", "03/04/2027"],
    ["pieces_received", "18"],
    ["exceptions", "none"],
    ["receiver_name", "R. Whitfield"],
  ]
  for (const [key, value] of values) {
    const f = card.locator(`[data-field="${key}"]`)
    await f.getByRole("textbox").fill(value)
    await f.getByRole("button", { name: "Save value" }).click()
    await expect(f).toHaveCount(0)
  }
  const sig = card.locator('[data-field="receiver_signed"]')
  await sig.locator("select").selectOption("signed")
  await sig.getByRole("button", { name: "Save value" }).click()
  await expect(card).toHaveCount(0)
  await expect(page.getByTestId("queue-count")).toContainText("9 values to check on 1 document")
  await page.goto("/demo")
  const load = page.getByTestId("load-ATL-24829")
  await expect(load).not.toContainText("Proof of delivery: missing")
  await expect(load).toContainText("18 of 18 pallets delivered")
  await expect(page.getByText("Not matched to a load")).toHaveCount(0)
})

test("review: a typed value is tidied by the same rules, and a bad one is refused", async ({ page }) => {
  await readSamples(page)
  await page.goto("/review")
  const card = page.getByTestId("queue-inv-24823")
  await expect(card.getByTestId("field-crop")).toHaveCount(9)
  const total = card.locator('[data-field="total"]')
  await total.getByRole("textbox").fill("next tuesday")
  await total.getByRole("button", { name: "Save correction" }).click()
  await expect(total).toContainText("isn't")
  await total.getByRole("textbox").fill("1,425")
  await total.getByRole("button", { name: "Save correction" }).click()
  await expect(total).toHaveCount(0)
  await card.locator('[data-field="invoice_number"]').getByRole("button", { name: "Confirm as read" }).click()
  await expect(page.getByTestId("queue-count")).toContainText("13 values to check")
  await page.goto("/document?d=inv-24823&f=total")
  await expect(page.locator('li[data-key="total"]')).toContainText("$1,425.00")
  await expect(page.locator('li[data-key="total"]')).toContainText("Corrected")
})

test("upload: a PDF is read by its template and kept only in the browser; a text file is refused", async ({ page }) => {
  await page.goto("/demo")
  await expect(page.getByTestId("claude-status")).toContainText("switched off")
  await page.locator('input[type="file"]').setInputFiles([sample("inv-24811.pdf")])
  await expect(page.getByTestId("summary")).toContainText("1 documents · 0 loads")
  await expect(page.getByText("Template: Carrier invoice (common billing layout)")).toBeVisible()
  await page.getByRole("link", { name: /Invoice/ }).first().click()
  await expect(page.getByTestId("page-1").locator("img")).toBeVisible()
  await expect(page.locator('li[data-key="invoice_number"]')).toContainText("HRT-10482")
  await page.goto("/demo")
  await page.locator('input[type="file"]').setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("not a document") })
  await expect(page.getByText("1 file not read")).toBeVisible()
  await expect(page.getByText("notes.txt: Upload a PDF, JPEG or PNG.")).toBeVisible()
})

test("export: the loads CSV carries the verdicts and problems; Google Sheets is shown as switched off", async ({ page }) => {
  await readSamples(page)
  await page.goto("/export")
  await expect(page.getByTestId("sheets-off")).toContainText("Switched off on this demo")
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Loads CSV" }).click()])
  expect(download.suggestedFilename()).toBe("ladebook-loads.csv")
  const csv = readFileSync(await download.path(), "utf8")
  expect(csv.split("\r\n")[0]).toBe(
    "Load #,Carrier,Carrier MC #,Pickup date,Delivery date,Agreed,Billed,POD signed,Pallets shipped,Pallets received,Verdict,Problems,Warnings",
  )
  expect(csv).toContain("ATL-24817,Cobalt Mule Trucking")
  expect(csv).toContain("$175.00 over the agreed rate")
})

test("the workspace survives a reload and clears on request", async ({ page }) => {
  await readSamples(page)
  await page.reload()
  await expect(page.getByTestId("summary")).toContainText("16 documents · 4 loads")
  await page.getByRole("button", { name: "Clear workspace" }).click()
  await page.getByRole("button", { name: "Click again to clear" }).click()
  await expect(page.getByText("Nothing read yet")).toBeVisible()
})

test("API guards: health, size limit, file type, admin-only Sheets, unknown sample", async ({ request }) => {
  const h = await (await request.get("/api/health")).json()
  expect(h).toMatchObject({ status: "ok", claude: false, sheets: false, templates: 4, samples: 16 })
  const big = Buffer.concat([Buffer.from("%PDF-1.7\n"), Buffer.alloc(4 * 1024 * 1024 + 10, 48)])
  expect((await request.post("/api/extract", { multipart: { file: { name: "big.pdf", mimeType: "application/pdf", buffer: big } } })).status()).toBe(413)
  expect((await request.post("/api/extract", { multipart: { file: { name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("hi") } } })).status()).toBe(415)
  expect((await request.post("/api/export/sheets", { data: { documents: [] } })).status()).toBe(503)
  expect((await request.post("/api/extract/sample/nope")).status()).toBe(404)
})
