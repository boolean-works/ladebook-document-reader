import { LinkButton } from "@/components/link-button"
import { Container, Text, View } from "reshaped"

export default function NotFound() {
  return (
    <Container width="1200px">
      <View gap={4} paddingBlock={20} align="start">
        <Text variant="body-2" weight="semibold" color="primary">
          404
        </Text>
        <Text as="h1" variant="featured-1" weight="bold">
          That page isn&apos;t in the file.
        </Text>
        <LinkButton color="primary" size="large" href="/demo">
          Open the load board
        </LinkButton>
      </View>
    </Container>
  )
}
