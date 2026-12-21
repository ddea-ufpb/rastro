import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ListaDeEmendas, Paginacao, SemDados, SeletorAno, SeletorEstado } from "@/components/comuns";
import { listarEmendasMunicipio, obterMunicipio, SemDadosAinda } from "@/lib/api";
import { tabelaDeTraducao, termosPorEstado } from "@/lib/dados";
import { consulta, ESTADOS, inteiro, textoLimitado, umDe } from "@/lib/filtros";
import { plural } from "@/lib/formato";

export const metadata: Metadata = { title: "Emendas destinadas ao município" };

const CODIGO = /^25\d{5}$/;

export default async function EmendasDoMunicipio({
  params,
  searchParams,
}: PageProps<"/municipios/[codigo_ibge]/emendas">) {
  const { codigo_ibge } = await params;
  if (!CODIGO.test(codigo_ibge)) notFound();
  const sp = await searchParams;
  const funcao = textoLimitado(sp, "funcao", 100);
  const ano = inteiro(sp, "ano", 2014, 2100);
  const estado = umDe(sp, "estado", ESTADOS);
  const pagina = inteiro(sp, "pagina", 1, 10000);
  const versao = inteiro(sp, "versao", 1, 1_000_000_000);
  const ignorado = [funcao, ano, estado, pagina, versao].some((f) => f.ignorado);

  let dados;
  try {
    dados = await Promise.all([
      obterMunicipio(codigo_ibge),
      listarEmendasMunicipio(codigo_ibge, {
        funcao: funcao.valor,
        ano: ano.valor,
        estado: estado.valor,
        pagina: pagina.valor,
        versao: versao.valor,
      }),
      termosPorEstado(),
      tabelaDeTraducao(),
    ]);
  } catch (e) {
    if (e instanceof SemDadosAinda) return <SemDados titulo="Emendas destinadas ao município" />;
    throw e;
  }
  const [municipio, resposta, termos, traducao] = dados;
  const lista = resposta.dados;
  const filtros = { funcao: funcao.valor, ano: ano.valor, estado: estado.valor };
  const temFiltro = Object.values(filtros).some((v) => v !== undefined);
  const base = `/municipios/${codigo_ibge}/emendas`;
  const funcoes = municipio.funcoes_disponiveis.map((a) => a.funcao);
  if (funcao.valor && !funcoes.includes(funcao.valor)) funcoes.push(funcao.valor);

  const descricaoFiltro = [
    funcao.valor ? `da área ${funcao.valor}` : null,
    estado.valor ? `na fase “${termos.get(estado.valor)?.traducao ?? estado.valor}”` : null,
    ano.valor ? `de ${ano.valor}` : null,
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <>
      <p>
        <Link href={`/municipios/${codigo_ibge}`}>Voltar para o resumo de {municipio.nome}</Link>
      </p>
      <h1 className="mt-2 text-3xl font-bold">Emendas destinadas a {municipio.nome}</h1>

      {resposta.redirecionada || (versao.valor !== undefined && lista.versao !== versao.valor) ? (
        <p className="aviso mt-4" role="status">
          Os dados foram atualizados enquanto você navegava; a lista recomeçou.
        </p>
      ) : null}
      {ignorado ? (
        <p className="aviso mt-4" role="status">
          Algum filtro do endereço não é válido e foi ignorado.
        </p>
      ) : null}

      <p className="aviso mt-4">
        Esta lista tem só as emendas registradas para {municipio.nome}. Há também{" "}
        <Link href="/sem-municipio">
          {plural(municipio.sem_municipio_unico, "emenda", "emendas")} para o estado todo ou
          para várias cidades
        </Link>
        .
      </p>

      <section aria-labelledby="filtros" className="mt-6">
        <h2 id="filtros" className="text-xl font-semibold">
          Filtrar a lista
        </h2>
        <form method="get" action={base} className="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="filtro-funcao" className="rotulo">
              Área
            </label>
            <select
              id="filtro-funcao"
              name="funcao"
              defaultValue={funcao.valor ?? ""}
              className="campo"
            >
              <option value="">Todas as áreas</option>
              {funcoes.map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
          </div>
          <SeletorAno anos={municipio.anos_disponiveis} valor={ano.valor} />
          <SeletorEstado termos={traducao.itens} valor={estado.valor} />
          <div className="flex flex-wrap items-center gap-4 sm:col-span-3">
            <button type="submit" className="botao">
              Aplicar filtros
            </button>
            {temFiltro ? <Link href={base}>Limpar filtros</Link> : null}
          </div>
        </form>
      </section>

      <section aria-labelledby="lista" className="mt-8">
        <h2 id="lista" className="text-xl font-semibold">
          {plural(lista.total, "emenda encontrada", "emendas encontradas")}
          {descricaoFiltro ? ` (${descricaoFiltro})` : ""}
        </h2>
        {lista.itens.length === 0 ? (
          <p className="mt-3">
            Nenhuma emenda {descricaoFiltro} destinada a {municipio.nome}
            {lista.total > 0 ? " nesta página" : ""}.{" "}
            {temFiltro ? <Link href={base}>Limpar filtros</Link> : null}
          </p>
        ) : (
          <div className="mt-4">
            <ListaDeEmendas itens={lista.itens} termos={termos} />
          </div>
        )}
        <Paginacao
          pagina={lista.pagina}
          total={lista.total}
          porPagina={lista.por_pagina}
          hrefDaPagina={(p) => `${base}${consulta({ ...filtros, pagina: p, versao: lista.versao })}`}
        />
      </section>
    </>
  );
}
