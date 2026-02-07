import type { Metadata } from "next";
import { Source_Sans_3, Space_Grotesk } from "next/font/google";
import "./globals.css";

const heading = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-heading",
});
const body = Source_Sans_3({ subsets: ["latin"], variable: "--font-body" });

export const metadata: Metadata = {
  title: "Enterprise Document Intelligence",
  description: "RAG + extraction platform for professional teams",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${heading.variable} ${body.variable} dark`}>
      <body className="antialiased min-h-screen bg-background text-foreground selection:bg-primary/30">
        <div className="bg-mesh" aria-hidden="true" />
        {children}
      </body>
    </html>
  );
}
