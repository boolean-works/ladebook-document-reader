"use client"

import { del, get, set } from "idb-keyval"
import { useSyncExternalStore } from "react"
import * as api from "./api"
import type { CheckResult, Doc, Field } from "./types"

/**
 * The workspace lives in this browser only. Read results go to localStorage; uploaded files go to IndexedDB so the viewer
 * can draw them again. The API keeps nothing.
 */
export type Source = { kind: "sample"; file: string } | { kind: "upload"; mime: string }

export type Workspace = {
  docs: Doc[]
  sources: Record<string, Source>
  result: CheckResult | null
  checking: boolean
  checkError: string | null
}

export const MAX_DOCS = 60 // the API's /check limit
const KEY = "ladebook:workspace:v1"
const EMPTY: Workspace = { docs: [], sources: {}, result: null, checking: false, checkError: null }

let state: Workspace | null = null
const listeners = new Set<() => void>()

function load(): Workspace {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return EMPTY
    const saved = JSON.parse(raw)
    if (!Array.isArray(saved.docs)) return EMPTY
    return { ...EMPTY, docs: saved.docs, sources: saved.sources ?? {}, result: saved.result ?? null }
  } catch {
    return EMPTY
  }
}

function snapshot(): Workspace {
  if (state === null) state = load()
  return state
}

function emit(next: Workspace) {
  state = next
  try {
    localStorage.setItem(KEY, JSON.stringify({ docs: next.docs, sources: next.sources, result: next.result }))
  } catch {}
  for (const l of listeners) l()
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) {
      state = load()
      listener()
    }
  }
  window.addEventListener("storage", onStorage)
  return () => {
    listeners.delete(listener)
    window.removeEventListener("storage", onStorage)
  }
}

/** null during server rendering and the first client render, so pages show their skeleton first. */
export function useWorkspace(): Workspace | null {
  return useSyncExternalStore(subscribe, snapshot, () => null)
}

let seq = 0
export async function recheck() {
  const s = snapshot()
  const mine = ++seq
  if (s.docs.length === 0) return emit({ ...s, result: null, checking: false, checkError: null })
  emit({ ...s, checking: true, checkError: null })
  try {
    const result = await api.check(s.docs)
    if (mine === seq) emit({ ...snapshot(), result, checking: false })
  } catch (e) {
    if (mine === seq) emit({ ...snapshot(), checking: false, checkError: e instanceof Error ? e.message : "The checks didn't run." })
  }
}

export function addDocs(docs: Doc[], sources: Record<string, Source>) {
  const s = snapshot()
  const incoming = new Set(docs.map((d) => d.id))
  const kept = s.docs.filter((d) => !incoming.has(d.id))
  emit({ ...s, docs: [...kept, ...docs].slice(-MAX_DOCS), sources: { ...s.sources, ...sources } })
  void recheck()
}

export function updateField(docId: string, key: string, patch: Partial<Pick<Field, "value" | "status">>) {
  const s = snapshot()
  const docs = s.docs.map((d) =>
    d.id !== docId ? d : { ...d, fields: d.fields.map((f) => (f.key === key ? { ...f, ...patch } : f)) },
  )
  emit({ ...s, docs })
  void recheck()
}

export async function removeDoc(id: string) {
  const s = snapshot()
  const sources = { ...s.sources }
  if (sources[id]?.kind === "upload") await del(`file:${id}`).catch(() => {})
  delete sources[id]
  emit({ ...s, docs: s.docs.filter((d) => d.id !== id), sources })
  void recheck()
}

export async function clearWorkspace() {
  const s = snapshot()
  await Promise.all(
    Object.entries(s.sources)
      .filter(([, src]) => src.kind === "upload")
      .map(([id]) => del(`file:${id}`).catch(() => {})),
  )
  seq++
  emit(EMPTY)
}

export const saveFile = (id: string, file: Blob) => set(`file:${id}`, file)
export const loadFile = (id: string) => get<Blob>(`file:${id}`)

export function findDoc(ws: Workspace, id: string | null): Doc | undefined {
  return id ? ws.docs.find((d) => d.id === id) : undefined
}

export function reviewCount(ws: Workspace): number {
  return ws.docs.reduce((n, d) => n + d.fields.filter((f) => f.status === "needs_review").length, 0)
}
