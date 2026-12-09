import type { Metadata, Viewport } from "next";
import "@fontsource/atkinson-hyperlegible/latin-400.css";
import "@fontsource/atkinson-hyperlegible/latin-700.css";
import "./globals.css";

const nome = "Fatura Aberta";
const descricao = "Confira sua conta de energia residencial da Neoenergia Brasília, com cálculos e fontes.";

export const metadata: Metadata = {
  title: nome,
  description: descricao,
  manifest: "/manifest.webmanifest",
  openGraph: { title: nome, description: descricao, locale: "pt_BR", type: "website" },
  appleWebApp: { capable: true, title: nome, statusBarStyle: "default" },
  icons: { apple: [{ url: "/icones/180.png", sizes: "180x180", type: "image/png" }] },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#0B5D4B" },
    { media: "(prefers-color-scheme: dark)", color: "#0F1715" },
  ],
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
