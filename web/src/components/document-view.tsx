"use client"

import { useSearchParams, useRouter } from "next/navigation"
import { useState } from "react"
import { Actionable, Alert, Badge, Button, Card, Skeleton, Table, Text, View } from "reshaped"
import { FieldEditor } from "./field-editor"
import { LinkButton } from "./link-button"
import { FieldCrop, PageView } from "./page-view"
import { usePageImages, type PageImages } from "@/lib/use-page-images"
import { TrashIcon } from "./icons"
import { DOC_TYPES, money, pathColor, pathLabel, pct, REVIEW_BELOW, shown, STATUS } from "@/lib/labels"
import { findDoc, removeDoc, useWorkspace, type Source } from "@/lib/store"
import type { Doc, Field } from "@/lib/types"

export function DocumentView() {
  const params = useSearchParams()
  const ws = useWorkspace()
  const id = params.get("d")
  const initial = params.get("f")
  if (ws === null)
    return (
      <View direction={{ s: "column", l: "row" }} gap={6}>
        <View.Item columns={{ s: 12, l: 7 }}>
          <Skeleton height="640px" borderRadius="medium" />
        </View.Item>
        <View.Item columns={{ s: 12, l: 5 }}>
          <Skeleton height="420px" borderRadius="medium" />
        </View.Item>
      </View>
    )
  const doc = findDoc(ws, id)
  if (!doc)
    return (
      <View gap={4} align="start">
        <Alert color="neutral" title="That document isn't in this workspace">
          Workspaces live in the browser that read them. Read the sample set or upload a file from the load board.
        </Alert>
        <LinkButton href="/demo" color="primary" size="large">
          Open the load board
        </LinkButton>
      </View>
    )
  return <Loaded key={doc.id} doc={doc} source={ws.sources[doc.id]} initial={initial} />
}

function Loaded({ doc, source, initial }: { doc: Doc; source: Source | undefined; initial: string | null }) {
  const router = useRouter()
  const [active, setActive] = useState<string | null>(initial)
  const pages = usePageImages(doc, source)
  const fields = doc.fields.filter((f) => f.status !== "absent")
  const absent = doc.fields.filter((f) => f.status === "absent")
  const review = fields.filter((f) => f.status === "needs_review").length

  return (
    <View gap={6}>
      <View gap={3}>
        <View direction="row" gap={2} align="center">
          <Badge color={pathColor(doc.path)} variant="faded" size="large">
            {pathLabel(doc)}
          </Badge>
          <Badge variant="faded" size="large">
            {doc.media === "image" ? "Photo" : `PDF, ${doc.pages.length} page${doc.pages.length > 1 ? "s" : ""}`}
          </Badge>
          {review > 0 && (
            <Badge color="warning" size="large">
              {`${review} to check`}
            </Badge>
          )}
        </View>
        <Text as="h1" variant={{ s: "featured-3", l: "featured-2" }} weight="bold">
          {DOC_TYPES[doc.doc_type]}
          <Text as="span" variant="body-1" color="neutral-faded" weight="regular">
            {" "}
            · {doc.name}
          </Text>
        </Text>
        {doc.notice && (
          <Alert color={doc.path === "none" ? "warning" : "neutral"} title={doc.path === "none" ? "Not read automatically" : "How this was read"}>
            {doc.notice}
          </Alert>
        )}
      </View>
      <View direction={{ s: "column", l: "row" }} gap={6} align="start" className="grid-min">
        <View.Item columns={{ s: 12, l: 7 }}>
          <div style={{ position: "sticky", top: 16 }}>
            <PageView doc={doc} pages={pages} active={active} />
          </div>
        </View.Item>
        <View.Item columns={{ s: 12, l: 5 }}>
          <View gap={4}>
            <Card padding={0}>
              <View as="ul" className="field-list" attributes={{ style: { listStyle: "none", padding: 0, margin: 0 }, "aria-label": "Fields read from this document" }}>
                {fields.map((f) => (
                  <FieldRow key={f.key} doc={doc} pages={pages} field={f} active={active === f.key} onSelect={() => setActive(active === f.key ? null : f.key)} />
                ))}
              </View>
            </Card>
            {doc.line_items.length > 0 && (
              <Card padding={4}>
                <View gap={3}>
                  <Text as="h2" variant="featured-6" weight="bold">
                    Invoice lines
                  </Text>
                  <Table attributes={{ tabIndex: 0, role: "region", "aria-label": "Invoice lines" }}>
                    <Table.Row>
                      <Table.Heading>Line</Table.Heading>
                      <Table.Heading align="end">Amount</Table.Heading>
                    </Table.Row>
                    {doc.line_items.map((li, i) => (
                      <Table.Row key={i}>
                        <Table.Cell>{li.description}</Table.Cell>
                        <Table.Cell align="end">
                          <span className="value">{money(li.amount)}</span>
                        </Table.Cell>
                      </Table.Row>
                    ))}
                  </Table>
                </View>
              </Card>
            )}
            {absent.length > 0 && (
              <Text variant="caption-1" color="neutral-faded">
                Not on this document (and not required): {absent.map((f) => f.label).join(", ")}.
              </Text>
            )}
            <View direction="row" gap={2}>
              <LinkButton href="/demo" variant="outline" size="large">
                Back to the load board
              </LinkButton>
              <Button
                variant="ghost"
                color="critical"
                size="large"
                icon={TrashIcon}
                onClick={async () => {
                  await removeDoc(doc.id)
                  router.push("/demo")
                }}
              >
                Remove document
              </Button>
            </View>
          </View>
        </View.Item>
      </View>
    </View>
  )
}

