import Link from "next/link";
import type { ReactNode } from "react";

import type { EmendaResumo, Termo } from "@/lib/api";
import { formatarReais, plural } from "@/lib/formato";
import { ABRANGENCIA, AUTOR_TIPO } from "@/lib/rotulos";

/** Mensagem para quando a API ainda não tem lote publicado (503). */
export function SemDados({ titulo }: { titulo: string }) {
  return (
    <>
      <h1 className="text-3xl font-bold">{titulo}</h1>
      <div className="aviso mt-6" role="status">
        <p className="font-semibold">Ainda não há dados publicados.</p>
        <p>
          Os dados das emendas ainda não foram carregados no Rastro. Volte mais tarde. Enquanto
          isso, você pode ver <Link href="/termos">o que cada termo quer dizer</Link> ou{" "}
          <Link href="/dados">de onde vêm os dados</Link>.
        </p>
      </div>
    </>
  );
}

/** Link para fora do site, sempre avisando que abre em nova aba. */
export function LinkExterno({
  href,
  children,
  aviso = "abre em nova aba, site do governo",
  className,
}: {
  href: string;
  children: ReactNode;
  aviso?: string;
  className?: string;
}) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className={className}>
      {children} <span className="text-[0.9em]">({aviso})</span>
    </a>
  );
}

/** "O que isso quer dizer?" → página do termo. `sobre` diz ao leitor de tela qual termo. */
export function LinkTermo({ slug, sobre }: { slug: string; sobre: string }) {
  return (
    <Link href={`/termos/${slug}`} className="inline-block py-1 text-[0.95rem]">
      O que isso quer dizer?<span className="sr-only"> ({sobre})</span>
    </Link>
  );
}

export function tituloEmenda(e: Pick<EmendaResumo, "id_emenda" | "ano" | "codigo_oficial">) {
  return e.codigo_oficial
    ? `Emenda ${e.id_emenda} · ${e.ano}`
    : `Emenda de ${e.ano} (código não informado na fonte)`;
}

export function nomeAutor(e: Pick<EmendaResumo, "autor_nome" | "autor_tipo">): string {
  const nome = e.autor_nome?.trim() ? e.autor_nome : "Autor não informado na fonte";
  if (e.autor_tipo === "individual") return nome;
  const tipo = AUTOR_TIPO[e.autor_tipo];
  return tipo && tipo !== nome ? `${nome} (${tipo})` : nome;
}

export function ListaDeEmendas({
  itens,
  termos,
  mostrarAbrangencia = false,
}: {
  itens: EmendaResumo[];
  termos: Map<string, Termo>;
  mostrarAbrangencia?: boolean;
}) {
  return (
    <ul className="space-y-4">
      {itens.map((e) => {
        const termo = termos.get(e.estado);
        return (
          <li key={e.id_emenda} className="cartao">
            <h3 className="text-lg font-semibold">
              <Link href={`/emendas/${encodeURIComponent(e.id_emenda)}`}>{tituloEmenda(e)}</Link>
            </h3>
            <p className="text-muted-foreground">
              {e.funcao} · {nomeAutor(e)}
            </p>
            {mostrarAbrangencia ? (
              <p className="text-muted-foreground">
                Destino: {ABRANGENCIA[e.abrangencia] ?? e.localidade}
              </p>
            ) : null}
            <dl className="mt-2 grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-2">
              <div>
                <dt className="text-sm text-muted-foreground">Dinheiro reservado</dt>
                <dd className="font-semibold tabular-nums">{formatarReais(e.valor_final)}</dd>
              </div>
              <div>
                <dt className="text-sm text-muted-foreground">Dinheiro pago</dt>
                <dd className="font-semibold tabular-nums">{formatarReais(e.valor_pago_total)}</dd>
              </div>
            </dl>
            <p className="mt-2">
              <span className="text-sm text-muted-foreground">Fase: </span>
              {termo ? (
                <Link href={`/termos/${termo.slug}`}>{termo.traducao}</Link>
              ) : (
                e.estado
              )}
            </p>
          </li>
        );
      })}
    </ul>
  );
}

export function Paginacao({
  pagina,
  total,
  porPagina,
  hrefDaPagina,
}: {
  pagina: number;
  total: number;
  porPagina: number;
  hrefDaPagina: (p: number) => string;
}) {
  const paginas = Math.max(1, Math.ceil(total / porPagina));
  if (paginas <= 1) return null;
  return (
    <nav aria-label="Páginas da lista" className="mt-8">
      <p className="mb-2">
        Página {pagina} de {paginas} ({plural(total, "emenda", "emendas")})
      </p>
      <ul className="flex flex-wrap gap-3">
        {pagina > 1 ? (
          <li>
            <Link href={hrefDaPagina(pagina - 1)} className="botao-secundario" rel="prev">
              Anteriores
            </Link>
          </li>
        ) : null}
        {pagina < paginas ? (
          <li>
            <Link href={hrefDaPagina(pagina + 1)} className="botao-secundario" rel="next">
              Próximas
            </Link>
          </li>
        ) : null}
      </ul>
    </nav>
  );
}

export function SeletorEstado({
  termos,
  valor,
}: {
  termos: Termo[];
  valor?: string;
}) {
  return (
    <div>
      <label htmlFor="filtro-estado" className="rotulo">
        Fase do dinheiro
      </label>
      <select id="filtro-estado" name="estado" defaultValue={valor ?? ""} className="campo">
        <option value="">Todas as fases</option>
        {termos
          .filter((t) => t.estado)
          .map((t) => (
            <option key={t.slug} value={t.estado as string}>
              {t.traducao}
            </option>
          ))}
      </select>
    </div>
  );
}

export function SeletorAno({ anos, valor }: { anos: number[]; valor?: number }) {
  return (
    <div>
      <label htmlFor="filtro-ano" className="rotulo">
        Ano da emenda
      </label>
      <select id="filtro-ano" name="ano" defaultValue={valor ? String(valor) : ""} className="campo">
        <option value="">Todos os anos</option>
        {anos.map((a) => (
          <option key={a} value={a}>
            {a}
          </option>
        ))}
      </select>
    </div>
  );
}
