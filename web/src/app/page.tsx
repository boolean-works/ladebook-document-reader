import { LinkButton } from "@/components/link-button"
import { Badge, Card, Container, Text, View } from "reshaped"
import { SeverityIcon, VerdictBadge } from "@/components/verdict"
import { date } from "@/lib/labels"
import run from "@/lib/sample-run.json"

const flagged = run.loads.find((l) => l.fails.length > 0)!

const PATHS = [
  {
    name: "Template",
    when: "A layout Ladebook knows",
    how: "Each field is read from a fixed place relative to its printed label. Values that parse cleanly go straight through.",
  },
  {
    name: "Labels only",
    when: "A layout it hasn't seen",
    how: "It looks for the printed labels (“Total due”, “Load #”) and reads beside or below them. Confidence is capped at 85%, so a person checks every value.",
  },
  {
    name: "Claude (optional)",
    when: "Photos and odd layouts",
    how: "Claude reads the page and quotes where each value came from. Code then looks for that quote in the page text; photo reads always go to a person.",
  },
]

const CHECKS = [
  ["All four documents", "Rate confirmation, bill of lading, proof of delivery and invoice are all in."],
  ["Same load number", "On every document, including one-keystroke typos it can still match safely."],
  ["Billed as agreed", "Invoice total against the rate confirmation, line by line, with the detention and lumper rules."],
  ["Same carrier", "Name and MC number match the booking, so a re-brokered load is caught."],
  ["Payee", "Payment going to a factoring company prompts a check for the notice of assignment."],
  ["Signed delivery", "The proof of delivery is signed and dated."],
  ["Nothing short", "Pallets received match pallets shipped, with the receiver's exception notes."],
  ["Dates in order", "Pickup, delivery and invoice dates line up with the booking."],
]

