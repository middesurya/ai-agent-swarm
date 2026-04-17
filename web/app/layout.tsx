import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "AI Trading Insights",
  description:
    "Weekly, Reddit-sourced pain points in algorithmic and quantitative trading, analyzed rigorously.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <Link href="/" className="brand">
            AI Trading Insights
          </Link>
          <nav>
            <Link href="/archive">Archive</Link>
            <Link href="/subscribe">Subscribe</Link>
          </nav>
        </header>
        <main className="site-main">{children}</main>
        <footer className="site-footer">
          <p>
            Educational content only. Not financial advice. Built by the{" "}
            <a
              href="https://github.com/middesurya/ai-agent-swarm"
              target="_blank"
              rel="noreferrer"
            >
              ai-agent-swarm
            </a>{" "}
            pipeline.
          </p>
        </footer>
      </body>
    </html>
  );
}
