"use client"

import { Reshaped } from "reshaped"

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <Reshaped theme="ladebook" defaultColorMode="light">
      {children}
    </Reshaped>
  )
}
