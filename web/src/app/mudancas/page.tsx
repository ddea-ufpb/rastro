import type { Metadata } from "next";
import Link from "next/link";

import { SemDados } from "@/components/comuns";
import { listarMudancas, SemDadosAinda, type Mudanca, type Mudancas, type Municipio, type Termo } from "@/lib/api";
import { termosPorEstado, todosOsMunicipios } from "@/lib/dados";
import { texto } from "@/lib/filtros";
import { formatarData, plural } from "@/lib/formato";
import { descreverMudanca } from "@/lib/mudancas";
import { ORDEM_TIPOS_MUDANCA, TIPO_MUDANCA } from "@/lib/rotulos";

export const metadata: Metadata = { title: "O que mudou" };

const LIMITE_POR_GRUPO = 300;

export default async function PaginaMudancas({ searchParams }: PageProps<"/mudancas">) {
  const bruto = texto(await searchParams, "municipio");
  const municipio = bruto && /^25\d{5}$/.test(bruto) ? bruto : undefined;

  let dados: Mudancas;
  let termos: Map<string, Termo>;
  let municipios: Municipio[];
  try {
    [dados, termos, municipios] = await Promise.all([
      listarMudancas(municipio),
      termosPorEstado(),
      todosOsMunicipios(),
    ]);
  } catch (e) {
    if (e instanceof SemDadosAinda) return <SemDados titulo="O que mudou" />;
    throw e;
  }
  const nomes = new Map(municipios.map((m) => [m.codigo_ibge, m.nome]));
  const nomeFiltro = municipio ? nomes.get(municipio) : undefined;
  const grupos = new Map<string, Mudanca[]>();
  for (const m of dados.itens) grupos.set(m.tipo, [...(grupos.get(m.tipo) ?? []), m]);
  const tipos = [
    ...ORDEM_TIPOS_MUDANCA.filter((t) => grupos.has(t)),
    ...[...grupos.keys()].filter((t) => !ORDEM_TIPOS_MUDANCA.includes(t)),
  ];
  const estado = (e: string | null) => (e ? (termos.get(e)?.traducao ?? e) : "não informada");

  return (
    <>
      <h1 className="text-3xl font-bold">O que mudou{nomeFiltro ? ` em ${nomeFiltro}` : ""}</h1>
      <p className="mt-4">
        A cada atualização, o Rastro compara os dados novos com os da atualização anterior e
        mostra aqui o que mudou.
      </p>
      <p className="mt-2">
        Atualização em uso: número {dados.lote_id}, com dados publicados pela fonte em{" "}
        <time dateTime={dados.data_referencia}>{formatarData(dados.data_referencia)}</time>.
      </p>

      <form method="get" action="/mudancas" className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="sm:flex-1">
          <label htmlFor="municipio" className="rotulo">
            Município
          </label>
          <select id="municipio" name="municipio" defaultValue={municipio ?? ""} className="campo">
            <option value="">Toda a Paraíba</option>
            {municipios.map((m) => (
              <option key={m.codigo_ibge} value={m.codigo_ibge}>
                {m.nome}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="botao-secundario">
          Mostrar
        </button>
      </form>

      {dados.lote_anterior_id === null ? (
        <div className="aviso mt-8" role="status">
          <p className="font-semibold">Ainda não há o que comparar.</p>
          <p>
            Esta é a primeira atualização dos dados publicada no Rastro. Quando chegar a próxima,
            as mudanças entre uma e outra vão aparecer aqui: emendas novas, emendas que saíram,
            mudanças de fase, de destino e de valores.
          </p>
          <p className="mt-2">
            Quer saber quando algo mudar na sua cidade?{" "}
            <Link href={municipio ? `/avisos?municipio=${municipio}` : "/avisos"}>Receba avisos</Link>.
          </p>
        </div>
      ) : dados.itens.length === 0 ? (
        <p className="aviso mt-8" role="status">
          Nada mudou{nomeFiltro ? ` em ${nomeFiltro}` : ""} da atualização {dados.lote_anterior_id}{" "}
          para a {dados.lote_id}.
        </p>
      ) : (
        <>
          <p className="mt-6">
            Comparação com a atualização número {dados.lote_anterior_id}:{" "}
            {plural(dados.itens.length, "mudança", "mudanças")}.
          </p>
          {tipos.map((tipo) => {
            const itens = grupos.get(tipo)!;
            const info = TIPO_MUDANCA[tipo] ?? { titulo: tipo, explicacao: "" };
            return (
              <section key={tipo} aria-labelledby={`tipo-${tipo}`} className="mt-8">
                <h2 id={`tipo-${tipo}`} className="text-2xl font-semibold">
                  {info.titulo} ({itens.length})
                </h2>
                {info.explicacao ? <p className="mt-1 text-muted-foreground">{info.explicacao}</p> : null}
                <ul className="mt-3 space-y-3">
                  {itens.slice(0, LIMITE_POR_GRUPO).map((m) => (
                    <li key={`${m.id_emenda}-${m.campo}`} className="cartao">
                      <p className="font-semibold">
                        {tipo === "removida" ? (
                          `Emenda ${m.id_emenda} · ${m.ano}`
                        ) : (
                          <Link href={`/emendas/${encodeURIComponent(m.id_emenda)}`}>
                            Emenda {m.id_emenda} · {m.ano}
                          </Link>
                        )}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {destino(m, nomes)}
                      </p>
                      <p className="mt-1">{descreverMudanca(m, estado)}</p>
                    </li>
                  ))}
                </ul>
                {itens.length > LIMITE_POR_GRUPO ? (
                  <p className="mt-3">
                    Mostrando {LIMITE_POR_GRUPO} de {itens.length}. Escolha um município para ver
                    menos mudanças de cada vez.
                  </p>
                ) : null}
              </section>
            );
          })}
        </>
      )}
    </>
  );
}

function destino(m: Mudanca, nomes: Map<string, string>): string {
  const codigo = m.municipio_depois ?? m.municipio_antes;
  return codigo ? `Destino: ${nomes.get(codigo) ?? codigo}` : "Destino: estado todo ou várias cidades";
}
