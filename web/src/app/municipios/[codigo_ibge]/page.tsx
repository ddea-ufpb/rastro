import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";

import { LinkTermo, SemDados } from "@/components/comuns";
import { QuemMaisRecebeu } from "@/components/favorecidos";
import { obterMunicipio, SemDadosAinda, type ResumoMunicipio, type Termo } from "@/lib/api";
import { termosPorEstado } from "@/lib/dados";
import { consulta, inteiro } from "@/lib/filtros";
import { formatarNumero, formatarReais, percentual, plural } from "@/lib/formato";

const CODIGO = /^25\d{5}$/;

const carregar = cache(async (codigo: string, ano?: number) => {
  if (!CODIGO.test(codigo)) notFound();
  return obterMunicipio(codigo, ano);
});

export async function generateMetadata({
  params,
  searchParams,
}: PageProps<"/municipios/[codigo_ibge]">): Promise<Metadata> {
  const { codigo_ibge } = await params;
  const ano = inteiro(await searchParams, "ano", 2014, 2100).valor;
  try {
    const m = await carregar(codigo_ibge, ano);
    return { title: `${m.nome} (PB)`, description: m.manchete };
  } catch {
    // 404 e 503 são tratados pela página; aqui só não quebramos o <head>.
    return { title: "Município" };
  }
}

export default async function PaginaMunicipio({
  params,
  searchParams,
}: PageProps<"/municipios/[codigo_ibge]">) {
  const { codigo_ibge } = await params;
  const ano = inteiro(await searchParams, "ano", 2014, 2100).valor;
  let m: ResumoMunicipio;
  let termos: Map<string, Termo>;
  try {
    [m, termos] = await Promise.all([carregar(codigo_ibge, ano), termosPorEstado()]);
  } catch (e) {
    if (e instanceof SemDadosAinda) return <SemDados titulo="Município" />;
    throw e;
  }
  return <Resumo m={m} termos={termos} />;
}

