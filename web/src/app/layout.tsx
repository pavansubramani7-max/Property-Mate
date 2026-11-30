import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LEGIT AI | Property-Mate Enterprise Intelligence",
  description:
    "Grounded, multilingual Indian property intelligence, due diligence, and legal-tech AI assistant powered by Property-Mate.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="min-h-screen antialiased selection:bg-amber-500/30">
        {children}
      </body>
    </html>
  );
}
