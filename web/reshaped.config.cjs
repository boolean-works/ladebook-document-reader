// Ladebook's Reshaped theme. Regenerate with: pnpm theme
const { generateThemeColors } = require("@reshaped/theming")

const sans = "var(--font-body), ui-sans-serif, system-ui, sans-serif"
const display = "var(--font-display), var(--font-body), ui-sans-serif, sans-serif"

module.exports = {
  themes: {
    ladebook: {
      color: generateThemeColors({
        primary: "#1d4f91", // carbon-copy ink
        neutral: "#5f5a50", // kraft and pencil
        positive: "#1f7a4d",
        critical: "#b3261e",
        warning: "#b26a00",
        brand: "#1d4f91",
      }),
      fontFamily: {
        headline: { family: display },
        title: { family: display },
        body: { family: sans },
      },
      radius: { small: { px: 3 }, medium: { px: 5 }, large: { px: 8 } },
    },
  },
  themeOptions: { colorContrastAlgorithm: "wcag" },
}