function FieldRow({ doc, pages, field, active, onSelect }: { doc: Doc; pages: PageImages; field: Field; active: boolean; onSelect: () => void }) {
  const st = STATUS[field.status]
  const low = field.confidence < REVIEW_BELOW
  const panel = `panel-${field.key}`
  return (
    <li data-key={field.key} data-status={field.status}>
      <Actionable onClick={onSelect} fullWidth attributes={{ "aria-expanded": active, "aria-controls": panel }} insetFocus>
        <View direction="row" gap={3} align="center" padding={4} wrap={false} backgroundColor={active ? "primary-faded" : undefined}>
          <View gap={1} className="min-w-0 flex-1">
            <Text variant="caption-1" color="neutral-faded">
              {field.label}
            </Text>
            <Text variant="body-1" weight="medium" className="value">
              {shown(field)}
            </Text>
          </View>
          <View gap={1} align="end">
            <Badge size="small" color={st.color} variant={field.status === "needs_review" ? undefined : "faded"}>
              {st.label}
            </Badge>
            {field.value !== null && (
              <View direction="row" gap={2} align="center" wrap={false}>
                <span className="meter" data-low={low} aria-hidden="true">
                  <span style={{ width: pct(field.confidence) }} />
                </span>
                <Text variant="caption-1" color="neutral-faded" attributes={{ "aria-label": `Confidence ${pct(field.confidence)}` }}>
                  {pct(field.confidence)}
                </Text>
              </View>
            )}
          </View>
        </View>
      </Actionable>
      {active && (
        <View attributes={{ id: panel }} paddingInline={4} paddingBottom={4} gap={4} backgroundColor="primary-faded">
          <FieldCrop doc={doc} pages={pages} box={field.box} label={field.label} />
          <View as="ul" gap={1} attributes={{ style: { margin: 0, paddingInlineStart: "1.1rem" } }}>
            {field.reasons.map((r, i) => (
              <li key={i}>
                <Text variant="body-2">{r}</Text>
              </li>
            ))}
            {field.raw && field.raw !== field.value && field.raw !== shown(field) && (
              <li>
                <Text variant="body-2">
                  Printed as <span className="value">“{field.raw}”</span>
                </Text>
              </li>
            )}
            {!field.box && field.value !== null && (
              <li>
                <Text variant="body-2">No position on the page for this one.</Text>
              </li>
            )}
          </View>
          <FieldEditor key={`${field.value}:${field.status}`} doc={doc} field={field} />
        </View>
      )}
    </li>
  )
}
