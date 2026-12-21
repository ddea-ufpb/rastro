import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";

import { LinkExterno } from "@/components/comuns";
import { obterTermo } from "@/lib/api";
import { tabelaDeTraducao } from "@/lib/dados";

import { VersaoTraducao as Versao } from "@/components/versao-traducao";

const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;

const carregar = cache(async (slug: string) => {
  if (!SLUG.test(slug) || slug.length > 60) notFound();
  return obterTermo(slug);
});

export async function generateMetadata({ params }: PageProps<"/termos/[slug]">): Promise<Metadata> {
  try {
    const t = await carregar((await params).slug);
    return { title: `${t.termo_oficial}: o que quer dizer`, description: t.traducao };
  } catch {
    // O 404 é tratado pela página.
    return { title: "Termo" };
  }
}

export default async function PaginaTermo({ params }: PageProps<"/termos/[slug]">) {
  const { slug } = await params;
  const [t, tabela] = await Promise.all([carregar(slug), tabelaDeTraducao()]);
  return (
    <>
      <p>
        <Link href="/termos">Ver todos os termos</Link>
      </p>
      <h1 className="mt-2 text-3xl font-bold">{t.termo_oficial}</h1>
      <p className="mt-1 text-sm text-muted-foreground">Termo oficial, usado nos dados do governo</p>
      <p className="mt-4 text-2xl font-semibold">{t.traducao}</p>
      <p className="mt-3 text-lg">{t.explicacao}</p>
      <p className="mt-6">
        De onde vem esta explicação:{" "}
        <LinkExterno href={t.fonte_url} aviso="abre em nova aba, site do Congresso">
          {t.fonte_titulo}
        </LinkExterno>
      </p>
      <Versao
        versao={tabela.versao}
        publicadaEm={tabela.publicada_em}
        responsavel={tabela.responsavel}
        aprovadaPor={tabela.aprovada_por}
        nota={tabela.nota}
      />
    </>
  );
}
