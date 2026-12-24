import type { Metadata } from "next"
import { Container, Text, View } from "reshaped"
import { ExportPanel } from "@/components/export-panel"

export const metadata: Metadata = {
  title: "Export",
  description: "Download the checked loads as CSV, or append them to a Google Sheet.",
}

export default function ExportPage() {
  return (
    <Container width="1200px">
      <View gap={8} paddingBlock={{ s: 8, l: 12 }}>
        <View gap={2} maxWidth="72ch">
          <Text as="h1" variant={{ s: "featured-2", l: "featured-1" }} weight="bold">
            Export
          </Text>
          <Text as="p" variant="body-1" color="neutral-faded">
            Take the checked loads to carrier pay or your TMS. Exports include the corrections people made in the review queue.
          </Text>
        </View>
        <ExportPanel />
      </View>
    </Container>
  )
}
