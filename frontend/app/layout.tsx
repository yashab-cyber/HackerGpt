import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "HackGPT — Authorized AI Security Assessment Platform",
  description:
    "AI-powered penetration testing assistant, attack surface inventory, vulnerability intelligence, safe validation, and professional security reporting.",
  icons: {
    icon: "/hackgpt-logo.png",
    apple: "/hackgpt-logo.png",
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