function Resumo({ m, termos }: { m: ResumoMunicipio; termos: Map<string, Termo> }) {
  const periodo = m.ano ? `em ${m.ano}` : "desde 2014";
  const linkLista = `/municipios/${m.codigo_ibge}/emendas${consulta({ ano: m.ano })}`;
  const maiorArea = m.areas.reduce(
    (max, a) => (percentual(a.valor_final, max) > 100 ? a.valor_final : max),
    m.areas[0]?.valor_final ?? "0",
  );
  const temEmendas = m.destinadas.quantidade > 0;

  return (
    <>
      <h1 className="text-3xl font-bold sm:text-4xl">{m.nome} (PB)</h1>
      <p className="mt-4 text-xl leading-relaxed">{m.manchete}</p>

      <form method="get" className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="sm:w-64">
          <label htmlFor="ano" className="rotulo">
            Ano das emendas
          </label>
          <select id="ano" name="ano" defaultValue={m.ano ? String(m.ano) : ""} className="campo">
            <option value="">Todos os anos</option>
            {m.anos_disponiveis.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="botao-secundario">
          Mostrar este ano
        </button>
      </form>

      <section aria-labelledby="destinadas" className="cartao mt-8">
        <h2 id="destinadas" className="text-2xl font-semibold">
          Emendas destinadas a {m.nome} {m.ano ? `em ${m.ano}` : ""}
        </h2>
        {temEmendas ? (
          <>
            <dl className="mt-4 space-y-4">
              <div>
                <dt className="text-muted-foreground">Quantidade de emendas</dt>
                <dd className="text-2xl font-bold tabular-nums">
                  {formatarNumero(m.destinadas.quantidade)}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Dinheiro reservado</dt>
                <dd className="text-2xl font-bold tabular-nums">
                  {formatarReais(m.destinadas.valor_final)}
                </dd>
                <dd>
                  <LinkTermo slug="empenhado" sobre="dinheiro reservado" />
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Dinheiro pago</dt>
                <dd className="text-2xl font-bold tabular-nums">
                  {formatarReais(m.destinadas.valor_pago_total)}
                </dd>
                <dd>
                  <LinkTermo slug="pago" sobre="dinheiro pago" />
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-muted-foreground">
              Pago quer dizer que o dinheiro saiu do governo federal. Não diz como ele foi usado.
            </p>
            <p className="mt-4">
              <Link href={linkLista} className="botao">
                Ver as {plural(m.destinadas.quantidade, "emenda", "emendas")}
              </Link>
            </p>
          </>
        ) : (
          <p className="mt-3">
            Nenhuma emenda federal registrada para {m.nome} {periodo}.
          </p>
        )}
      </section>

      {temEmendas && m.por_estado.length > 0 ? (
        <section aria-labelledby="fases" className="mt-10">
          <h2 id="fases" className="text-2xl font-semibold">
            Em que fase está o dinheiro
          </h2>
          <ul className="mt-3 space-y-2">
            {m.por_estado.map((p) => {
              const t = termos.get(p.estado);
              return (
                <li key={p.estado} className="flex flex-wrap justify-between gap-x-4 border-b border-border py-2">
                  <span>
                    {t ? <Link href={`/termos/${t.slug}`}>{t.traducao}</Link> : p.estado}
                  </span>
                  <Link
                    href={`/municipios/${m.codigo_ibge}/emendas${consulta({ ano: m.ano, estado: p.estado })}`}
                    className="tabular-nums"
                  >
                    {plural(p.quantidade, "emenda", "emendas")}
                    <span className="sr-only"> nesta fase: ver a lista</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      {temEmendas && m.areas.length > 0 ? (
        <section aria-labelledby="areas" className="mt-10">
          <h2 id="areas" className="text-2xl font-semibold">
            Para quais áreas
          </h2>
          <p className="mt-1 text-muted-foreground">Dinheiro reservado em cada área.</p>
          <ul className="mt-4 space-y-4">
            {m.areas.map((a) => {
              const textoArea = `${a.funcao}: ${formatarReais(a.valor_final)} em ${plural(a.quantidade, "emenda", "emendas")}`;
              const filtravel = a.funcao !== "Outras áreas";
              return (
                <li key={a.funcao}>
                  {filtravel ? (
                    <Link
                      href={`/municipios/${m.codigo_ibge}/emendas${consulta({ ano: m.ano, funcao: a.funcao })}`}
                    >
                      {textoArea}
                    </Link>
                  ) : (
                    <span>{textoArea}</span>
                  )}
                  <div aria-hidden="true" className="mt-1 h-3 w-full rounded-sm bg-muted">
                    <div
                      className="h-3 rounded-sm bg-primary/70"
                      style={{ width: `${Math.max(percentual(a.valor_final, maiorArea), 0.5)}%` }}
                    />
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      {temEmendas && m.principais_favorecidos && m.principais_favorecidos.length > 0 ? (
        <QuemMaisRecebeu itens={m.principais_favorecidos} nome={m.nome} />
      ) : null}

      <section aria-labelledby="sem-municipio" className="aviso mt-10">
        <h2 id="sem-municipio" className="font-semibold">
          Emendas sem um município único
        </h2>
        <p>
          Há ainda {plural(m.sem_municipio_unico, "emenda", "emendas")} da Paraíba registradas
          para o estado todo ou para várias cidades. Elas não entram nas contas acima.{" "}
          <Link href="/sem-municipio">Ver essas emendas</Link>.
        </p>
      </section>

      <section aria-labelledby="acompanhar" className="mt-10">
        <h2 id="acompanhar" className="text-xl font-semibold">
          Acompanhar {m.nome}
        </h2>
        <ul className="lista-links mt-2">
          <li>
            <Link href={`/avisos?municipio=${m.codigo_ibge}`}>Receber avisos desta cidade</Link>
          </li>
          <li>
            <Link href={`/mudancas?municipio=${m.codigo_ibge}`}>
              O que mudou nesta cidade na última atualização
            </Link>
          </li>
        </ul>
      </section>
    </>
  );
}
