import type { Metadata } from "next";
import Link from "next/link";

import { BotaoCopiar } from "@/components/botao-copiar";
import { LinkExterno, SemDados } from "@/components/comuns";
import { obterCitacao, SemDadosAinda, type Citacao, type EmendaDetalhe } from "@/lib/api";
import { urlDoSite } from "@/lib/dados";

import { carregarEmenda } from "../carregar";

export const metadata: Metadata = { title: "Citar esta emenda" };

export default async function CitarEmenda({ params }: PageProps<"/emendas/[id_emenda]/citar">) {
  const { id_emenda } = await params;
  let e: EmendaDetalhe;
  let c: Citacao;
  try {
    e = await carregarEmenda(id_emenda);
    c = await obterCitacao(e.id_emenda);
  } catch (err) {
    if (err instanceof SemDadosAinda) return <SemDados titulo="Citar esta emenda" />;
    throw err;
  }
  // A API monta o link com o endereço dela; aqui usamos o endereço público do site.
  const urlPermanente = `${await urlDoSite()}/emendas/${encodeURIComponent(e.id_emenda)}`;
  const texto = c.texto.split(c.url_permanente).join(urlPermanente);
  const titulo = e.codigo_oficial
    ? `Citar a emenda ${e.id_emenda}`
    : `Citar a emenda de ${e.ano} sem código na fonte`;

  return (
    <>
      <p>
        <Link href={`/emendas/${encodeURIComponent(e.id_emenda)}`}>Voltar à emenda</Link>
      </p>
      <h1 className="mt-2 text-3xl font-bold">{titulo}</h1>
      <p className="mt-4 text-lg">{e.resposta}</p>

      <section aria-labelledby="citacao" className="mt-8">
        <h2 id="citacao" className="text-xl font-semibold">
          Texto para citar
        </h2>
        <blockquote className="cartao mt-3 border-l-4 border-l-primary select-all">
          <p>{texto}</p>
        </blockquote>
        <BotaoCopiar texto={texto} />
        {!e.codigo_oficial ? (
          <p className="mt-2">
            Esta emenda não tem código na fonte. O identificador {e.id_emenda} foi criado pelo
            Rastro, não pelo governo.
          </p>
        ) : null}
      </section>

      <section aria-labelledby="links" className="mt-8">
        <h2 id="links" className="text-xl font-semibold">
          Links para conferir
        </h2>
        <dl className="mt-3 space-y-3">
          <div>
            <dt className="text-sm text-muted-foreground">Página permanente no Rastro</dt>
            <dd className="break-all">
              <Link href={`/emendas/${encodeURIComponent(e.id_emenda)}`}>{urlPermanente}</Link>
            </dd>
          </div>
          <div>
            <dt className="text-sm text-muted-foreground">Página da emenda na fonte</dt>
            <dd className="break-all">
              <LinkExterno href={c.url_fonte}>{c.url_fonte}</LinkExterno>
            </dd>
          </div>
          <div>
            <dt className="text-sm text-muted-foreground">Data dos dados</dt>
            <dd>{c.dados_de}</dd>
          </div>
        </dl>
      </section>

      <p className="aviso mt-8">
        Confira na fonte antes de publicar. “Pago” quer dizer que o dinheiro saiu do governo
        federal; não diz como ele foi usado.
      </p>
    </>
  );
}
