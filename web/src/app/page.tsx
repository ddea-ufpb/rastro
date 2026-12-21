import Link from "next/link";

import { tituloEmenda } from "@/components/comuns";
import { buscarEmendaPorCodigo, listarMunicipios, type EmendaResumo, type Municipio } from "@/lib/api";
import { texto } from "@/lib/filtros";

const CODIGO_EMENDA = /^([0-9]{12}|SI-[0-9]{4}-[0-9a-f]{8})$/;

type Resultado =
  | { tipo: "nada" }
  | { tipo: "curto" }
  | { tipo: "longo" }
  | { tipo: "municipios"; itens: Municipio[] }
  | { tipo: "emendas"; itens: EmendaResumo[] }
  | { tipo: "erro" };

async function buscar(q: string | undefined): Promise<Resultado> {
  if (q === undefined) return { tipo: "nada" };
  if (q.length < 2) return { tipo: "curto" };
  if (q.length > 60) return { tipo: "longo" };
  try {
    if (CODIGO_EMENDA.test(q)) return { tipo: "emendas", itens: await buscarEmendaPorCodigo(q) };
    return { tipo: "municipios", itens: await listarMunicipios(q, 20) };
  } catch {
    return { tipo: "erro" };
  }
}

export default async function Inicio({ searchParams }: PageProps<"/">) {
  const q = texto(await searchParams, "q");
  const resultado = await buscar(q);

  return (
    <>
      <h1 className="text-3xl font-bold sm:text-4xl">
        Para onde foi o dinheiro das emendas na sua cidade?
      </h1>
      <p className="mt-4 text-lg">
        O Rastro mostra, em linguagem simples, o dinheiro das emendas parlamentares federais
        destinadas aos 223 municípios da Paraíba: quanto foi reservado e quanto já foi pago.
      </p>

      <div className="mt-8">
        <form action="/" method="get" role="search" aria-label="Buscar município">
          <label htmlFor="q" className="rotulo text-lg">
            Nome da sua cidade
          </label>
          <span id="q-dica" className="dica">
            Por exemplo: João Pessoa. Você também pode colar o código de uma emenda (12 números).
          </span>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              id="q"
              name="q"
              type="search"
              inputMode="search"
              autoComplete="off"
              minLength={2}
              maxLength={60}
              defaultValue={q ?? ""}
              aria-describedby="q-dica"
              className="campo sm:flex-1"
            />
            <button type="submit" className="botao">
              Buscar
            </button>
          </div>
        </form>
      </div>

      <Resultados q={q} resultado={resultado} />

      <section aria-labelledby="outros-caminhos" className="mt-10">
        <h2 id="outros-caminhos" className="text-xl font-semibold">
          Outros caminhos
        </h2>
        <ul className="lista-links mt-2">
          <li>
            <Link href="/municipios">Ver todos os municípios da Paraíba</Link>
          </li>
          <li>
            <Link href="/sem-municipio">Emendas para o estado todo ou para várias cidades</Link>
          </li>
          <li>
            <Link href="/mudancas">O que mudou na última atualização dos dados</Link>
          </li>
          <li>
            <Link href="/avisos">Receber avisos quando algo mudar na sua cidade</Link>
          </li>
        </ul>
      </section>
    </>
  );
}

function Resultados({ q, resultado }: { q?: string; resultado: Resultado }) {
  if (resultado.tipo === "nada") return null;
  return (
    <section aria-labelledby="resultados" className="mt-8" aria-live="polite">
      <h2 id="resultados" className="text-xl font-semibold">
        Resultado da busca
      </h2>
      {resultado.tipo === "curto" ? (
        <p className="mt-2">Digite pelo menos 2 letras do nome da cidade.</p>
      ) : resultado.tipo === "longo" ? (
        <p className="mt-2">O texto está longo demais. Digite só o nome da cidade.</p>
      ) : resultado.tipo === "erro" ? (
        <p className="mt-2">Não foi possível buscar agora. Tente de novo em alguns minutos.</p>
      ) : resultado.tipo === "emendas" ? (
        resultado.itens.length === 0 ? (
          <p className="mt-2">
            Não encontramos essa emenda entre as destinadas à Paraíba. Confira o código ou{" "}
            <Link href="/municipios">procure pela cidade</Link>.
          </p>
        ) : (
          <ul className="lista-links mt-2">
            {resultado.itens.map((e) => (
              <li key={e.id_emenda}>
                <Link href={`/emendas/${encodeURIComponent(e.id_emenda)}`}>
                  {tituloEmenda(e)}, {e.localidade}
                </Link>
              </li>
            ))}
          </ul>
        )
      ) : resultado.itens.length === 0 ? (
        <p className="mt-2">
          Não encontramos município da Paraíba com o nome “{q}”.{" "}
          <Link href="/municipios">Veja a lista de todos os municípios</Link>.
        </p>
      ) : (
        <>
          <p className="mt-2">
            {resultado.itens.length === 1
              ? "Encontramos 1 município:"
              : `Encontramos ${resultado.itens.length} municípios:`}
          </p>
          <ul className="lista-links mt-1">
            {resultado.itens.map((m) => (
              <li key={m.codigo_ibge}>
                <Link href={`/municipios/${m.codigo_ibge}`}>{m.nome}</Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
