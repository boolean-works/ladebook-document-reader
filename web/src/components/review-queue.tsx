"use client"

import { Badge, Card, Skeleton, Text, View } from "reshaped"
import { FieldEditor } from "./field-editor"
import { LinkButton } from "./link-button"
import { FieldCrop, PageView } from "./page-view"
import { usePageImages } from "@/lib/use-page-images"
import type { Doc, Field } from "@/lib/types"
import type { Source } from "@/lib/store"
import { DOC_TYPES, pathColor, pathLabel, pct } from "@/lib/labels"
import { useWorkspace } from "@/lib/store"

export function ReviewQueue() {
  const ws = useWorkspace()
  if (ws === null) return <Skeleton height="420px" borderRadius="medium" />
  const queue = ws.docs
    .map((d) => ({ doc: d, fields: d.fields.filter((f) => f.status === "needs_review") }))
    .filter((q) => q.fields.length > 0)
  const total = queue.reduce((n, q) => n + q.fields.length, 0)

  if (ws.docs.length === 0)
    return (
      <View gap={4} align="start">
        <Text variant="body-1">Nothing has been read yet, so there&apos;s nothing to check.</Text>
        <LinkButton href="/demo" color="primary" size="large" arrow>
          Read the sample set
        </LinkButton>
      </View>
    )
  if (total === 0)
    return (
      <View gap={4} align="start" attributes={{ "data-testid": "queue-empty" }}>
        <Text as="p" variant="featured-5" weight="bold">
          All clear: every value has been read or checked.
        </Text>
        <LinkButton href="/demo" color="primary" size="large" arrow>
          Back to the load board
        </LinkButton>
      </View>
    )

  return (
    <View gap={6}>
      <Text variant="body-1" weight="semibold" attributes={{ "aria-live": "polite", "data-testid": "queue-count" }}>
        {total} value{total > 1 ? "s" : ""} to check on {queue.length} document{queue.length > 1 ? "s" : ""}
      </Text>
      {queue.map(({ doc, fields }) => (
        <QueueCard key={doc.id} doc={doc} fields={fields} source={ws.sources[doc.id]} />
      ))}
    </View>
  )
}

function QueueCard({ doc, fields, source }: { doc: Doc; fields: Field[]; source: Source | undefined }) {
  const pages = usePageImages(doc, source)
  return (
    <Card padding={0} attributes={{ "data-testid": `queue-${doc.id}` }}>
      <View padding={5} gap={2} borderColor="neutral-faded" borderBottom>
        <View direction="row" gap={2} align="center" justify="space-between">
          <Text as="h2" variant="featured-5" weight="bold">
            {DOC_TYPES[doc.doc_type]}{" "}
            <Text as="span" variant="body-2" color="neutral-faded" weight="regular">
              {doc.name}
            </Text>
          </Text>
          <Badge color={pathColor(doc.path)} variant="faded">
            {pathLabel(doc)}
          </Badge>
        </View>
        {doc.notice && (
          <Text variant="body-2" color="neutral-faded">
            {doc.notice}
          </Text>
        )}
        <View direction="row">
          <LinkButton href={`/document?d=${encodeURIComponent(doc.id)}`} variant="outline" size="large">
            Open the document with every value
          </LinkButton>
        </View>
      </View>
      <View direction={{ s: "column", l: "row" }} gap={6} padding={5} className="grid-min" align="start">
        {doc.media === "image" && (
          <View.Item columns={{ s: 12, l: 5 }}>
            <PageView doc={doc} pages={pages} active={null} />
          </View.Item>
        )}
        <View.Item columns={{ s: 12, l: doc.media === "image" ? 7 : 12 }}>
          <View direction="row" gap={6} className="grid-min">
            {fields.map((f) => (
              <View.Item key={f.key} columns={{ s: 12, m: 6, xl: doc.media === "image" ? 6 : 4 }}>
                <View gap={2} attributes={{ "data-field": f.key }}>
                  {doc.media === "pdf" && <FieldCrop doc={doc} pages={pages} box={f.box} label={f.label} />}
                  <FieldEditor key={`${f.value}:${f.status}`} doc={doc} field={f} />
                  <Text variant="caption-1" color="neutral-faded">
                    {f.value === null ? "Not found on the page." : `${pct(f.confidence)} sure. ${f.reasons[f.reasons.length - 1] ?? ""}`}
                  </Text>
                </View>
              </View.Item>
            ))}
          </View>
        </View.Item>
      </View>
    </Card>
  )
}