export default function Home() {
  const auto = run.fields_auto
  const expected = run.fields_expected
  return (
    <>
      <View paddingBlock={{ s: 10, l: 16 }} backgroundColor="elevation-base">
        <Container width="1200px">
          <View direction={{ s: "column", l: "row" }} gap={{ s: 8, l: 12 }} align={{ s: "stretch", l: "center" }} className="grid-min">
            <View.Item columns={{ s: 12, l: 7 }}>
              <View gap={5}>
                <Text variant="body-2" weight="semibold" color="primary">
                  For freight brokers&apos; carrier-pay and billing teams
                </Text>
                <Text as="h1" variant={{ s: "featured-1", l: "headline-3" }} weight="bold" wrap="balance">
                  Read the paperwork. Catch the mismatch. Then pay the carrier.
                </Text>
                <Text as="p" variant={{ s: "body-1", l: "featured-6" }} color="neutral-faded" attributes={{ style: { fontWeight: 400 } }}>
                  Ladebook reads rate confirmations, bills of lading, proofs of delivery and carrier invoices. Every value shows where it
                  sits on the page and how sure the reader is, and the four documents for a load are checked against each other before
                  anyone gets paid.
                </Text>
                <View direction="row" gap={3}>
                  <LinkButton color="primary" size="large" href="/demo" arrow>
                    Open the load board
                  </LinkButton>
                  <LinkButton variant="outline" size="large" href="/how-it-works">
                    How it reads
                  </LinkButton>
                </View>
              </View>
            </View.Item>
            <View.Item columns={{ s: 12, l: 5 }}>
              <Card padding={5}>
                <View gap={3}>
                  <View direction="row" justify="space-between" align="center" gap={2}>
                    <Text as="p" variant="featured-5" weight="bold" className="value">
                      {flagged.load}
                    </Text>
                    <VerdictBadge verdict="hold" />
                  </View>
                  <View direction="row" gap={2} align="start" wrap={false}>
                    <SeverityIcon severity="fail" />
                    <View gap={1} className="min-w-0 flex-1">
                      <Text variant="body-1" weight="semibold">
                        {flagged.fails[0].title}
                      </Text>
                      <Text variant="body-2" color="neutral-faded">
                        {flagged.fails[0].detail}
                      </Text>
                    </View>
                  </View>
                  <Text variant="caption-1" color="neutral-faded">
                    Real output: the sample set run on {date(run.measured)}. The carrier and brokerage are fictional.
                  </Text>
                </View>
              </Card>
            </View.Item>
          </View>
        </Container>
      </View>

      <View paddingBlock={{ s: 10, l: 14 }}>
        <Container width="1200px">
          <View gap={6}>
            <View gap={2} maxWidth="70ch">
              <Text as="h2" variant="featured-2" weight="bold">
                What the sample set turned up
              </Text>
              <Text as="p" variant="body-1" color="neutral-faded">
                Four loads for a fictional Atlanta brokerage, sixteen documents, one clean load and three with the kind of problem that
                costs money when nobody spots it.
              </Text>
            </View>
            <View direction="row" gap={4} className="grid-min">
              {run.loads.map((l) => (
                <View.Item key={l.load} columns={{ s: 12, m: 6, xl: 3 }}>
                  <Card padding={4} attributes={{ style: { height: "100%" } }}>
                    <View gap={3}>
                      <View direction="row" justify="space-between" align="center" gap={2}>
                        <Text as="h3" variant="featured-6" weight="bold" className="value">
                          {l.load}
                        </Text>
                        <VerdictBadge verdict={l.verdict as "ready" | "hold" | "review"} />
                      </View>
                      <Text variant="body-2" weight="semibold">
                        {l.verdict_text}
                      </Text>
                      <View as="ul" gap={2} attributes={{ style: { listStyle: "none", padding: 0, margin: 0 } }}>
                        {[...l.fails.map((f) => ["fail", f.title] as const), ...l.warns.map((w) => ["warn", w.title] as const)].map(([sev, title]) => (
                          <View.Item as="li" key={title}>
                            <View direction="row" gap={2} wrap={false} align="start">
                              <SeverityIcon severity={sev} size={4} />
                              <Text variant="body-2" className="min-w-0 flex-1">
                                {title}
                              </Text>
                            </View>
                          </View.Item>
                        ))}
                      </View>
                      <Text variant="caption-1" color="neutral-faded">
                        {l.passes} checks passed
                      </Text>
                    </View>
                  </Card>
                </View.Item>
              ))}
            </View>
            <Text as="p" variant="caption-1" color="neutral-faded" attributes={{ style: { maxWidth: "80ch" } }}>
              Measured {date(run.measured)} by running the {run.documents} sample documents through the template path with Claude off
              (api/scripts/sample_run.py). {auto} of {expected} expected fields were read without needing a person;{" "}
              {run.fields_review} went to the review queue: {run.review_by_doc["inv-24823"].fields} on the invoice whose layout has no
              template, and {run.review_by_doc["pod-24829"].fields} on the photographed delivery receipt, which has no text to read
              without Claude.
            </Text>
          </View>
        </Container>
      </View>

      <View paddingBlock={{ s: 10, l: 14 }} backgroundColor="elevation-base">
        <Container width="1200px">
          <View gap={6}>
            <View gap={2} maxWidth="70ch">
              <Text as="h2" variant="featured-2" weight="bold">
                Three ways to read a page, and it tells you which one ran
              </Text>
              <Text as="p" variant="body-1" color="neutral-faded">
                Anything under 90% confidence goes to a person. Every value keeps its place on the page, so checking it is one click.
              </Text>
            </View>
            <View direction="row" gap={4} className="grid-min">
              {PATHS.map((p) => (
                <View.Item key={p.name} columns={{ s: 12, l: 4 }}>
                  <View gap={2} padding={5} borderColor="neutral-faded" borderRadius="medium" height="100%" align="start" backgroundColor="page">
                    <Badge color="primary" variant="faded">
                      {p.when}
                    </Badge>
                    <Text as="h3" variant="featured-5" weight="bold">
                      {p.name}
                    </Text>
                    <Text as="p" variant="body-2">
                      {p.how}
                    </Text>
                  </View>
                </View.Item>
              ))}
            </View>
          </View>
        </Container>
      </View>

      <View paddingBlock={{ s: 10, l: 14 }}>
        <Container width="1200px">
          <View gap={6}>
            <Text as="h2" variant="featured-2" weight="bold">
              Eight checks across the four documents
            </Text>
            <View as="ul" direction="row" gap={4} className="grid-min" attributes={{ style: { listStyle: "none", padding: 0, margin: 0 } }}>
              {CHECKS.map(([name, what]) => (
                <View.Item as="li" key={name} columns={{ s: 12, m: 6, l: 3 }}>
                  <View gap={1}>
                    <Text as="h3" variant="body-1" weight="bold">
                      {name}
                    </Text>
                    <Text variant="body-2" color="neutral-faded">
                      {what}
                    </Text>
                  </View>
                </View.Item>
              ))}
            </View>
            <View direction="row" gap={3}>
              <LinkButton color="primary" size="large" href="/demo" arrow>
                Read the sample set
              </LinkButton>
            </View>
          </View>
        </Container>
      </View>
    </>
  )
}
