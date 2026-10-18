import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { SkipLink } from "@/components/Header";
import { StoreProvider } from "@/lib/store";
import "./globals.css";

// Downloaded at build time and self-hosted: no font CDN at runtime.
const inter = Inter({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-inter" });

// No metadata title: Next re-inserts it after each navigation and would overwrite the
// per-route title from useDocumentTitle (WCAG 2.4.2). The static <title> below is the
// server-rendered default, and the layout never re-renders it.
export const metadata: Metadata = {
  description: "Which three should I claim first? An estimate-only plan for support in Glasgow and Scotland.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-GB" className={inter.variable}>
      <head>
        <title>Unclaimed</title>
      </head>
      <body>
        <SkipLink />
        <StoreProvider>{children}</StoreProvider>
      </body>
    </html>
  );
}
