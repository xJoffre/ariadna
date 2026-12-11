import type { Metadata } from "next";
import { Fraunces, Geist } from "next/font/google";

import "./tokens.css";
import "./globals.css";

const text = Fraunces({ subsets: ["latin"], variable: "--font-text", axes: ["opsz"] });
const ui = Geist({ subsets: ["latin"], variable: "--font-ui" });

export const metadata: Metadata = {
  title: "Ariadna",
  icons: "/spool.svg",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${text.variable} ${ui.variable}`}>
      <body>{children}</body>
    </html>
  );
}
