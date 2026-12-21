import "server-only";

import { headers } from "next/headers";
import { cache } from "react";

import { listarMunicipios, listarTermos, type Termo, type Traducao } from "@/lib/api";

/** Tabela de tradução (uma chamada por requisição). */
export const tabelaDeTraducao = cache(async (): Promise<Traducao> => listarTermos());

/** Termos indexados pelo estado da emenda ("paga" → termo). */
export const termosPorEstado = cache(async (): Promise<Map<string, Termo>> => {
  const t = await tabelaDeTraducao();
  return new Map(t.itens.filter((i) => i.estado).map((i) => [i.estado as string, i]));
});

/** Os 223 municípios da PB, em ordem alfabética pt-BR. */
export const todosOsMunicipios = cache(async () => {
  const itens = await listarMunicipios(undefined, 223);
  return [...itens].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
});

export const nomesDosMunicipios = cache(async (): Promise<Map<string, string>> => {
  const itens = await todosOsMunicipios();
  return new Map(itens.map((m) => [m.codigo_ibge, m.nome]));
});

/**
 * Endereço público do site, para links permanentes e compartilhamento.
 * Usa RASTRO_SITE_URL se houver; senão, o host da própria requisição.
 */
export async function urlDoSite(): Promise<string> {
  const configurada = process.env.RASTRO_SITE_URL;
  if (configurada) return configurada.replace(/\/+$/, "");
  const h = await headers();
  const host = h.get("x-forwarded-host") ?? h.get("host") ?? "localhost:3000";
  const proto = h.get("x-forwarded-proto") ?? (host.startsWith("localhost") || host.startsWith("127.") ? "http" : "https");
  return `${proto.split(",")[0].trim()}://${host.split(",")[0].trim()}`;
}
