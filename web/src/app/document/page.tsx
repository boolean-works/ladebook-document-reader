import type { Metadata } from "next"
import { Suspense } from "react"
import { Container, Skeleton, Text, View } from "reshaped"
import { DocumentView } from "@/components/document-view"

export const metadata: Metadata = {
  title: "Document",
  description: "Every value read from the document, how sure the reader is, and where it sits on the page.",
}

export default function DocumentPage() {
  return (
    <Container width="1200px">
      <View paddingBlock={{ s: 6, l: 10 }} gap={4}>
        <Text as="p" variant="body-2" color="neutral-faded" attributes={{ style: { maxWidth: "72ch" } }}>
          Every value read from this document, how sure the reader is, and where it sits on the page. Choose a value to see it
          highlighted, check it or correct it.
        </Text>
        <Suspense fallback={<Skeleton height="640px" borderRadius="medium" />}>
          <DocumentView />
        </Suspense>
      </View>
    </Container>
  )
}
