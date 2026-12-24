"use client"

import { Alert, Skeleton, Text, View } from "reshaped"
import type { PageImages } from "@/lib/use-page-images"
import type { Box, Doc } from "@/lib/types"

/**
 * The document with a box around every value that was read. Boxes are positioned in percent of the page size the API
 * reported (PDF points), so they line up at any width.
 */
export function PageView({ doc, pages, active }: { doc: Doc; pages: PageImages; active: string | null }) {
  if (pages.kind === "missing")
    return (
      <Alert color="neutral" title="The file isn't in this browser any more">
        The values were kept, but the file itself was cleared from this browser&apos;s storage. Upload it again to see it.
      </Alert>
    )
  if (pages.kind === "error")
    return (
      <Alert color="critical" title="Couldn't draw the document">
        {pages.message}
      </Alert>
    )
  return (
    <View gap={4}>
      {doc.pages.map((p, i) => {
        const fields = doc.fields.filter((f) => f.box && f.box.page === i + 1)
        return (
          <div key={i} className="stage" style={{ aspectRatio: `${p.width} / ${p.height}` }} data-testid={`page-${i + 1}`}>
            {pages.kind === "ready" ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={pages.images[i]} alt={`${doc.name}, page ${i + 1}`} />
            ) : (
              <div style={{ position: "absolute", inset: 0 }}>
                <Skeleton height="100%" />
              </div>
            )}
            {fields.map((f) => {
              const b = f.box!
              const pad = 2
              return (
                <span
                  key={f.key}
                  className="box"
                  data-status={f.status}
                  data-active={active === f.key}
                  data-key={f.key}
                  aria-hidden="true"
                  style={{
                    left: `${((b.x0 - pad) / p.width) * 100}%`,
                    top: `${((b.top - pad) / p.height) * 100}%`,
                    width: `${((b.x1 - b.x0 + pad * 2) / p.width) * 100}%`,
                    height: `${((b.bottom - b.top + pad * 2) / p.height) * 100}%`,
                  }}
                />
              )
            })}
          </div>
        )
      })}
      {doc.media === "image" && (
        <Text variant="caption-1" color="neutral-faded">
          A photo has no text layer, so there are no boxes to draw. Read the values off the image.
        </Text>
      )}
    </View>
  )
}

/** A close-up of one value as printed: the box plus a margin, cut from the rendered page. */
export function FieldCrop({ doc, pages, box, label }: { doc: Doc; pages: PageImages; box: Box | null; label: string }) {
  if (!box || pages.kind !== "ready") return null
  const page = doc.pages[box.page - 1]
  const src = pages.images[box.page - 1]
  if (!page || !src) return null
  const x0 = Math.max(0, box.x0 - 48)
  const x1 = Math.min(page.width, box.x1 + 48)
  const w = x1 - x0
  // At least a quarter as tall as it is wide, so long values (an address) still show their surroundings.
  const extra = Math.max(12, (w / 4 - (box.bottom - box.top)) / 2)
  const y0 = Math.max(0, box.top - extra)
  const y1 = Math.min(page.height, box.bottom + extra)
  const h = y1 - y0
  const pad = 2
  return (
    <figure style={{ margin: 0 }} data-testid="field-crop">
      <div className="stage" style={{ aspectRatio: `${w} / ${h}`, maxWidth: 520 }}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={src}
          alt={`${label} as printed on the page`}
          style={{ position: "absolute", width: `${(page.width / w) * 100}%`, maxWidth: "none", left: `${(-x0 / w) * 100}%`, top: `${(-y0 / h) * 100}%` }}
        />
        <span
          className="box"
          data-active="false"
          aria-hidden="true"
          style={{
            left: `${((box.x0 - pad - x0) / w) * 100}%`,
            top: `${((box.top - pad - y0) / h) * 100}%`,
            width: `${((box.x1 - box.x0 + pad * 2) / w) * 100}%`,
            height: `${((box.bottom - box.top + pad * 2) / h) * 100}%`,
          }}
        />
      </div>
      <figcaption>
        <Text variant="caption-1" color="neutral-faded">
          On the page
        </Text>
      </figcaption>
    </figure>
  )
}
