"use client"

import NextLink from "next/link"
import type { ComponentProps } from "react"
import { Button } from "reshaped"
import { ArrowIcon } from "./icons"

type Props = Omit<ComponentProps<typeof Button>, "render" | "href" | "endIcon" | "icon" | "onClick"> & { href: string; arrow?: boolean }

/** A Reshaped Button that navigates with Next's client router. */
export function LinkButton({ href, arrow, ...rest }: Props) {
  return (
    <Button
      {...rest}
      href={href}
      endIcon={arrow ? ArrowIcon : undefined}
      render={(p) => <NextLink {...(p as Omit<ComponentProps<typeof NextLink>, "href">)} href={href} />}
    />
  )
}
