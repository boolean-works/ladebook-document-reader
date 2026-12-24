# Ladebook

**Freight paperwork, read and cross-checked before the carrier gets paid.**

Ladebook reads the four documents behind every brokered load: the rate confirmation, the bill of lading, the proof of delivery and the carrier's invoice. Every value comes back with a confidence score and the place on the page it was read from. Anything under 90% waits in a review queue for a person. The four documents are then checked against each other, so a detention charge with no approval number, a short delivery or a mistyped load number gets caught before anyone pays.

It's built for the carrier-pay and billing desk at a small US freight brokerage: the people who currently open four PDFs side by side for every load.

**Live demo:** https://ladebook-document-reader.vercel.app · API docs: https://ladebook-document-reader-api.vercel.app/docs

![Ladebook: the load board after reading the sample set](screenshots/cover.png)

## What it does

- **Reads three ways, and says which one ran.**
  - **Template:** a layout it knows, read from fixed positions in the PDF's own text layer, with no OCR.
  - **Labels only:** a layout it doesn't know, read beside or below the printed labels, with confidence capped at 85% so a person always checks it.
  - **Claude:** optional; it reads photos and odd layouts, and code re-checks every value it returns.
- **Shows its working.** Every value has a score, the reasons behind it, a box on the page and a close-up crop of where it was printed. The confidence formula is published on `/how-it-works`.
- **Review queue.** Low-confidence and missing values wait for a person. Typed corrections go through the same tidy-up rules the readers use, and the load checks run again straight away.
- **Eight cross-document checks:**
  - all four documents present
  - same load number (one- or two-keystroke typos matched only when the carrier agrees)
  - BOL number
  - billed against agreed, with the detention and lumper rules
  - same carrier and MC number
  - payee (factoring notice of assignment)
  - signed POD
  - pallets shipped against received
  - dates in order
- **Export.** A CSV per load or per value, escaped against spreadsheet formula injection. A Google Sheets adapter is also built (see Adapters).

### What the sample set turns up

These results come from a real run: `api/scripts/sample_run.py`, run on 24 Dec 2026, with 16 documents on the template path and Claude off.

| Load | Verdict | Why |
|---|---|---|
| ATL-24811 | Ready to pay $2,060.00 | All 8 checks pass |
| ATL-24817 | Hold | $175.00 over the agreed rate: detention billed with no approval number, which the rate confirmation requires |
| ATL-24823 | Hold | 2 pallets short (22 of 24). The invoice has no template, so its 9 values go to review |
| ATL-24829 | Check first | The invoice says ATL-24892, it's payable to a factoring company, and the delivery receipt is a photo |

Of 205 expected fields, 190 were read without needing a person. The other 15 went to review: 9 from the invoice with no template and 6 from the photographed receipt, which has no text to read without Claude.

## How it's built

```
api/   Python 3.12 · FastAPI · pdfminer.six · Pydantic · anthropic SDK (optional path)
       app/pdftext.py    words and positions from the PDF text layer
       app/templates.py  the four known layouts
       app/extract.py    template and label readers, confidence, totals consistency
       app/claude.py     Claude path: strict tool schema, quotes checked against the text layer
       app/checks.py     the cross-document checks and verdicts
       app/export.py     CSV and the Google Sheets adapter
       samples/          generate.py (reportlab + Pillow) writes the 16 sample documents
web/   Next.js 16 · React 19 · TypeScript strict · Reshaped (UI kit) · Tailwind v4 · pdf.js
```

- The browser renders PDFs with pdf.js and draws the boxes from the API's PDF-point coordinates.
- The web app proxies `/api/*` to the Python API, which runs as a second Vercel project.
- Results live in `localStorage` and uploaded files in IndexedDB. The API stores nothing.

## Run it locally

```bash
# API (needs uv)
cd api
uv sync
uv run python samples/generate.py        # regenerate the sample documents (optional; they're committed)
uv run uvicorn app.main:app --port 8790

# Web (needs pnpm 12)
cd web
pnpm install
LADEBOOK_API_URL=http://127.0.0.1:8790 pnpm build && pnpm start --port 3990
```

`LADEBOOK_API_URL` is read at build time; without it the site proxies to the live API.

## Environment variables

All optional. With none set, the demo runs on templates and labels only.

| Variable | Where | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | API | Turns on the Claude path |
| `LADEBOOK_MODEL` | API | Claude model, default `claude-opus-5-5` |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | API | Service account key for the Sheets adapter |
| `LADEBOOK_SHEET_ID` | API | The sheet to append to (share it with the service account) |
| `LADEBOOK_SHEET_TAB` | API | Tab name, default `Loads` |
| `LADEBOOK_ADMIN_TOKEN` | API | Required to send to Sheets, so visitors can't write to it |
| `LADEBOOK_API_URL` | Web (build) | Where `/api/*` is proxied |

