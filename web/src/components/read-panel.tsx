"use client"

import { useEffect, useState } from "react"
import { Alert, Button, Card, FileUpload, FormControl, ProgressBar, Select, Text, View } from "reshaped"
import { FileIcon, UploadIcon } from "./icons"
import * as api from "@/lib/api"
import { DOC_TYPES, TYPE_ORDER } from "@/lib/labels"
import { readSampleSet, readUploads, type UploadOutcome } from "@/lib/reading"
import { MAX_DOCS } from "@/lib/store"
import type { DocType, Health } from "@/lib/types"

type Progress = { label: string; done: number; total: number } | null

export function ReadPanel({ count, compact = false }: { count: number; compact?: boolean }) {
  const [health, setHealth] = useState<Health | null>(null)
  const [mode, setMode] = useState<api.ReadMode>("auto")
  const [docType, setDocType] = useState<DocType | "">("")
  const [progress, setProgress] = useState<Progress>(null)
  const [error, setError] = useState<string | null>(null)
  const [outcomes, setOutcomes] = useState<UploadOutcome[]>([])

  useEffect(() => {
    api.health().then(setHealth, () => setHealth(null))
  }, [])

  const busy = progress !== null

  async function sampleSet() {
    setError(null)
    setOutcomes([])
    try {
      await readSampleSet(mode, (done, total) => setProgress({ label: "Reading the sample set", done, total }))
    } catch (e) {
      setError(e instanceof Error ? e.message : "The sample set didn't load.")
    } finally {
      setProgress(null)
    }
  }

  async function upload(files: File[]) {
    if (!files.length) return
    setError(null)
    try {
      const out = await readUploads(files, docType, mode, count, (done, total) => setProgress({ label: "Reading your files", done, total }))
      setOutcomes(out)
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.")
    } finally {
      setProgress(null)
    }
  }

  const claudeOn = health?.claude === true
  const failed = outcomes.filter((o) => !o.ok)

  return (
    <Card padding={compact ? 4 : 6}>
      <View gap={5}>
        <View direction={{ s: "column", l: "row" }} gap={5} className="grid-min">
          <View.Item columns={{ s: 12, l: 5 }}>
            <View gap={3}>
              <Text as="h2" variant="featured-5" weight="bold">
                Read the sample set
              </Text>
              <Text as="p" variant="body-2" color="neutral-faded">
                Four loads, sixteen documents: rate confirmations, bills of lading, delivery receipts (one photographed) and carrier
                invoices from fictional carriers. They go through the same reader an upload does.
              </Text>
              <View direction="row">
                <Button color="primary" size="large" icon={FileIcon} onClick={sampleSet} disabled={busy}>
                  {count > 0 ? "Read the sample set again" : "Read the sample set"}
                </Button>
              </View>
            </View>
          </View.Item>
          <View.Item columns={{ s: 12, l: 7 }}>
            <View gap={3}>
              <Text as="h2" variant="featured-5" weight="bold">
                Or read your own
              </Text>
              <FileUpload
                name="documents"
                onChange={({ value }) => void upload(value)}
                disabled={busy}
                inputAttributes={{ accept: ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png", multiple: true, "aria-label": "Choose PDFs or photos to read" }}
              >
                <View gap={1} align="center" paddingBlock={2}>
                  <Text color="primary">
                    <UploadIcon width={24} height={24} />
                  </Text>
                  <Text variant="body-2" weight="semibold" align="center">
                    Drop PDFs or photos here, or choose files
                  </Text>
                  <Text variant="caption-1" color="neutral-faded" align="center">
                    Up to 4 MB each, {MAX_DOCS} in the workspace. Read and handed back; nothing is stored on the server.
                  </Text>
                </View>
              </FileUpload>
              <View direction={{ s: "column", m: "row" }} gap={3} className="grid-min">
                <View.Item columns={{ s: 12, m: 6 }}>
                  <FormControl>
                    <FormControl.Label>Document type</FormControl.Label>
                    <Select name="doc_type" size="large" value={docType} onChange={({ value }) => setDocType(value as DocType | "")}>
                      <option value="">Work it out from the text</option>
                      {TYPE_ORDER.map((t) => (
                        <option key={t} value={t}>
                          {DOC_TYPES[t]}
                        </option>
                      ))}
                    </Select>
                  </FormControl>
                </View.Item>
                <View.Item columns={{ s: 12, m: 6 }}>
                  <FormControl>
                    <FormControl.Label>Reader</FormControl.Label>
                    <Select name="path" size="large" value={mode} onChange={({ value }) => setMode(value as api.ReadMode)}>
                      <option value="auto">Templates, then Claude if it&apos;s on</option>
                      <option value="templates">Templates and labels only</option>
                      <option value="claude" disabled={!claudeOn}>
                        Claude first{claudeOn ? "" : " (off on this demo)"}
                      </option>
                    </Select>
                  </FormControl>
                </View.Item>
              </View>
              <Text variant="caption-1" color="neutral-faded" attributes={{ "data-testid": "claude-status" }}>
                {health === null
                  ? "Checking which readers are on…"
                  : claudeOn
                    ? "Claude is switched on here: photos and unknown layouts can be read by it, and every value still gets checked."
                    : "Claude is switched off on this demo (no API key), so photos can't be read automatically: you type their values in."}
              </Text>
            </View>
          </View.Item>
        </View>
        {progress && (
          <View gap={2} attributes={{ role: "status" }}>
            <Text variant="body-2" weight="semibold">
              {progress.label}: {progress.done} of {progress.total}
            </Text>
            <ProgressBar value={progress.total ? (progress.done / progress.total) * 100 : 0} ariaLabel={progress.label} />
          </View>
        )}
        {error && (
          <Alert color="critical" title="That didn't work">
            {error}
          </Alert>
        )}
        {failed.length > 0 && (
          <Alert color="warning" title={`${failed.length} file${failed.length > 1 ? "s" : ""} not read`}>
            <View as="ul" gap={1} attributes={{ style: { margin: 0, paddingInlineStart: "1.25rem" } }}>
              {failed.map((o, i) => (
                <li key={i}>
                  {o.name}: {o.message}
                </li>
              ))}
            </View>
          </Alert>
        )}
      </View>
    </Card>
  )
}
