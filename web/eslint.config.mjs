import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    // Copied from pdfjs-dist at build time, and the CommonJS config the Reshaped theme CLI requires.
    "public/pdf.worker.min.mjs",
    "reshaped.config.cjs",
    "test-results/**",
  ]),
]);

export default eslintConfig;
