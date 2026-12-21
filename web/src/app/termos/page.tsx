import type { Metadata } from "next";
import Link from "next/link";

import { LinkExterno } from "@/components/comuns";
import { tabelaDeTraducao } from "@/lib/dados";
import { VersaoTraducao as Versao } from "@/components/versao-traducao";

export const metadata: Metadata = { title: "O que cada termo quer dizer" };

export default async function Termos() {
  const t = await tabelaDeTraducao();
  const itens = [...t.itens].sort((a, b) => a.termo_oficial.localeCompare(b.termo_oficial, "pt-BR"));
  return (
    <>
      <h1 className="text-3xl font-bold">O que cada termo quer dizer</h1>
      <p className="mt-4">
        Os dados do governo usam termos técnicos. Esta é a nossa tabela de tradução: cada termo
        oficial, o que ele quer dizer em linguagem simples e de onde vem a explicação.
      </p>

      {itens.length === 0 ? (
        <p className="mt-6">A tabela de tradução está em preparação.</p>
      ) : (
        <ul className="mt-6 space-y-4">
          {itens.map((i) => (
            <li key={i.slug} className="cartao">
              <h2 className="text-xl font-semibold">
                <Link href={`/termos/${i.slug}`}>{i.traducao}</Link>
              </h2>
              <p className="text-sm text-muted-foreground">Termo oficial: {i.termo_oficial}</p>
              <p className="mt-2">{i.explicacao}</p>
              <p className="mt-2 text-sm">
                De onde vem esta explicação:{" "}
                <LinkExterno href={i.fonte_url} aviso="abre em nova aba, site do Congresso">
                  {i.fonte_titulo}
                </LinkExterno>
              </p>
            </li>
          ))}
        </ul>
      )}

      <Versao
        versao={t.versao}
        publicadaEm={t.publicada_em}
        responsavel={t.responsavel}
        aprovadaPor={t.aprovada_por}
        nota={t.nota}
      />
    </>
  );
}
