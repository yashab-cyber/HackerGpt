import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "HackerGPT — Authorized AI Security Assessment Platform",
  description:
    "AI-powered penetration testing assistant, attack surface inventory, vulnerability intelligence, safe validation, and professional security reporting.",
  icons: {
    icon: "/hackergpt-main-logo.jpg",
    apple: "/hackergpt-main-logo.jpg",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
