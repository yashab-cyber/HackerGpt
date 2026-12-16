import type { Metadata } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-sans",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
});

const siteUrl = process.env.VERCEL_PROJECT_PRODUCTION_URL
  ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
  : process.env.GITHUB_PAGES === "true"
    ? "https://yashab-cyber.github.io/NovaDroid"
    : "https://novadroid-opal.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: "NovaDroid — Privacy-First Android AI Companion",
  description:
    "NovaDroid pairs on-device models, 128-dim semantic RAG memory, consent-gated screen OCR, and confirmation-gated Android automation across 14 Kotlin modules and a FastAPI companion backend.",
  openGraph: {
    type: "website",
    title: "NovaDroid — Privacy-First Android AI Companion",
    description:
      "14-module Kotlin/Compose Android AI operating companion with hybrid local/cloud routing, encrypted Room memory, Knowledge Graph, and optional FastAPI sync.",
    images: ["/logo.png"],
  },
  twitter: {
    card: "summary",
    site: "@yashabcyber7",
    title: "NovaDroid — Privacy-First Android AI Companion",
    description:
      "14-module Kotlin/Compose Android AI operating companion with hybrid local/cloud routing, encrypted Room memory, Knowledge Graph, and optional FastAPI sync.",
    images: ["/logo.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      data-theme="dark"
      suppressHydrationWarning
      className={`${plusJakartaSans.variable} ${jetbrainsMono.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
