import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "./providers";
import { SwRegister } from "@/components/SwRegister";

export const metadata: Metadata = {
  title: "AI Консультант університету",
  description: "Ваш персональний AI-помічник для вступу до університету",
  applicationName: "AI Consultant",
  manifest: "/manifest.json",
  icons: {
    icon: "/favicon.ico",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  themeColor: "#2563eb",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uk" suppressHydrationWarning>
      <body className="min-h-screen bg-white text-gray-900 antialiased dark:bg-gray-900 dark:text-gray-100" suppressHydrationWarning>
        <Providers>{children}</Providers>
        <SwRegister />
      </body>
    </html>
  );
}
