import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Property-Mate Enterprise | LEGIT AI Property Intelligence",
  description:
    "Analyze. Verify. Trust. Evidence-driven Indian property due diligence, 10-section intelligence reporting, geospatial verification, and LEGIT AI.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-white text-slate-900 antialiased selection:bg-amber-200/60">
        {children}
      </body>
    </html>
  );
}
