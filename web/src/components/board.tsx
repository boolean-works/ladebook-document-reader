"use client"

import NextLink from "next/link"
import { useState } from "react"
import { Accordion, Alert, Badge, Button, Card, Loader, Skeleton, Text, View } from "reshaped"
import { SeverityIcon, VerdictBadge } from "./verdict"
import { LinkButton } from "./link-button"
import { ReadPanel } from "./read-panel"
import { TrashIcon } from "./icons"
import { DOC_TYPES, pathColor, pathLabel, SHORT_TYPES, TYPE_ORDER } from "@/lib/labels"
import { clearWorkspace, reviewCount, useWorkspace, type Workspace } from "@/lib/store"
import type { Doc, Finding, Load } from "@/lib/types"

const ORDER = { fail: 0, warn: 1, pass: 2 } as const

export function Board() {
  const ws = useWorkspace()
  if (ws === null)
    return (
      <View gap={6}>
        <Skeleton height="260px" borderRadius="medium" />
        <Skeleton height="160px" borderRadius="medium" />
      </View>
    )
  return (
    <View gap={8}>
      <ReadPanel count={ws.docs.length} />
      {ws.docs.length > 0 ? <Results ws={ws} /> : <Empty />}
    </View>
  )
}

function Empty() {
  return (
    <View padding={8} borderColor="neutral-faded" borderRadius="medium" align="center" gap={2}>
      <Text as="p" variant="featured-6" weight="bold" align="center">
        Nothing read yet
      </Text>
      <Text variant="body-2" color="neutral-faded" align="center">
        Read the sample set to see four loads checked, or upload a rate confirmation, bill of lading, delivery receipt and carrier
        invoice for the same load.
      </Text>
    </View>
  )
}

function Results({ ws }: { ws: Workspace }) {
  const byId = new Map(ws.docs.map((d) => [d.id, d]))
  const loads = ws.result?.loads ?? []
  const counts = { ready: 0, hold: 0, review: 0 }
  for (const l of loads) counts[l.verdict]++
  const toReview = reviewCount(ws)
  const unmatched = (ws.result?.unmatched ?? []).map((id) => byId.get(id)).filter((d): d is Doc => !!d)

  return (
    <View gap={6}>
      <View direction="row" justify="space-between" align="center" gap={4}>
        <View gap={1}>
          <Text as="h2" variant="featured-3" weight="bold">
            Loads
          </Text>
          <Text variant="body-2" color="neutral-faded" attributes={{ "aria-live": "polite", "data-testid": "summary" }}>
            {ws.docs.length} documents · {loads.length} loads · {counts.ready} ready, {counts.hold} on hold, {counts.review} to check
            {ws.checking && " · checking…"}
          </Text>
        </View>
        <View direction="row" gap={2} align="center">
          {toReview > 0 && (
            <LinkButton href="/review" color="primary" size="large" arrow>
              {`Check ${toReview} field${toReview > 1 ? "s" : ""}`}
            </LinkButton>
          )}
          <ClearButton />
        </View>
      </View>
      {ws.checkError && (
        <Alert color="critical" title="The checks didn't run">
          {ws.checkError}
        </Alert>
      )}
      {ws.checking && loads.length === 0 && <Loader ariaLabel="Checking the documents" />}
      <View gap={4}>
        {loads.map((l) => (
          <LoadCard key={l.load_number} load={l} byId={byId} />
        ))}
      </View>
      {unmatched.length > 0 && (
        <Card padding={5}>
          <View gap={3}>
            <Text as="h3" variant="featured-6" weight="bold">
              Not matched to a load
            </Text>
            <Text variant="body-2" color="neutral-faded">
              These have no load number that matches a rate confirmation. Type the load number in and they&apos;ll be filed under it.
            </Text>
            <View as="ul" gap={2} attributes={{ style: { listStyle: "none", padding: 0, margin: 0 } }}>
              {unmatched.map((d) => (
                <li key={d.id}>
                  <DocChip doc={d} />
                </li>
              ))}
            </View>
          </View>
        </Card>
      )}
    </View>
  )
}

function ClearButton() {
  const [armed, setArmed] = useState(false)
  return (
    <Button
      variant="outline"
      color={armed ? "critical" : "neutral"}
      size="large"
      icon={TrashIcon}
      onClick={() => {
        if (armed) void clearWorkspace()
        else {
          setArmed(true)
          setTimeout(() => setArmed(false), 4000)
        }
      }}
    >
      {armed ? "Click again to clear" : "Clear workspace"}
    </Button>
  )
}

