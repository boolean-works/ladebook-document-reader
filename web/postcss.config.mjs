import path from "node:path"

// Tailwind v4 plus the two plugins Reshaped's component CSS needs for its viewport custom media.
const config = {
  plugins: {
    "@tailwindcss/postcss": {},
    "@csstools/postcss-global-data": { files: [path.resolve("src/themes/ladebook/media.css")] },
    "postcss-custom-media": {},
  },
}

export default config
