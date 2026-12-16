import type { Metadata } from "next";
import { Montserrat } from "next/font/google";

import "./tokens.css";
import "./globals.css";

const ui = Montserrat({ subsets: ["latin"], variable: "--font-ui" });

export const metadata: Metadata = {
  title: "Ariadna",
  icons: "/logo.svg",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={ui.variable}>
      <body>{children}</body>
    </html>
  );
}
