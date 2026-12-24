import type { DocType, Doc, Field, ReadPath } from "./types"

export const DOC_TYPES: Record<DocType, string> = {
  rate_confirmation: "Rate confirmation",
  bill_of_lading: "Bill of lading",
  proof_of_delivery: "Proof of delivery",
  carrier_invoice: "Carrier invoice",
  unknown: "Unknown document",
}

export const SHORT_TYPES: Record<DocType, string> = {
  rate_confirmation: "Rate con",
  bill_of_lading: "BOL",
  proof_of_delivery: "POD",
  carrier_invoice: "Invoice",
  unknown: "Unknown",
}

export const TYPE_ORDER: DocType[] = ["rate_confirmation", "bill_of_lading", "proof_of_delivery", "carrier_invoice"]

export function pathLabel(doc: Pick<Doc, "path" | "template">): string {
  const labels: Record<ReadPath, string> = {
    templates: `Template: ${doc.template ?? "matched layout"}`,
    labels: "Labels only (no template)",
    claude: "Read by Claude",
    none: "Not read: type it in",
  }
  return labels[doc.path]
}

export function pathColor(path: ReadPath): "neutral" | "primary" | "warning" {
  return path === "claude" ? "primary" : path === "templates" ? "neutral" : "warning"
}

export const REVIEW_BELOW = 0.9

export function needsReview(f: Field): boolean {
  return f.status === "needs_review"
}

export function shown(f: Field): string {
  if (f.value === null) return "—"
  if (f.kind === "money") return money(f.value)
  if (f.kind === "date") return date(f.value)
  return f.value
}

export function money(v: string | null): string {
  if (v === null) return "—"
  const n = Number(v)
  return Number.isFinite(n) ? n.toLocaleString("en-US", { style: "currency", currency: "USD" }) : v
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
export function date(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  return m ? `${MONTHS[Number(m[2]) - 1]} ${Number(m[3])}, ${m[1]}` : iso
}

export function pct(c: number): string {
  return `${Math.round(c * 100)}%`
}

export const STATUS: Record<Field["status"], { label: string; color: "positive" | "warning" | "primary" | "neutral" }> = {
  auto: { label: "Read", color: "positive" },
  needs_review: { label: "Check", color: "warning" },
  confirmed: { label: "Confirmed", color: "primary" },
  corrected: { label: "Corrected", color: "primary" },
  absent: { label: "Not on this document", color: "neutral" },
}

/** How a value is offered for editing: the way it's printed on US paperwork, not the stored form. */
export function editable(f: Field): string {
  if (f.value === null) return ""
  if (f.kind === "date") {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(f.value)
    if (m) return `${m[2]}/${m[3]}/${m[1]}`
  }
  if (f.kind === "money") return money(f.value)
  return f.value
}
