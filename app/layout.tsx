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
  title: "LedgerOps AI — Invoice Intelligence for Odoo",
  description: "Extract, verify, approve and sync supplier invoices to Odoo.",
  icons: {
    icon: "/favicon.svg",
    shortcut: "/favicon.svg",
  },
  openGraph: {
    title: "LedgerOps AI",
    description: "Invoices in. Odoo-ready entries out.",
    images: [{ url: "/og.png", width: 1732, height: 909, alt: "LedgerOps AI invoice automation workflow" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "LedgerOps AI",
    description: "Invoices in. Odoo-ready entries out.",
    images: ["/og.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        {children}
      </body>
    </html>
  );
}
