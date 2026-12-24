/** Ladebook's mark: two stacked slips, the top one ticked. */
export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect x="7" y="3" width="19" height="24" rx="2" fill="#c9b994" />
      <rect x="4" y="6" width="19" height="24" rx="2" fill="#1d4f91" />
      <path d="M8 13h11M8 17.5h7" stroke="#f3ecdc" strokeWidth="2" strokeLinecap="round" />
      <path d="m10.5 23.5 2.5 2.5 5-5.5" stroke="#f3ecdc" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
