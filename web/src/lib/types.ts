/** Mirrors api/app/models.py. */
export type DocType = "rate_confirmation" | "bill_of_lading" | "proof_of_delivery" | "carrier_invoice" | "unknown"
export type ReadPath = "templates" | "labels" | "claude" | "none"
export type FieldStatus = "auto" | "needs_review" | "absent" | "confirmed" | "corrected"
export type Kind = "text" | "date" | "time" | "money" | "int" | "load" | "ref" | "mc" | "signature"

export type Box = { page: number; x0: number; top: number; x1: number; bottom: number }
export type PageSize = { width: number; height: number }

export type Field = {
  key: string
  label: string
  kind: Kind
  value: string | null
  raw: string | null
  confidence: number
  reasons: string[]
  box: Box | null
  status: FieldStatus
  required: boolean
}

export type LineItem = { description: string; amount: string; box: Box | null }

export type Doc = {
  id: string
  name: string
  doc_type: DocType
  path: ReadPath
  template: string | null
  text_layer: boolean
  media: "pdf" | "image"
  pages: PageSize[]
  fields: Field[]
  line_items: LineItem[]
  notice: string | null
  sample_id: string | null
}

export type Finding = {
  id: string
  check: string
  severity: "fail" | "warn" | "pass"
  title: string
  detail: string
  refs: { doc_id: string; key: string }[]
}

export type Load = {
  load_number: string
  documents: Partial<Record<DocType, string>>
  findings: Finding[]
  verdict: "ready" | "hold" | "review"
  verdict_text: string
  agreed: string | null
  billed: string | null
}

export type CheckResult = { loads: Load[]; unmatched: string[] }
export type Sample = { id: string; file: string; doc_type: DocType; load: string; media: "pdf" | "image" }
export type Health = { status: string; claude: boolean; sheets: boolean; templates: number; samples: number }
