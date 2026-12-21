import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { LinkExterno, LinkTermo, nomeAutor, SemDados, tituloEmenda } from "@/components/comuns";
import { ParaQuemFoiPago } from "@/components/favorecidos";
import { SemDadosAinda, type EmendaDetalhe } from "@/lib/api";
import { urlDoSite } from "@/lib/dados";
import {
  capitalizar,
  formatarData,
  formatarDataHora,
  formatarNumero,
  formatarReais,
  maiorQueZero,
} from "@/lib/formato";
import { AUTOR_TIPO, TIPO_EMENDA } from "@/lib/rotulos";

import { carregarEmenda } from "./carregar";

export async function generateMetadata({
  params,
}: PageProps<"/emendas/[id_emenda]">): Promise<Metadata> {
  const { id_emenda } = await params;
  try {
    const e = await carregarEmenda(id_emenda);
    const titulo = tituloEmenda(e);
    const url = `${await urlDoSite()}/emendas/${encodeURIComponent(e.id_emenda)}`;
    return {
      title: titulo,
      description: e.resposta,
      alternates: { canonical: url },
      openGraph: { title: titulo, description: e.resposta, url, type: "article", locale: "pt_BR" },
    };
  } catch {
    // 404 e 503 são tratados pela página; aqui só não quebramos o <head>.
    return { title: "Emenda" };
  }
}

