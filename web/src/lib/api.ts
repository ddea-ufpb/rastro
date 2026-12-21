import "server-only";

import { notFound } from "next/navigation";
import { connection } from "next/server";

/*
 * Cliente da API do Rastro (contratos/openapi.json, /api/v1).
 * Só roda no servidor: a URL vem de RASTRO_API_URL, lida a cada requisição.
 * O navegador nunca fala com a API.
 */

export type Estado =
  | "paga"
  | "paga_em_parte"
  | "cancelada"
  | "liquidada"
  | "empenhada"
  | "sem_execucao";

export type Abrangencia = "municipal" | "estadual" | "multiplo";

export interface Municipio {
  codigo_ibge: string;
  nome: string;
  uf?: string;
}

export interface ListaMunicipios {
  itens: Municipio[];
}

export interface Totais {
  quantidade: number;
  valor_final: string;
  valor_pago_total: string;
}

export interface PorEstado {
  estado: Estado;
  quantidade: number;
}

export interface Area {
  funcao: string;
  quantidade: number;
  valor_final: string;
}

export interface ResumoMunicipio {
  codigo_ibge: string;
  nome: string;
  uf?: string;
  versao: number;
  ano: number | null;
  anos_disponiveis: number[];
  manchete: string;
  destinadas: Totais;
  por_estado: PorEstado[];
  areas: Area[];
  /** Todas as áreas do município (no ano filtrado), em ordem alfabética. */
  funcoes_disponiveis: Area[];
  sem_municipio_unico: number;
  principais_favorecidos?: PrincipalFavorecido[];
}

export interface EmendaResumo {
  id_emenda: string;
  codigo_oficial: boolean;
  ano: number;
  autor_nome: string | null;
  autor_tipo: string;
  funcao: string;
  abrangencia: Abrangencia;
  municipio_codigo_ibge: string | null;
  localidade: string;
  estado: Estado;
  valor_final: string;
  valor_pago_total: string;
}

export interface PaginaEmendas {
  versao: number;
  pagina: number;
  por_pagina: number;
  total: number;
  itens: EmendaResumo[];
}

export interface ListaEmendas {
  itens: EmendaResumo[];
}

export interface Fase {
  estado: Estado;
  traducao: string;
  explicacao: string;
  termo_slug: string;
}

export interface Valores {
  empenhado: string;
  liquidado: string;
  pago: string;
  rap_inscrito: string;
  rap_cancelado: string;
  rap_pago: string;
  valor_final: string;
  valor_pago_total: string;
}

export interface Origem {
  fonte: string;
  arquivo: string;
  linha: number;
  lote: number;
  data_referencia: string;
  extraido_em: string;
  url_fonte: string;
}

export interface Favorecido {
  favorecido_codigo: string;
  nome: string;
  categoria: string;
  uf: string | null;
  municipio: string | null;
  valor_recebido: string;
  pagamentos: number;
  primeiro_mes: string | null;
  ultimo_mes: string | null;
}

export interface NaoIdentificado {
  categoria: "pessoa_fisica" | "empresario_individual" | string;
  pagamentos: number;
  valor_recebido: string;
}

export interface PrincipalFavorecido {
  nome: string;
  categoria: string;
  favorecido_codigo: string | null;
  valor_recebido: string;
  pagamentos: number;
}

export interface EmendaDetalhe extends EmendaResumo {
  favorecidos?: Favorecido[];
  nao_identificados?: NaoIdentificado[];
  tipo_emenda: string;
  autor_codigo: string | null;
  subfuncao: string;
  acao: string;
  municipio_nome: string | null;
  resposta: string;
  fase: Fase;
  valores: Valores;
  origem: Origem;
  aviso: string;
}

export interface Citacao {
  id_emenda: string;
  texto: string;
  url_permanente: string;
  url_fonte: string;
  dados_de: string;
}

export interface Termo {
  slug: string;
  estado: string | null;
  termo_oficial: string;
  traducao: string;
  explicacao: string;
  fonte_titulo: string;
  fonte_url: string;
}

export interface Traducao {
  versao: number;
  publicada_em: string;
  responsavel: string;
  aprovada_por: string;
  nota: string;
  itens: Termo[];
}

export type TipoMudanca = "nova" | "removida" | "estado" | "local" | "valor";

export interface Mudanca {
  id_emenda: string;
  ano: number;
  municipio_antes: string | null;
  municipio_depois: string | null;
  tipo: TipoMudanca | string;
  campo: string;
  antes: string | null;
  depois: string | null;
}

export interface Mudancas {
  lote_id: number;
  lote_anterior_id: number | null;
  data_referencia: string;
  itens: Mudanca[];
}

export interface VersaoAtiva {
  lote: number;
  data_referencia: string;
  publicado_em: string;
  emendas: number;
  ultima_verificacao: string | null;
  ultimo_resultado: string | null;
}

export interface Verificacao {
  iniciada_em: string;
  resultado: string;
  motivo: string | null;
  lote_id: number | null;
}

export interface ListaVerificacoes {
  itens: Verificacao[];
}

export interface AssinaturaCriada {
  chave: string;
  municipio_codigo_ibge: string;
  limiar_reais: number | null;
}

export interface Aviso {
  lote_id: number;
  id_emenda: string;
  campo: string;
  tipo: TipoMudanca | string;
  antes: string | null;
  depois: string | null;
  gerado_em: string;
  novo: boolean;
}

export interface Painel {
  municipio_codigo_ibge: string;
  limiar_reais: number | null;
  criada_em: string;
  avisos: Aviso[];
}

/** Erro de resposta da API, com o status HTTP. */
export class ErroApi extends Error {
  constructor(
    readonly status: number,
    readonly detalhe: string,
  ) {
    super(`API respondeu ${status}: ${detalhe}`);
    this.name = "ErroApi";
  }
}

