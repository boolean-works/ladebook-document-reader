import type { Metadata } from "next"
import { Container, Text, View } from "reshaped"
import { ReviewQueue } from "@/components/review-queue"

export const metadata: Metadata = {
  title: "Review queue",
  description: "Every value the reader wasn't sure of, ready to confirm or correct. The load checks run again as you go.",
}

export default function ReviewPage() {
  return (
    <Container width="1200px">
      <View gap={8} paddingBlock={{ s: 8, l: 12 }}>
        <View gap={2} maxWidth="72ch">
          <Text as="h1" variant={{ s: "featured-2", l: "featured-1" }} weight="bold">
            Review queue
          </Text>
          <Text as="p" variant="body-1" color="neutral-faded">
            Values read with less than 90% confidence, and values that weren&apos;t found, wait here for a person. Confirm what&apos;s
            right, type what isn&apos;t, and the load checks run again straight away.
          </Text>
        </View>
        <ReviewQueue />
      </View>
    </Container>
  )
}
