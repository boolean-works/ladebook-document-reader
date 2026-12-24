"use client"

import NextLink from "next/link"
import { usePathname } from "next/navigation"
import { Badge, Container, Text, View } from "reshaped"
import { LinkButton } from "./link-button"
import { Logo } from "./logo"
import { reviewCount, useWorkspace } from "@/lib/store"

const NAV = [
  { href: "/demo", label: "Load board" },
  { href: "/review", label: "Review" },
  { href: "/export", label: "Export" },
  { href: "/how-it-works", label: "How it works" },
] as const

export function Header() {
  const path = usePathname()
  const ws = useWorkspace()
  const toReview = ws ? reviewCount(ws) : 0
  return (
    <View as="header" backgroundColor="elevation-base" borderColor="neutral-faded" borderBottom>
      <Container width="1200px">
        <View direction={{ s: "column", l: "row" }} align={{ s: "stretch", l: "center" }} justify="space-between" gap={{ s: 0, l: 2 }} paddingBlock={2}>
          <NextLink href="/" className="flex min-h-11 items-center gap-2 no-underline" style={{ color: "inherit" }}>
            <Logo />
            <Text variant="featured-6" weight="bold" as="span">
              Ladebook
            </Text>
          </NextLink>
          <View as="nav" attributes={{ "aria-label": "Main" }} direction="row" gap={1} wrap={false} className="nav-strip">
            {NAV.map((n) => {
              const active = path === n.href || (n.href === "/demo" && path === "/document")
              return (
                <LinkButton
                  key={n.href}
                  href={n.href}
                  variant="ghost"
                  size="large"
                  color={active ? "primary" : "neutral"}
                  highlighted={active}
                  attributes={{ "aria-current": active ? "page" : undefined }}
                >
                  {n.label}
                  {n.href === "/review" && toReview > 0 && (
                    <Badge size="small" color="warning" rounded attributes={{ "aria-label": `${toReview} fields to check` }}>
                      {toReview}
                    </Badge>
                  )}
                </LinkButton>
              )
            })}
          </View>
        </View>
      </Container>
    </View>
  )
}