Secrets go in Vercel environment variables. Nothing is committed.

## Adapters

| Adapter | Status |
|---|---|
| Templates and labels | **Tested**: 61 pytest tests, plus Playwright locally and live |
| Claude (photos, unknown layouts) | **Unverified**: no API key on this deployment. Built to the documented API, with low effort, server-side fallback and a strict tool schema on auto tool choice. Parsing is tested against the SDK's own `BetaMessage` type: a tool call, no tool call (one re-prompt), a refusal, and API errors falling back to templates |
| Google Sheets (`spreadsheets.values.append`, `USER_ENTERED`) | **Unverified**: needs a Google Cloud service account. Off unless all three variables are set; the route returns 503 when off and 401 without the admin token |

## Guardrails

- **A person decides.** Nothing is paid, disputed or emailed from Ladebook. Values under 90% confidence, and all photo reads, wait for a person.
- **Claude can't invent values unnoticed.** Each value it returns must quote the page text it was read from. A quote that isn't found in the PDF drops the score below the review line, and photo reads always go to review.
- **Nothing is kept.** Uploads are read in memory and handed back.
- **Rate limits, per connection, in memory per instance:**
  - uploads: 120/hour
  - sample reads: 2,000/hour
  - checks and value tidy-up: 600/hour each
  - CSV export: 60/hour
  - Sheets: 10/hour
  - Claude reads: 20/day (past that, templates only)
- **Input limits:** files of 4 MB at most (Vercel's request body limit is 4.5 MB), PDF, JPEG or PNG only, 10 pages per PDF, 60 documents per workspace.
- **CSV safety:** cells starting with `=`, `+`, `-` or `@` are escaped.

## Limits

- Four templates ship, one per sample layout. A new layout is read by its labels, and checked by a person, until a template is added.
- There's no OCR without Claude, so scans and photos have to be typed in.
- It handles US paperwork in US dollars, with dates printed month first.
- It isn't a record-keeping system. Brokers must keep transaction records for three years under 49 CFR 371.3, so keep the originals and the export in your TMS.

## Sample data

Sweetgum Freight Brokerage (Atlanta) is fictional, as is every carrier, shipper, consignee and factoring company on the sample documents. Every document is stamped "SAMPLE DOCUMENT". Phone numbers use the reserved 555-01xx range and emails use `example.com`.

The MC and USDOT numbers are invented. FMCSA's Motus system now issues new USDOT numbers at random, so an invented number can't be guaranteed unissued. A lookup against FMCSA's census dataset was rate-limited on 24 Dec 2026, so the numbers are unconfirmed.

## Testing

```bash
cd api && uv run pytest -q && uv run ruff check .                       # 61 passed, ruff clean
cd web && pnpm lint && pnpm typecheck
cd web && pnpm test:e2e                                                  # 28 passed locally (starts the API and the site)
BASE_URL=https://ladebook-document-reader.vercel.app pnpm test:e2e       # 28 passed live
```

**pytest (61)** covers:
- every sample read against the values the generator printed on it
- the labels path on an unknown layout
- no-text PDFs and broken files
- every check and verdict, including near-miss load numbers
- CSV formula escaping
- the API's size, type and rate limits
- the Sheets guard
- the Claude path against SDK message types

**Playwright (14 tests × desktop and 360px mobile)** covers:
- each page with one h1, no sideways scroll, 44px tap targets and axe WCAG 2.2 AA, all with the sample set read
- the $175 catch
- a finding link opening the highlighted value
- typing in the photographed receipt, which then files it under its load
- correction tidy-up and refusal
- upload and refusal
- the CSV download
- workspace persistence
- the API guards

**Lighthouse (mobile, live, 24 Dec 2026):** `/`, `/demo`, `/review`, `/export`, `/how-it-works` and `/document` all score 100/100/100/100.

## Sources

Checked 24 Dec 2026; links and what each was used for are on [`/how-it-works#sources`](https://ladebook-document-reader.vercel.app/how-it-works#sources):

- Anthropic PDF and vision docs
- Vercel function limits and the Python runtime
- Google Sheets `values.append` and `ValueInputOption`
- 49 CFR 371.3
- Federal Register 2026-25048
- NANPA 555 numbers

---

Ladebook is a Boolean Works product · [booleanworks.com](https://booleanworks.com)
