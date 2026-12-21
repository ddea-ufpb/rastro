import { NextResponse, type NextRequest } from "next/server";

/*
 * Devolve 404 de verdade (status e página inteira, sem depender de JavaScript) para
 * município, emenda ou termo que não existem.
 *
 * Por que aqui e não só com notFound() na página: em produção, um notFound() lançado
 * durante a renderização de uma rota dinâmica devolve 404, mas o HTML vem vazio e a
 * página "não encontrada" só aparece depois que o JavaScript carrega. Reescrevendo
 * para uma rota inexistente antes da renderização, o Next serve a not-found.tsx inteira.
 *
 * Se a API falhar ou ainda não tiver dados, o pedido segue para a página, que trata
 * o caso (mensagem de "ainda não há dados" ou erro).
 */

const ROTA_INEXISTENTE = "/_rastro/nao-encontrada";

const MUNICIPIO = /^25\d{5}$/;
const EMENDA = /^([0-9]{12}|SI-[0-9]{4}-[0-9a-f]{8})$/;
const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;

function apiUrl(): string {
  return (process.env.RASTRO_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

async function obterJson<T>(caminho: string): Promise<T | null> {
  try {
    const r = await fetch(`${apiUrl()}/api/v1${caminho}`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
      signal: AbortSignal.timeout(5000),
    });
    return r.ok ? ((await r.json()) as T) : null;
  } catch {
    return null;
  }
}

/** Listas que mudam pouco (municípios do IBGE, termos) ficam alguns minutos em memória. */
const memoria = new Map<string, { ate: number; valores: Set<string> }>();

async function conjunto(
  chave: string,
  caminho: string,
  campo: string,
): Promise<Set<string> | null> {
  const guardado = memoria.get(chave);
  if (guardado && guardado.ate > Date.now()) return guardado.valores;
  const dados = await obterJson<{ itens: Record<string, string>[] }>(caminho);
  if (!dados) return null;
  const valores = new Set(dados.itens.map((i) => i[campo]));
  memoria.set(chave, { ate: Date.now() + 5 * 60_000, valores });
  return valores;
}

async function existe(tipo: string, valor: string): Promise<boolean> {
  if (tipo === "municipios") {
    if (!MUNICIPIO.test(valor)) return false;
    const todos = await conjunto("municipios", "/municipios?limite=223", "codigo_ibge");
    return todos ? todos.has(valor) : true;
  }
  if (tipo === "termos") {
    if (valor.length > 60 || !SLUG.test(valor)) return false;
    const todos = await conjunto("termos", "/termos", "slug");
    return todos ? todos.has(valor) : true;
  }
  if (tipo === "emendas") {
    if (!EMENDA.test(valor)) return false;
    const r = await obterJson<{ itens: unknown[] }>(
      `/emendas?codigo=${encodeURIComponent(valor)}`,
    );
    return r ? r.itens.length > 0 : true;
  }
  return true;
}

export async function proxy(request: NextRequest) {
  const [, tipo, bruto] = request.nextUrl.pathname.split("/");
  let valor: string;
  try {
    valor = decodeURIComponent(bruto ?? "");
  } catch {
    valor = "";
  }
  if (await existe(tipo, valor)) return NextResponse.next();
  return NextResponse.rewrite(new URL(ROTA_INEXISTENTE, request.url));
}

export const config = {
  matcher: [
    "/municipios/:codigo",
    "/municipios/:codigo/emendas",
    "/emendas/:id",
    "/emendas/:id/citar",
    "/termos/:slug",
  ],
};
