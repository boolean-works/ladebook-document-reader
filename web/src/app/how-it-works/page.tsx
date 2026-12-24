import type { Metadata } from "next"
import { Badge, Card, Container, Link, Table, Text, View } from "reshaped"
import { LinkButton } from "@/components/link-button"

export const metadata: Metadata = {
  title: "How it works",
  description: "How Ladebook reads freight paperwork, how it scores confidence, the eight cross-document checks, and what it doesn't do.",
}

const CHECKED = "24 Dec 2026"

const SOURCES = [
  {
    name: "Anthropic: PDF support",
    url: "https://platform.claude.com/docs/en/build-with-claude/pdf-support",
    used: "PDFs go to Claude as document blocks. Request and page limits are far above Ladebook's own 4 MB cap.",
  },
  {
    name: "Anthropic: Vision",
    url: "https://platform.claude.com/docs/en/build-with-claude/vision",
    used: "Claude reads JPEG, PNG, GIF and WebP images up to 8000 × 8000 px. Ladebook accepts JPEG and PNG photos.",
  },
  {
    name: "Vercel: Functions limitations",
    url: "https://vercel.com/docs/functions/limitations",
    used: "Function request bodies are limited to 4.5 MB by default, so uploads are capped at 4 MB.",
  },
  {
    name: "Vercel: Python runtime",
    url: "https://vercel.com/docs/functions/runtimes/python",
    used: "The FastAPI reader runs on Vercel's Python runtime (3.12 default) from app/main.py.",
  },
  {
    name: "Google Sheets API: spreadsheets.values.append",
    url: "https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/append",
    used: "The Sheets adapter appends rows with this method and the spreadsheets scope.",
  },
  {
    name: "Google Sheets API: ValueInputOption",
    url: "https://developers.google.com/workspace/sheets/api/reference/rest/v4/ValueInputOption",
    used: "Rows are sent as USER_ENTERED, parsed as if a person typed them.",
  },
  {
    name: "49 CFR 371.3: Records to be kept by brokers",
    url: "https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-371/subpart-A/section-371.3",
    used: "Brokers keep a record of each transaction for three years (371.3(b)). Read through the eCFR API; the govinfo 2024 edition matches.",
  },
  {
    name: "Federal Register 2026-25048: Transparency in Property Broker Transactions (supplemental proposal)",
    url: "https://www.federalregister.gov/documents/2026/12/10/2026-25048/transparency-in-property-broker-transactions",
    used: "Published 10 Dec 2026 under docket FMCSA-2023-0257. A proposal, not a final rule.",
  },
  {
    name: "NANPA: 555 line numbers",
    url: "https://www.nanpa.com/numbering/555-line-numbers",
    used: "555-0100 to 555-0199 are reserved as fictitious numbers; the sample brokerage uses one. Read via the Internet Archive copy of 14 Dec 2026 (the live page refused the request).",
  },
]

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <View as="section" gap={4} attributes={{ id, "aria-labelledby": `${id}-h` }}>
      <Text as="h2" variant="featured-3" weight="bold" attributes={{ id: `${id}-h` }}>
        {title}
      </Text>
      {children}
    </View>
  )
}

function P({ children }: { children: React.ReactNode }) {
  return (
    <Text as="p" variant="body-1" attributes={{ style: { maxWidth: "72ch" } }}>
      {children}
    </Text>
  )
}

