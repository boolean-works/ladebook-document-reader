import type { Metadata, Viewport } from "next"
import { Archivo, IBM_Plex_Mono, Public_Sans } from "next/font/google"
import "./globals.css"
import { Providers } from "@/components/providers"
import { Header } from "@/components/header"
import { Footer } from "@/components/footer"

const display = Archivo({ subsets: ["latin"], variable: "--font-display", display: "swap", weight: ["600", "700"] })
const body = Public_Sans({ subsets: ["latin"], variable: "--font-body", display: "swap", weight: ["400", "500", "600", "700"] })
const mono = IBM_Plex_Mono({ subsets: ["latin"], variable: "--font-mono", display: "swap", weight: ["400", "500"] })

const SITE = "https://ladebook-document-reader.vercel.app"

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: "Ladebook: freight paperwork, read and cross-checked before you pay", template: "%s · Ladebook" },
  description:
    "Ladebook reads rate confirmations, bills of lading, proofs of delivery and carrier invoices, shows where each value came from and how sure it is, and flags the mismatch before the carrier gets paid.",
  openGraph: { type: "website", siteName: "Ladebook", url: SITE, images: [{ url: "/og.png", width: 1200, height: 630 }] },
  twitter: { card: "summary_large_image" },
}

export const viewport: Viewport = { themeColor: "#1d4f91" }

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en-US"
      data-rs-theme="ladebook"
      data-rs-color-mode="light"
      className={`${display.variable} ${body.variable} ${mono.variable}`}
    >
      <body>
        <a href="#main" className="skip-link">
          Skip to content
        </a>
        <Providers>
          <div className="flex min-h-dvh flex-col">
            <Header />
            <main id="main" className="flex-1">
              {children}
            </main>
            <Footer />
          </div>
        </Providers>
      </body>
    </html>
  )
}
