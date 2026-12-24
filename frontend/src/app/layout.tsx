import type { Metadata } from "next";
import { Cairo, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-jakarta",
  display: "swap",
});

const cairo = Cairo({
  subsets: ["arabic", "latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-cairo",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Sahahly AI Sales Platform | Teacher Lead Qualification & Sales Dashboard",
  description:
    "Internal Sahahly EdTech AI sales assistant and sales operations dashboard for teacher engagement, RAG qualification, deterministic lead scoring, and human sales handoff.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${plusJakarta.variable} ${cairo.variable}`}>
      <body className="min-h-screen bg-sahahly-bg text-sahahly-navy antialiased">{children}</body>
    </html>
  );
}
