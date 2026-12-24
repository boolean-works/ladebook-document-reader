import type { CheckResult, Doc, DocType, Health, Kind, Sample } from "./types"

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message)
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`/api${path}`, init)
  } catch {
    throw new ApiError("Couldn't reach the reader. Check your connection and try again.", 0)
  }
  if (!res.ok) {
    let detail = `The reader answered ${res.status}.`
    try {
      const body = await res.json()
      if (typeof body.detail === "string") detail = body.detail
    } catch {}
    throw new ApiError(detail, res.status)
  }
  return res.json() as Promise<T>
}

const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })

export const health = () => call<Health>("/health")
export const samples = () => call<Sample[]>("/samples")
export const sampleUrl = (file: string) => `/api/samples/${encodeURIComponent(file)}`

export type ReadMode = "auto" | "templates" | "claude"

export const readSample = (id: string, path: ReadMode = "auto") =>
  call<Doc>(`/extract/sample/${encodeURIComponent(id)}?path=${path}`, { method: "POST" })

export function readUpload(file: File, docType: DocType | "", path: ReadMode): Promise<Doc> {
  const form = new FormData()
  form.append("file", file)
  form.append("path", path)
  if (docType) form.append("doc_type", docType)
  return call<Doc>("/extract", { method: "POST", body: form })
}

export const check = (documents: Doc[]) => call<CheckResult>("/check", json({ documents }))

export const normalise = (kind: Kind, value: string) =>
  call<{ value: string | null; ok: boolean; note: string | null }>("/fields/normalise", json({ kind, value }))

export async function exportCsv(documents: Doc[], kind: "loads" | "fields"): Promise<Blob> {
  const res = await fetch(`/api/export/csv?kind=${kind}`, json({ documents }))
  if (!res.ok) throw new ApiError(`Export failed (${res.status}).`, res.status)
  return res.blob()
}

export const exportSheets = (documents: Doc[], token: string) =>
  call<{ updated_range: string | null; rows: number }>("/export/sheets", {
    ...json({ documents }),
    headers: { "content-type": "application/json", authorization: `Bearer ${token}` },
  })