/** A API respondeu 503: ainda não há lote publicado. */
export class SemDadosAinda extends ErroApi {
  constructor(detalhe: string) {
    super(503, detalhe);
    this.name = "SemDadosAinda";
  }
}

export function apiUrl(): string {
  return (process.env.RASTRO_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

type Consulta = Record<string, string | number | null | undefined>;

function montarUrl(caminho: string, consulta?: Consulta): string {
  const url = new URL(`${apiUrl()}/api/v1${caminho}`);
  for (const [k, v] of Object.entries(consulta ?? {})) {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, String(v));
  }
  return url.toString();
}

async function lerDetalhe(r: Response): Promise<string> {
  try {
    const corpo = (await r.json()) as { detail?: unknown };
    return typeof corpo.detail === "string" ? corpo.detail : JSON.stringify(corpo.detail);
  } catch {
    return r.statusText;
  }
}

interface Opcoes {
  consulta?: Consulta;
  /** 404 (e 422 de caminho inválido) viram notFound(). */
  naoEncontrado?: boolean;
  metodo?: "GET" | "POST" | "DELETE";
  corpo?: unknown;
  cabecalhos?: Record<string, string>;
}

interface Resposta<T> {
  dados: T;
  /** A API respondeu com 303 (versão da lista saiu do ar) e seguimos o redirecionamento. */
  redirecionada: boolean;
}

async function requisitar<T>(caminho: string, opcoes: Opcoes = {}): Promise<Resposta<T>> {
  // Garante que nada disto roda durante o `next build`: só na requisição.
  await connection();
  const r = await fetch(montarUrl(caminho, opcoes.consulta), {
    method: opcoes.metodo ?? "GET",
    cache: "no-store",
    redirect: "follow",
    headers: {
      Accept: "application/json",
      ...(opcoes.corpo !== undefined ? { "Content-Type": "application/json" } : {}),
      ...opcoes.cabecalhos,
    },
    body: opcoes.corpo !== undefined ? JSON.stringify(opcoes.corpo) : undefined,
  });
  if (r.status === 503) throw new SemDadosAinda(await lerDetalhe(r));
  if (opcoes.naoEncontrado && (r.status === 404 || r.status === 422)) notFound();
  if (!r.ok) throw new ErroApi(r.status, await lerDetalhe(r));
  const dados = r.status === 204 ? (undefined as T) : ((await r.json()) as T);
  return { dados, redirecionada: r.redirected };
}

async function obter<T>(caminho: string, opcoes: Opcoes = {}): Promise<T> {
  return (await requisitar<T>(caminho, opcoes)).dados;
}

/* ---- Municípios ---- */

export async function listarMunicipios(q?: string, limite?: number): Promise<Municipio[]> {
  const r = await obter<ListaMunicipios>("/municipios", { consulta: { q, limite } });
  return r.itens;
}

export function obterMunicipio(codigo: string, ano?: number) {
  return obter<ResumoMunicipio>(`/municipios/${encodeURIComponent(codigo)}`, {
    consulta: { ano },
    naoEncontrado: true,
  });
}

export interface FiltrosLista {
  funcao?: string;
  ano?: number;
  estado?: string;
  abrangencia?: string;
  pagina?: number;
  versao?: number;
}

export function listarEmendasMunicipio(codigo: string, f: FiltrosLista) {
  return requisitar<PaginaEmendas>(`/municipios/${encodeURIComponent(codigo)}/emendas`, {
    consulta: { ...f },
    naoEncontrado: true,
  });
}

export function listarEmendasSemMunicipio(f: FiltrosLista) {
  return requisitar<PaginaEmendas>("/emendas-sem-municipio", { consulta: { ...f } });
}

/* ---- Emendas ---- */

export async function buscarEmendaPorCodigo(codigo: string): Promise<EmendaResumo[]> {
  const r = await obter<ListaEmendas>("/emendas", { consulta: { codigo } });
  return r.itens;
}

export function obterEmenda(id: string) {
  return obter<EmendaDetalhe>(`/emendas/${encodeURIComponent(id)}`, { naoEncontrado: true });
}

export function obterCitacao(id: string) {
  return obter<Citacao>(`/emendas/${encodeURIComponent(id)}/citacao`, { naoEncontrado: true });
}

/* ---- Termos ---- */

export function listarTermos() {
  return obter<Traducao>("/termos");
}

export function obterTermo(slug: string) {
  return obter<Termo>(`/termos/${encodeURIComponent(slug)}`, { naoEncontrado: true });
}

/* ---- Mudanças e dados ---- */

export function listarMudancas(municipio?: string) {
  return obter<Mudancas>("/mudancas", { consulta: { municipio } });
}

export function obterVersaoAtiva() {
  return obter<VersaoAtiva>("/dados/versao-ativa");
}

export async function listarVerificacoes(limite = 10): Promise<Verificacao[]> {
  const r = await obter<ListaVerificacoes>("/dados/verificacoes", { consulta: { limite } });
  return r.itens;
}

/* ---- Assinaturas (a chave vai só no cabeçalho, nunca na URL) ---- */

export function criarAssinatura(municipio: string, limiarReais: number | null) {
  return obter<AssinaturaCriada>("/assinaturas", {
    metodo: "POST",
    corpo: { municipio_codigo_ibge: municipio, limiar_reais: limiarReais },
  });
}

export function obterPainel(chave: string) {
  return obter<Painel>("/assinaturas/avisos", { cabecalhos: { "Chave-Assinatura": chave } });
}

export function cancelarAssinatura(chave: string) {
  return obter<void>("/assinaturas", {
    metodo: "DELETE",
    cabecalhos: { "Chave-Assinatura": chave },
  });
}
