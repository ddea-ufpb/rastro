import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";

import { Rodape } from "@/components/rodape";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "Rastro: emendas parlamentares na Paraíba",
    template: "%s · Rastro",
  },
  description:
    "Para onde foi o dinheiro das emendas parlamentares federais nos 223 municípios da Paraíba, em linguagem simples.",
};

const NAVEGACAO = [
  { href: "/", rotulo: "Início" },
  { href: "/municipios", rotulo: "Municípios" },
  { href: "/mudancas", rotulo: "O que mudou" },
  { href: "/termos", rotulo: "Termos" },
  { href: "/dados", rotulo: "Origem dos dados" },
  { href: "/avisos", rotulo: "Avisos" },
] as const;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="pt-BR"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col">
        <a href="#conteudo" className="pular-conteudo">
          Pular para o conteúdo
        </a>
        <header className="border-b-4 border-primary bg-muted">
          <div className="mx-auto w-full max-w-3xl px-4 py-3">
            <Link
              href="/"
              className="inline-block py-1 text-2xl font-bold tracking-tight text-foreground no-underline"
            >
              Rastro
              <span className="sr-only">: página inicial</span>
            </Link>
            <p className="text-sm text-muted-foreground">
              Emendas parlamentares federais nos municípios da Paraíba
            </p>
            <nav aria-label="Principal" className="mt-2">
              <ul className="flex flex-wrap gap-x-4 gap-y-0">
                {NAVEGACAO.map((item) => (
                  <li key={item.href}>
                    <Link href={item.href} className="inline-block py-2.5 font-medium">
                      {item.rotulo}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </header>
        <main id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-3xl flex-1 px-4 py-8 outline-none">
          {children}
        </main>
        <Rodape />
      </body>
    </html>
  );
}
