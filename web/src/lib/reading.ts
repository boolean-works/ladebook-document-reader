"use client"

import * as api from "./api"
import { addDocs, MAX_DOCS, saveFile, type Source } from "./store"
import type { Doc, DocType } from "./types"

const MAX_BYTES = 4 * 1024 * 1024

async function pool<T, R>(items: T[], size: number, fn: (item: T) => Promise<R>, done: () => void): Promise<R[]> {
  const out: R[] = new Array(items.length)
  let next = 0
  await Promise.all(
    Array.from({ length: Math.min(size, items.length) }, async () => {
      while (next < items.length) {
        const i = next++
        out[i] = await fn(items[i])
        done()
      }
    }),
  )
  return out
}

/** Reads the 16 sample documents. Each one goes through the same /extract code an upload does. */
export async function readSampleSet(mode: api.ReadMode, onProgress: (done: number, total: number) => void): Promise<number> {
  const list = await api.samples()
  let done = 0
  onProgress(0, list.length)
  const docs = await pool(list, 4, (s) => api.readSample(s.id, mode), () => onProgress(++done, list.length))
  const sources: Record<string, Source> = Object.fromEntries(list.map((s) => [s.id, { kind: "sample", file: s.file } as Source]))
  addDocs(docs, sources)
  return docs.length
}

export type UploadOutcome = { name: string; ok: boolean; message?: string }

export async function readUploads(
  files: File[],
  docType: DocType | "",
  mode: api.ReadMode,
  current: number,
  onProgress: (done: number, total: number) => void,
): Promise<UploadOutcome[]> {
  const room = Math.max(0, MAX_DOCS - current)
  const outcomes: UploadOutcome[] = []
  const take = files.slice(0, room)
  for (const f of files.slice(room)) outcomes.push({ name: f.name, ok: false, message: `The workspace holds ${MAX_DOCS} documents.` })
  const docs: Doc[] = []
  const sources: Record<string, Source> = {}
  let done = 0
  onProgress(0, take.length)
  await pool(
    take,
    3,
    async (f) => {
      if (f.size > MAX_BYTES) return outcomes.push({ name: f.name, ok: false, message: "Over 4 MB." })
      try {
        const doc = await api.readUpload(f, docType, mode)
        await saveFile(doc.id, f)
        docs.push(doc)
        sources[doc.id] = { kind: "upload", mime: f.type }
        outcomes.push({ name: f.name, ok: true })
      } catch (e) {
        outcomes.push({ name: f.name, ok: false, message: e instanceof Error ? e.message : "Couldn't read it." })
      }
    },
    () => onProgress(++done, take.length),
  )
  if (docs.length) addDocs(docs, sources)
  return outcomes
}
