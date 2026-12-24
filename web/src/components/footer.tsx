import { Container, Link, Text, View } from "reshaped"

export function Footer() {
  return (
    <View as="footer" borderColor="neutral-faded" borderTop paddingBlock={8}>
      <Container width="1200px">
        <View gap={2}>
          <Text as="p" variant="body-2">
            Ladebook is a Boolean Works product ·{" "}
            <Link href="https://booleanworks.com" variant="underline">
              booleanworks.com
            </Link>
          </Text>
          <Text as="p" variant="caption-1" color="neutral-faded">
            Business details shown are sample content. Sweetgum Freight Brokerage and every carrier, shipper and consignee on the
            sample documents are fictional.
          </Text>
          <Text as="p" variant="caption-1" color="neutral-faded">
            Files you upload are read and handed straight back: the server keeps nothing. Your workspace stays in this browser.
          </Text>
        </View>
      </Container>
    </View>
  )
}