function LoadCard({ load, byId }: { load: Load; byId: Map<string, Doc> }) {
  const findings = [...load.findings].sort((a, b) => ORDER[a.severity] - ORDER[b.severity])
  const open = findings.filter((f) => f.severity !== "pass")
  const passed = findings.filter((f) => f.severity === "pass")
  return (
    <Card padding={0} attributes={{ "data-testid": `load-${load.load_number}` }}>
      <View padding={5} gap={4}>
        <View direction="row" justify="space-between" align="center" gap={3}>
          <View gap={1}>
            <Text as="h3" variant="featured-5" weight="bold" className="value">
              {load.load_number}
            </Text>
            <Text variant="body-2" weight="semibold">
              {load.verdict_text}
            </Text>
          </View>
          <VerdictBadge verdict={load.verdict} />
        </View>
        <View direction="row" gap={6}>
          <Figure label="Agreed" value={load.agreed ?? "—"} />
          <Figure label="Billed" value={load.billed ?? "—"} />
        </View>
        {open.length > 0 && (
          <View as="ul" gap={3} attributes={{ style: { listStyle: "none", padding: 0, margin: 0 } }}>
            {open.map((f) => (
              <FindingRow key={f.id} finding={f} byId={byId} />
            ))}
          </View>
        )}
        {passed.length > 0 && (
          <Accordion>
            <Accordion.Trigger>
              <View minHeight="44px" justify="center">
                <Text variant="body-2" weight="semibold">
                  {passed.length} check{passed.length > 1 ? "s" : ""} passed
                </Text>
              </View>
            </Accordion.Trigger>
            <Accordion.Content>
              <View as="ul" gap={2} paddingTop={2} attributes={{ style: { listStyle: "none", padding: 0, margin: 0 } }}>
                {passed.map((f) => (
                  <FindingRow key={f.id} finding={f} byId={byId} />
                ))}
              </View>
            </Accordion.Content>
          </Accordion>
        )}
      </View>
      <View padding={5} backgroundColor="neutral-faded" gap={2} borderRadius="medium">
        <Text variant="caption-1" weight="semibold" color="neutral-faded">
          Documents
        </Text>
        <View direction="row" gap={2}>
          {TYPE_ORDER.map((t) => {
            const d = load.documents[t] ? byId.get(load.documents[t]!) : undefined
            return d ? (
              <DocChip key={t} doc={d} />
            ) : (
              <View key={t} padding={2} paddingInline={3} borderRadius="medium" borderColor="neutral" attributes={{ style: { borderStyle: "dashed" } }}>
                <Text variant="caption-1" color="neutral-faded">
                  {DOC_TYPES[t]}: missing
                </Text>
              </View>
            )
          })}
        </View>
      </View>
    </Card>
  )
}

function Figure({ label, value }: { label: string; value: string }) {
  return (
    <View gap={0}>
      <Text variant="caption-1" color="neutral-faded">
        {label}
      </Text>
      <Text as="div" variant="featured-6" weight="semibold" className="value">
        {value}
      </Text>
    </View>
  )
}

function FindingRow({ finding, byId }: { finding: Finding; byId: Map<string, Doc> }) {
  const refs = finding.refs.filter((r) => byId.has(r.doc_id))
  return (
    <li data-severity={finding.severity}>
      <View direction="row" gap={3} align="start" wrap={false}>
        <SeverityIcon severity={finding.severity} />
        <View gap={1} className="min-w-0 flex-1">
          <Text variant="body-1" weight="semibold">
            {finding.title}
          </Text>
          {finding.severity !== "pass" && (
            <Text variant="body-2" color="neutral-faded">
              {finding.detail}
            </Text>
          )}
          {finding.severity !== "pass" && refs.length > 0 && (
            <View direction="row" gap={2} attributes={{ role: "group", "aria-label": "Show on the page" }}>
              {refs.slice(0, 4).map((r) => {
                const d = byId.get(r.doc_id)!
                const f = d.fields.find((x) => x.key === r.key)
                const href = `/document?d=${encodeURIComponent(r.doc_id)}&f=${r.key}`
                return (
                  <NextLink key={`${r.doc_id}-${r.key}`} href={href} className="ref-chip">
                    {`${SHORT_TYPES[d.doc_type]}: ${f?.label ?? r.key}`}
                  </NextLink>
                )
              })}
            </View>
          )}
        </View>
      </View>
    </li>
  )
}

export function DocChip({ doc }: { doc: Doc }) {
  const review = doc.fields.filter((f) => f.status === "needs_review").length
  return (
    <NextLink
      href={`/document?d=${encodeURIComponent(doc.id)}`}
      className="inline-flex min-h-11 flex-wrap items-center gap-2 rounded-md px-3 py-2 no-underline"
      style={{ background: "var(--rs-color-background-elevation-base)", border: "1px solid var(--rs-color-border-neutral-faded)", color: "inherit" }}
    >
      <Text variant="body-2" weight="semibold" as="span">
        {SHORT_TYPES[doc.doc_type]}
      </Text>
      <Badge size="small" color={pathColor(doc.path)} variant="faded">
        {pathLabel(doc)}
      </Badge>
      {review > 0 && (
        <Badge size="small" color="warning">
          {`${review} to check`}
        </Badge>
      )}
    </NextLink>
  )
}
