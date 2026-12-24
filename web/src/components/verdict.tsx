"use client"

import { Badge, Icon, Text } from "reshaped"
import { AlertIcon, CheckIcon, StopIcon } from "./icons"

const VERDICT = {
  ready: { label: "Ready to pay", color: "positive", icon: CheckIcon },
  hold: { label: "Hold", color: "critical", icon: StopIcon },
  review: { label: "Check first", color: "warning", icon: AlertIcon },
} as const

export function VerdictBadge({ verdict }: { verdict: keyof typeof VERDICT }) {
  const v = VERDICT[verdict]
  return (
    <Badge color={v.color} icon={v.icon} size="large">
      {v.label}
    </Badge>
  )
}

const SEVERITY = {
  fail: { color: "critical", icon: StopIcon, label: "Problem" },
  warn: { color: "warning", icon: AlertIcon, label: "Check" },
  pass: { color: "positive", icon: CheckIcon, label: "Passed" },
} as const

/** A coloured icon with a hidden text label, so the colour isn't the only signal. */
export function SeverityIcon({ severity, size = 5 }: { severity: keyof typeof SEVERITY; size?: number }) {
  const s = SEVERITY[severity]
  return (
    <Text color={s.color} as="span" attributes={{ style: { display: "inline-flex", paddingTop: 2 } }}>
      <Icon svg={s.icon} size={size} attributes={{ role: "img", "aria-label": s.label }} />
    </Text>
  )
}
