"use client"

import { useEffect, useState } from "react"
import { Alert, Button, Card, FormControl, Skeleton, Table, Text, TextField, View } from "reshaped"
import { DownloadIcon } from "./icons"
import { LinkButton } from "./link-button"
import { VerdictBadge } from "./verdict"
import * as api from "@/lib/api"
import { useWorkspace } from "@/lib/store"
import type { Health } from "@/lib/types"

export function ExportPanel() {
  const ws = useWorkspace()
  const [health, setHealth] = useState<Health | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [token, setToken] = useState("")
  const [sent, setSent] = useState<string | null>(null)

  useEffect(() => {
    api.health().then(setHealth, () => setHealth(null))
  }, [])

  if (ws === null) return <Skeleton height="360px" borderRadius="medium" />
  const loads = ws.result?.loads ?? []

  async function download(kind: "loads" | "fields") {
    if (!ws) return
    setBusy(kind)
    setError(null)
    try {
      const blob = await api.exportCsv(ws.docs, kind)
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = `ladebook-${kind}.csv`
      document.body.appendChild(a)
      a.click()
      a.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.")
    } finally {
      setBusy(null)
    }
  }

  async function sheets() {
    if (!ws) return
    setBusy("sheets")
    setError(null)
    setSent(null)
    try {
      const r = await api.exportSheets(ws.docs, token)
      setSent(`Added ${r.rows} row${r.rows === 1 ? "" : "s"}${r.updated_range ? ` (${r.updated_range})` : ""}.`)
    } catch (e) {
      setError(e instanceof Error ? e.message : "The sheet didn't take the rows.")
    } finally {
      setBusy(null)
    }
  }

  if (ws.docs.length === 0)
    return (
      <View gap={4} align="start">
        <Text variant="body-1">Read some documents first: there&apos;s nothing to export yet.</Text>
        <LinkButton href="/demo" color="primary" size="large" arrow>
          Open the load board
        </LinkButton>
      </View>
    )

  return (
    <View gap={6}>
      {error && (
        <Alert color="critical" title="Export failed">
          {error}
        </Alert>
      )}
      <Card padding={5}>
        <View gap={4}>
          <Text as="h2" variant="featured-5" weight="bold">
            CSV for any spreadsheet or TMS import
          </Text>
          <Text variant="body-2" color="neutral-faded">
            One row per load with the verdict and the problems, or one row per value with its confidence and who checked it. Cells
            that start with =, +, - or @ are escaped so a spreadsheet won&apos;t run them as formulas.
          </Text>
          <View direction="row" gap={3}>
            <Button color="primary" size="large" icon={DownloadIcon} loading={busy === "loads"} onClick={() => download("loads")}>
              Loads CSV
            </Button>
            <Button variant="outline" size="large" icon={DownloadIcon} loading={busy === "fields"} onClick={() => download("fields")}>
              Every value CSV
            </Button>
          </View>
          {loads.length > 0 && (
            <Table attributes={{ tabIndex: 0, role: "region", "aria-label": "Loads to export" }}>
                <Table.Row>
                  <Table.Heading>Load</Table.Heading>
                  <Table.Heading>Agreed</Table.Heading>
                  <Table.Heading>Billed</Table.Heading>
                  <Table.Heading>Verdict</Table.Heading>
                </Table.Row>
                {loads.map((l) => (
                  <Table.Row key={l.load_number}>
                    <Table.Cell>
                      <span className="value">{l.load_number}</span>
                    </Table.Cell>
                    <Table.Cell>
                      <span className="value">{l.agreed ?? "—"}</span>
                    </Table.Cell>
                    <Table.Cell>
                      <span className="value">{l.billed ?? "—"}</span>
                    </Table.Cell>
                    <Table.Cell>
                      <VerdictBadge verdict={l.verdict} />
                    </Table.Cell>
                  </Table.Row>
                ))}
            </Table>
          )}
        </View>
      </Card>
      <Card padding={5}>
        <View gap={4}>
          <Text as="h2" variant="featured-5" weight="bold">
            Google Sheets
          </Text>
          <Text variant="body-2" color="neutral-faded">
            Appends one row per load to a sheet you choose, using a Google service account that has been given access to that one
            sheet. The send needs the admin token, so visitors can&apos;t write to it.
          </Text>
          {health?.sheets ? (
            <View gap={3}>
              <FormControl>
                <FormControl.Label>Admin token</FormControl.Label>
                <TextField name="token" size="large" value={token} onChange={({ value }) => setToken(value)} inputAttributes={{ type: "password", autoComplete: "off" }} />
              </FormControl>
              <View direction="row">
                <Button color="primary" size="large" onClick={sheets} loading={busy === "sheets"} disabled={!token}>
                  Add the loads to the sheet
                </Button>
              </View>
              {sent && <Alert color="positive">{sent}</Alert>}
            </View>
          ) : (
            <Alert color="neutral" title="Switched off on this demo" attributes={{ "data-testid": "sheets-off" }}>
              It needs a Google Cloud service account (GOOGLE_SERVICE_ACCOUNT_JSON), the sheet&apos;s ID (LADEBOOK_SHEET_ID) and an admin
              token (LADEBOOK_ADMIN_TOKEN) on the API. Not yet tested against a live Google account.
            </Alert>
          )}
        </View>
      </Card>
    </View>
  )
}