export default function HowItWorks() {
  return (
    <Container width="1000px">
      <View gap={12} paddingBlock={{ s: 8, l: 12 }}>
        <View gap={3}>
          <Text as="h1" variant={{ s: "featured-2", l: "featured-1" }} weight="bold">
            How Ladebook reads and checks a load
          </Text>
          <P>
            A carrier gets paid when four documents agree: the broker&apos;s rate confirmation, the bill of lading signed at pickup, the
            proof of delivery signed by the receiver, and the carrier&apos;s invoice. Ladebook reads all four, shows where each value
            came from, and checks them against each other. A person makes every decision.
          </P>
        </View>

        <Section id="reading" title="Reading a page">
          <P>Every document is read one of three ways, and the document page says which one ran.</P>
          <View direction="row" gap={4} className="grid-min">
            {[
              ["Template", "The layout matches one Ladebook knows (four ship with the demo). Each field is read from a fixed position relative to its printed label, using the PDF's own text, so there's no OCR to go wrong."],
              ["Labels only", "No template matches. Ladebook looks for the printed labels a document of that type uses (“Total due”, “Load #”, “Pallets”) and reads beside or below them. The carrier name, which often has no label, comes from the top line."],
              ["Claude", "Optional, switched on with an Anthropic API key. Claude reads the page (photos included) and records each value with the exact text it read it from. Code then looks for that text in the PDF to place the box and score it."],
            ].map(([t, d]) => (
              <View.Item key={t} columns={{ s: 12, l: 4 }}>
                <Card padding={4} attributes={{ style: { height: "100%" } }}>
                  <View gap={2}>
                    <Text as="h3" variant="featured-6" weight="bold">
                      {t}
                    </Text>
                    <Text variant="body-2">{d}</Text>
                  </View>
                </Card>
              </View.Item>
            ))}
          </View>
          <P>
            A photo or scan has no text layer. Without Claude, its fields stay empty and go to the review queue for someone to type in
            from the image.
          </P>
        </Section>

        <Section id="confidence" title="Confidence">
          <P>
            Each value gets a score from 0 to 98%. At 90% or above it goes straight through; below that, it waits in the review queue.
            The score is worked out like this, and the reasons are listed under every value:
          </P>
          <Table attributes={{ tabIndex: 0, role: "region", "aria-label": "How confidence is scored" }}>
              <Table.Row>
                <Table.Heading>Step</Table.Heading>
                <Table.Heading>Effect</Table.Heading>
              </Table.Row>
              {[
                ["Read by a template", "Starts at 100%"],
                ["Read by its label only", "Starts at 85%: always checked by a person"],
                ["Carrier name taken from the top line", "Starts at 70%"],
                ["Read by Claude", "Starts at 90%"],
                ["Claude's quoted text found in the PDF", "× 1.08, and the box is drawn there"],
                ["Claude's quoted text not found in the PDF", "× 0.75"],
                ["Claude read a photo (nothing to check against)", "× 0.9: photo values always go to a person"],
                ["Value doesn't parse (a date that isn't a date)", "× 0.3"],
                ["Value needed tidying (two-digit year, missing $)", "× 0.9"],
                ["Totals don't add up (linehaul + fuel + extras)", "Total × 0.7, sent to review"],
                ["Ceiling", "98%: nothing is ever marked certain"],
              ].map(([a, b]) => (
                <Table.Row key={a}>
                  <Table.Cell>{a}</Table.Cell>
                  <Table.Cell>{b}</Table.Cell>
                </Table.Row>
              ))}
            </Table>
          <P>
            A required value that isn&apos;t found goes to review at 0%. An optional one that isn&apos;t there (an invoice with no
            detention line) is marked “not on this document” and doesn&apos;t count against anything.
          </P>
        </Section>

        <Section id="checks" title="The checks">
          <P>Documents are filed under the rate confirmation&apos;s load number, then checked:</P>
          <View as="ul" gap={3} attributes={{ style: { margin: 0, paddingInlineStart: "1.25rem", maxWidth: "72ch" } }}>
            {[
              ["All four documents.", "If the proof of delivery or invoice is missing, hold payment."],
              [
                "Same load number.",
                "A number one or two keystrokes off (ATL-24892 for ATL-24829) is filed under the right load only when the carrier name agrees too, and it's flagged so you can ask for a corrected invoice.",
              ],
              ["BOL number.", "The proof of delivery must name the same bill of lading."],
              [
                "Billed as agreed.",
                "Invoice total against the rate confirmation. If it's over, Ladebook explains the difference line by line. In the sample terms, detention is payable only with a broker approval number on the invoice, so detention without one is a problem, not a note.",
              ],
              ["Same carrier.", "Name and MC number on the invoice must match the booking. A different carrier can mean the load was re-brokered."],
              ["Payee.", "If the invoice says remit to someone else (usually a factoring company), check you hold their notice of assignment before paying."],
              ["Signed delivery.", "The proof of delivery is signed and dated. A photo that hasn't been typed in yet can't pass."],
              ["Nothing short.", "Pallets received against pallets shipped, with the receiver's exception notes. Short means an OS&D claim or an agreed deduction first."],
              ["Dates in order.", "Shipped on the booked day, delivered by the due date, invoiced after delivery."],
            ].map(([t, d]) => (
              <li key={t}>
                <Text variant="body-1">
                  <strong>{t}</strong> {d}
                </Text>
              </li>
            ))}
          </View>
          <P>
            A load with any problem is <strong>Hold</strong>; with only warnings or unchecked values it&apos;s <strong>Check first</strong>;
            otherwise it&apos;s <strong>Ready to pay</strong> with the amount.
          </P>
        </Section>

        <Section id="kept" title="What's kept, and where">
          <P>
            Nothing on the server. An upload is read in memory and the result is sent back; the file isn&apos;t written anywhere. The
            workspace (results, corrections and your uploaded files) lives in this browser&apos;s storage until you clear it.
          </P>
          <P>
            Ladebook isn&apos;t a record-keeping system. Brokers must keep a record of each transaction for three years under 49 CFR
            371.3, and FMCSA published a supplemental proposal on broker transaction records on 10 Dec 2026 that isn&apos;t final yet.
            Keep the originals and the export in your TMS.
          </P>
        </Section>

        <Section id="adapters" title="Adapters">
          <Table attributes={{ tabIndex: 0, role: "region", "aria-label": "Adapters and how to turn them on" }}>
              <Table.Row>
                <Table.Heading>Adapter</Table.Heading>
                <Table.Heading>Turned on by</Table.Heading>
                <Table.Heading>Status</Table.Heading>
              </Table.Row>
              <Table.Row>
                <Table.Cell>Templates and labels</Table.Cell>
                <Table.Cell>Always on</Table.Cell>
                <Table.Cell>
                  <Badge color="positive">Tested</Badge>
                </Table.Cell>
              </Table.Row>
              <Table.Row>
                <Table.Cell>Claude (photos, unknown layouts)</Table.Cell>
                <Table.Cell>
                  <span className="value">ANTHROPIC_API_KEY</span>, optional <span className="value">LADEBOOK_MODEL</span>
                </Table.Cell>
                <Table.Cell>
                  <Badge color="warning">Unverified: off on this demo</Badge>
                </Table.Cell>
              </Table.Row>
              <Table.Row>
                <Table.Cell>Google Sheets export</Table.Cell>
                <Table.Cell>
                  <span className="value">GOOGLE_SERVICE_ACCOUNT_JSON</span>, <span className="value">LADEBOOK_SHEET_ID</span>,{" "}
                  <span className="value">LADEBOOK_ADMIN_TOKEN</span>
                </Table.Cell>
                <Table.Cell>
                  <Badge color="warning">Unverified: off on this demo</Badge>
                </Table.Cell>
              </Table.Row>
            </Table>
          <P>
            “Unverified” means the code and its tests exist (Claude&apos;s responses are tested against the SDK&apos;s own message types),
            but it hasn&apos;t been run against the live service.
          </P>
        </Section>

        <Section id="limits" title="Limits">
          <View as="ul" gap={2} attributes={{ style: { margin: 0, paddingInlineStart: "1.25rem", maxWidth: "72ch" } }}>
            {[
              "Four templates ship, one per sample layout. A new carrier's invoice layout is read by its labels (and checked by a person) until a template is added.",
              "No OCR without Claude: scans and photos need typing in.",
              "Up to 10 pages and 4 MB per file, 60 documents in a workspace.",
              "US paperwork in US dollars, dates printed month first.",
              "It flags; it doesn't pay, dispute or email anyone.",
            ].map((t) => (
              <li key={t}>
                <Text variant="body-1">{t}</Text>
              </li>
            ))}
          </View>
        </Section>

        <Section id="sources" title="Sources">
          <Text variant="body-2" color="neutral-faded">
            Checked {CHECKED}.
          </Text>
          <View as="ol" gap={3} attributes={{ style: { margin: 0, paddingInlineStart: "1.25rem" } }}>
            {SOURCES.map((s) => (
              <li key={s.url}>
                <View gap={1}>
                  <Link href={s.url} variant="underline">
                    {s.name}
                  </Link>
                  <Text variant="body-2" color="neutral-faded">
                    {s.used}
                  </Text>
                </View>
              </li>
            ))}
          </View>
        </Section>

        <View direction="row" gap={3}>
          <LinkButton href="/demo" color="primary" size="large" arrow>
            Try it on the sample set
          </LinkButton>
        </View>
      </View>
    </Container>
  )
}
