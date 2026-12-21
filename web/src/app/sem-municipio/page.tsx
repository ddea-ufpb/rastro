import type { Metadata } from "next";
import Link from "next/link";

import { ListaDeEmendas, Paginacao, SemDados, SeletorAno, SeletorEstado } from "@/components/comuns";
import {
  listarEmendasSemMunicipio,
  obterVersaoAtiva,
  SemDadosAinda,
  type PaginaEmendas,
  type Termo,
  type Traducao,
} from "@/lib/api";
import { tabelaDeTraducao, termosPorEstado } from "@/lib/dados";
import { consulta, ESTADOS, inteiro, umDe } from "@/lib/filtros";
import { plural } from "@/lib/formato";

const TITULO = "Emendas para o estado todo ou para várias cidades";

export const metadata: Metadata = { title: TITULO };

const ABRANGENCIAS = ["estadual", "multiplo"] as const;

export default async function SemMunicipio({ searchParams }: PageProps<"/sem-municipio">) {
  const sp = await searchParams;
  const abrangencia = umDe(sp, "abrangencia", ABRANGENCIAS);
  const ano = inteiro(sp, "ano", 2014, 2100);
  const estado = umDe(sp, "estado", ESTADOS);
  const pagina = inteiro(sp, "pagina", 1, 10000);
  const versao = inteiro(sp, "versao", 1, 1_000_000_000);
  const ignorado = [abrangencia, ano, estado, pagina, versao].some((f) => f.ignorado);

  let lista: PaginaEmendas;
  let redirecionada: boolean;
  let termos: Map<string, Termo>;
  let traducao: Traducao;
  let anoMaisRecente: number;
  try {
    const [resposta, t, tr, v] = await Promise.all([
      listarEmendasSemMunicipio({
        abrangencia: abrangencia.valor,
        ano: ano.valor,
        estado: estado.valor,
        pagina: pagina.valor,
        versao: versao.valor,
      }),
      termosPorEstado(),
      tabelaDeTraducao(),
      obterVersaoAtiva(),
    ]);
    lista = resposta.dados;
    redirecionada = resposta.redirecionada;
    termos = t;
    traducao = tr;
    anoMaisRecente = Number(v.data_referencia.slice(0, 4)) || 2014;
  } catch (e) {
    if (e instanceof SemDadosAinda) return <SemDados titulo={TITULO} />;
    throw e;
  }

  const anos: number[] = [];
  for (let a = anoMaisRecente; a >= 2014; a--) anos.push(a);
  const filtros = { abrangencia: abrangencia.valor, ano: ano.valor, estado: estado.valor };
  const temFiltro = Object.values(filtros).some((v) => v !== undefined);

  return (
    <>
      <h1 className="text-3xl font-bold">{TITULO}</h1>
      <p className="mt-4">
        Estas emendas foram registradas sem um município único: para a Paraíba inteira ou para
        “múltiplas” localidades. Por isso não aparecem como destinadas a nenhuma cidade.
      </p>
      <p className="aviso mt-4">
        Parte destes pagamentos pode ter sido feita a bancos públicos que repassam o dinheiro.
        Nesses casos, o destino final não aparece nos dados.
      </p>

      {redirecionada || (versao.valor !== undefined && lista.versao !== versao.valor) ? (
        <p className="aviso mt-4" role="status">
          Os dados foram atualizados enquanto você navegava; a lista recomeçou.
        </p>
      ) : null}
      {ignorado ? (
        <p className="aviso mt-4" role="status">
          Algum filtro do endereço não é válido e foi ignorado.
        </p>
      ) : null}

      <section aria-labelledby="filtros" className="mt-6">
        <h2 id="filtros" className="text-xl font-semibold">
          Filtrar a lista
        </h2>
        <form method="get" action="/sem-municipio" className="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="filtro-abrangencia" className="rotulo">
              Destino
            </label>
            <select
              id="filtro-abrangencia"
              name="abrangencia"
              defaultValue={abrangencia.valor ?? ""}
              className="campo"
            >
              <option value="">Estado todo e várias cidades</option>
              <option value="estadual">Paraíba (estado todo)</option>
              <option value="multiplo">Várias cidades</option>
            </select>
          </div>
          <SeletorAno anos={anos} valor={ano.valor} />
          <SeletorEstado termos={traducao.itens} valor={estado.valor} />
          <div className="flex flex-wrap items-center gap-4 sm:col-span-3">
            <button type="submit" className="botao">
              Aplicar filtros
            </button>
            {temFiltro ? <Link href="/sem-municipio">Limpar filtros</Link> : null}
          </div>
        </form>
      </section>

      <section aria-labelledby="lista" className="mt-8">
        <h2 id="lista" className="text-xl font-semibold">
          {plural(lista.total, "emenda encontrada", "emendas encontradas")}
        </h2>
        {lista.itens.length === 0 ? (
          <p className="mt-3">
            Nenhuma emenda sem município único {temFiltro ? "com esses filtros" : ""}
            {lista.total > 0 ? " nesta página" : ""}.{" "}
            {temFiltro ? <Link href="/sem-municipio">Limpar filtros</Link> : null}
          </p>
        ) : (
          <div className="mt-4">
            <ListaDeEmendas itens={lista.itens} termos={termos} mostrarAbrangencia />
          </div>
        )}
        <Paginacao
          pagina={lista.pagina}
          total={lista.total}
          porPagina={lista.por_pagina}
          hrefDaPagina={(p) => `/sem-municipio${consulta({ ...filtros, pagina: p, versao: lista.versao })}`}
        />
      </section>
    </>
  );
}
