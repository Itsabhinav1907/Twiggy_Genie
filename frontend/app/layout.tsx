
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "Twiggy Genie | Smart Food Ordering Assistant",
    template: "%s | Twiggy Genie",
  },
  description:
    "Discover restaurants, explore menus, and place food orders with Twiggy Genie, your intelligent AI-powered food ordering assistant.",
  applicationName: "Twiggy Genie",
  keywords: [
    "Twiggy Genie",
    "AI food ordering",
    "restaurant discovery",
    "food ordering assistant",
    "Gemini AI",
    "MCP integration",
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
