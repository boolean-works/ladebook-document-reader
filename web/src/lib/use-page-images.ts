"use client"

import { useEffect, useState } from "react"
import { sampleUrl } from "./api"
import { loadFile, type Source } from "./store"
import type { Doc } from "./types"

export type PageImages =
  | { kind: "loading" }
  | { kind: "ready"; images: string[] }
  | { kind: "missing" }
  | { kind: "error"; message: string }

/** Renders each page once (PDFs at 2x with pdf.js, photos as they are) so the viewer and the field crops share it. */
export function usePageImages(doc: Doc, source: Source | undefined): PageImages {
  const [state, setState] = useState<PageImages>({ kind: "loading" })
  // Keyed on what identifies the file, not the document object, which changes every time a value is corrected.
  const id = doc.id
  const media = doc.media
  const pageCount = doc.pages.length
  const sampleFile = source?.kind === "sample" ? source.file : null
  useEffect(() => {
    let cancelled = false
    const urls: string[] = []
    let destroy: (() => void) | undefined
    ;(async () => {
      try {
        const blob = sampleFile ? await fetch(sampleUrl(sampleFile)).then((r) => (r.ok ? r.blob() : null)) : ((await loadFile(id)) ?? null)
        if (cancelled) return
        if (!blob) return setState({ kind: "missing" })
        if (media === "image") {
          const url = URL.createObjectURL(blob)
          urls.push(url)
          return setState({ kind: "ready", images: [url] })
        }
        const pdfjs = await import("pdfjs-dist")
        pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs"
        const task = pdfjs.getDocument({ data: new Uint8Array(await blob.arrayBuffer()) })
        destroy = () => void task.destroy()
        const pdf = await task.promise
        const images: string[] = []
        for (let i = 0; i < Math.min(pdf.numPages, pageCount); i++) {
          const page = await pdf.getPage(i + 1)
          const viewport = page.getViewport({ scale: 2 })
          const canvas = document.createElement("canvas")
          canvas.width = viewport.width
          canvas.height = viewport.height
          await page.render({ canvas, viewport }).promise
          if (cancelled) return
          const out = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/png"))
          if (!out) throw new Error("Couldn't draw the page.")
          const url = URL.createObjectURL(out)
          urls.push(url)
          images.push(url)
        }
        if (!cancelled) setState({ kind: "ready", images })
      } catch (e) {
        if (!cancelled) setState({ kind: "error", message: e instanceof Error ? e.message : "Couldn't draw the document." })
      }
    })()
    return () => {
      cancelled = true
      destroy?.()
      for (const u of urls) URL.revokeObjectURL(u)
    }
  }, [id, media, pageCount, sampleFile])
  return state
}
