import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VideoMind | AI Video Assistant",
  description:
    "Understand YouTube videos with AI-powered summaries, transcripts, and conversations.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
