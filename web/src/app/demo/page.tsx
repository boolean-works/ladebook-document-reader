import type { Metadata } from "next"
import { Container, Text, View } from "reshaped"
import { Board } from "@/components/board"

export const metadata: Metadata = {
  title: "Load board",
  description: "Read a load's paperwork and see whether the carrier can be paid: every check, every value and where it came from.",
}

export default function DemoPage() {
  return (
    <Container width="1200px">
      <View gap={8} paddingBlock={{ s: 8, l: 12 }}>
        <View gap={2} maxWidth="72ch">
          <Text as="h1" variant={{ s: "featured-2", l: "featured-1" }} weight="bold">
            Load board
          </Text>
          <Text as="p" variant="body-1" color="neutral-faded">
            Read the paperwork for a load and Ladebook checks the documents against each other. Anything it isn&apos;t sure of goes to
            the review queue; nothing is paid or sent from here.
          </Text>
        </View>
        <Board />
      </View>
    </Container>
  )
}