export default async function PaginaEmenda({ params }: PageProps<"/emendas/[id_emenda]">) {
  const { id_emenda } = await params;
  let e: EmendaDetalhe;
  try {
    e = await carregarEmenda(id_emenda);
  } catch (err) {
    if (err instanceof SemDadosAinda) return <SemDados titulo="Emenda" />;
    throw err;
  }
  const urlPermanente = `${await urlDoSite()}/emendas/${encodeURIComponent(e.id_emenda)}`;
  const whatsapp = `https://wa.me/?text=${encodeURIComponent(`${e.resposta} ${urlPermanente}`)}`;

  return (
    <article>
      <h1 className="text-3xl font-bold">{tituloEmenda(e)}</h1>
      <p className="mt-4 text-xl leading-relaxed font-medium">{e.resposta}</p>

      <section aria-labelledby="compartilhar" className="cartao mt-6">
        <h2 id="compartilhar" className="text-lg font-semibold">
          Compartilhar ou citar
        </h2>
        <ul className="lista-links mt-1">
          <li>
            <a href={whatsapp} target="_blank" rel="noopener noreferrer">
              Compartilhar no WhatsApp <span className="text-[0.9em]">(abre o aplicativo)</span>
            </a>
          </li>
          <li>
            <Link href={`/emendas/${encodeURIComponent(e.id_emenda)}/citar`}>
              Citar esta emenda
            </Link>
          </li>
        </ul>
        <p className="mt-2">
          <span className="block text-sm text-muted-foreground">
            Link permanente desta página (selecione para copiar):
          </span>
          <code className="block break-all select-all">
            {urlPermanente}
          </code>
        </p>
      </section>

      <Secao id="para-onde" titulo="Para onde">
        <p>
          {e.abrangencia === "municipal" && e.municipio_codigo_ibge ? (
            <Link href={`/municipios/${e.municipio_codigo_ibge}`}>
              {e.municipio_nome ?? e.localidade} (PB)
            </Link>
          ) : e.abrangencia === "estadual" ? (
            "Paraíba (estado todo)"
          ) : (
            "Várias localidades da Paraíba"
          )}
        </p>
        <p className="text-sm text-muted-foreground">Como está na fonte: {e.localidade}</p>
      </Secao>

      <Secao id="quem-indicou" titulo="Quem indicou">
        <p>{nomeAutor(e)}</p>
        {e.autor_tipo === "individual" ? (
          <p className="text-sm text-muted-foreground">{AUTOR_TIPO.individual}</p>
        ) : null}
      </Secao>

      <Secao id="para-que" titulo="Para quê">
        <dl className="space-y-2">
          <Item rotulo="Área">{e.funcao}</Item>
          <Item rotulo="Subárea">{e.subfuncao}</Item>
          <Item rotulo="Ação do orçamento">{capitalizar(e.acao)}</Item>
          <Item rotulo="Tipo de emenda">{TIPO_EMENDA[e.tipo_emenda] ?? e.tipo_emenda}</Item>
        </dl>
      </Secao>

      <Secao id="fase" titulo="Fase atual">
        <p className="text-lg font-semibold">{e.fase.traducao}</p>
        <p>{e.fase.explicacao}</p>
        <LinkTermo slug={e.fase.termo_slug} sobre={e.fase.traducao} />
      </Secao>

      <Secao id="valores" titulo="Valores">
        <dl className="divide-y divide-border">
          <Valor rotulo="Reservado" valor={e.valores.empenhado} termo="empenhado" />
          <Valor rotulo="Conferido para pagar" valor={e.valores.liquidado} termo="liquidado" />
          {maiorQueZero(e.valores.rap_cancelado) ? (
            <Valor rotulo="Cancelado depois" valor={e.valores.rap_cancelado} termo="restos-a-pagar" />
          ) : null}
          <Valor rotulo="Reservado, descontado o cancelado" valor={e.valores.valor_final} />
          <Valor rotulo="Pago no ano da emenda" valor={e.valores.pago} termo="pago" />
          {maiorQueZero(e.valores.rap_pago) ? (
            <Valor rotulo="Pago nos anos seguintes" valor={e.valores.rap_pago} termo="restos-a-pagar" />
          ) : null}
          <Valor rotulo="Total pago" valor={e.valores.valor_pago_total} destaque />
        </dl>
      </Secao>

      <Secao id="para-quem" titulo="Para quem foi pago">
        <ParaQuemFoiPago
          favorecidos={e.favorecidos ?? []}
          naoIdentificados={e.nao_identificados ?? []}
        />
      </Secao>

      <div className="aviso mt-8" role="note">
        <p>{e.aviso}</p>
        {e.tipo_emenda === "individual_transferencia_especial" ? (
          <p className="mt-2">
            Transferência especial: o dinheiro vai direto para o caixa da prefeitura ou do estado,
            sem finalidade definida antes. Depois do pagamento, o uso não aparece nos dados
            federais.
          </p>
        ) : null}
      </div>

      <Secao id="origem" titulo="De onde vêm estes dados">
        <dl className="space-y-2">
          <Item rotulo="Fonte">{e.origem.fonte}</Item>
          <Item rotulo="Arquivo">{e.origem.arquivo}</Item>
          <Item rotulo="Linha do arquivo">{formatarNumero(e.origem.linha)}</Item>
          <Item rotulo="Atualização (lote)">{e.origem.lote}</Item>
          <Item rotulo="Dados publicados pela fonte em">
            <time dateTime={e.origem.data_referencia}>{formatarData(e.origem.data_referencia)}</time>
          </Item>
          <Item rotulo="Copiados pelo Rastro em">
            <time dateTime={e.origem.extraido_em}>{formatarDataHora(e.origem.extraido_em)}</time>
          </Item>
        </dl>
        <p className="mt-4">
          <LinkExterno href={e.origem.url_fonte}>Ver na fonte</LinkExterno>
        </p>
      </Secao>
    </article>
  );
}

function Secao({ id, titulo, children }: { id: string; titulo: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="mt-8">
      <h2 id={id} className="mb-2 text-2xl font-semibold">
        {titulo}
      </h2>
      {children}
    </section>
  );
}

function Item({ rotulo, children }: { rotulo: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-muted-foreground">{rotulo}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function Valor({
  rotulo,
  valor,
  termo,
  destaque = false,
}: {
  rotulo: string;
  valor: string;
  termo?: string;
  destaque?: boolean;
}) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-4 py-2">
      <dt className={destaque ? "font-semibold" : undefined}>
        {rotulo}
        {termo ? (
          <>
            {" "}
            <LinkTermo slug={termo} sobre={rotulo} />
          </>
        ) : null}
      </dt>
      <dd className={`tabular-nums ${destaque ? "text-lg font-bold" : "font-semibold"}`}>
        {formatarReais(valor)}
      </dd>
    </div>
  );
}
