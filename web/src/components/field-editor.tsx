"use client"

import { useState } from "react"
import { Button, FormControl, Select, TextField, View } from "reshaped"
import * as api from "@/lib/api"
import { updateField } from "@/lib/store"
import { editable } from "@/lib/labels"
import type { Doc, Field } from "@/lib/types"

const HINTS: Partial<Record<Field["kind"], string>> = {
  date: "MM/DD/YYYY, as printed",
  money: "Dollars, like $1,250.00",
  int: "A whole number",
  time: "Like 14:30",
  mc: "Like MC 1234567",
  load: "Like ATL-24811",
}

/** Confirm a value as read, or type the right one. Typed values go through the same tidy-up rules the readers use. */
export function FieldEditor({ doc, field, autoFocus = false }: { doc: Doc; field: Field; autoFocus?: boolean }) {
  const initial = editable(field)
  const [draft, setDraft] = useState(initial)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const id = `${doc.id}-${field.key}`

  async function save() {
    if (!draft.trim()) return setError("Type the value from the document.")
    setSaving(true)
    setError(null)
    try {
      const res = await api.normalise(field.kind, draft)
      if (!res.ok || res.value === null) {
        setError(res.note || `That doesn't read as a ${field.kind === "text" ? "value" : field.kind}. ${HINTS[field.kind] ?? ""}`)
      } else {
        updateField(doc.id, field.key, { value: res.value, status: "corrected" })
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save that.")
    } finally {
      setSaving(false)
    }
  }

  const unchanged = field.value !== null && draft === initial

  return (
    <View gap={3}>
      <FormControl hasError={!!error}>
        <FormControl.Label>{field.label}</FormControl.Label>
        {field.kind === "signature" ? (
          <Select name={id} size="large" value={draft} onChange={({ value }) => setDraft(value)}>
            <option value="">Choose…</option>
            <option value="signed">signed</option>
            <option value="not signed">not signed</option>
          </Select>
        ) : (
          <TextField
            name={id}
            size="large"
            value={draft}
            onChange={({ value }) => setDraft(value)}
            inputAttributes={{ className: "value", autoFocus, autoComplete: "off", onKeyDown: (e) => e.key === "Enter" && void save() }}
          />
        )}
        {HINTS[field.kind] && <FormControl.Helper>{HINTS[field.kind]}</FormControl.Helper>}
        <FormControl.Error>{error}</FormControl.Error>
      </FormControl>
      <View direction="row" gap={2}>
        {unchanged ? (
          field.status === "needs_review" && (
            <Button color="primary" size="large" onClick={() => updateField(doc.id, field.key, { status: "confirmed" })}>
              Confirm as read
            </Button>
          )
        ) : (
          <Button color="primary" size="large" onClick={save} loading={saving}>
            {field.value === null ? "Save value" : "Save correction"}
          </Button>
        )}
      </View>
    </View>
  )
}
