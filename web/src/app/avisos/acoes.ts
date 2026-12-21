"use server";

import {
  cancelarAssinatura,
  criarAssinatura,
  ErroApi,
  obterPainel,
  SemDadosAinda,
} from "@/lib/api";
import { nomesDosMunicipios, termosPorEstado } from "@/lib/dados";
import { formatarDataHora, formatarReaisInteiros } from "@/lib/formato";
import { descreverMudanca } from "@/lib/mudancas";
import { TIPO_MUDANCA } from "@/lib/rotulos";

/*
 * Ações do formulário de avisos. A chave da assinatura só trafega no corpo do POST
 * e no cabeçalho Chave-Assinatura da API; nunca na URL.
 */

export type EstadoCriacao =
  | { tipo: "inicial" }
  | { tipo: "erro"; mensagem: string; municipio?: string; limiar?: string }
  | { tipo: "criada"; chave: string; municipio: string; limiar: string | null };

function lerLimiar(bruto: string): number | null | "invalido" {
  const t = bruto.trim().replace(/^R\$\s*/i, "").replace(/\s/g, "");
  if (!t) return null;
  const semCentavos = t.replace(/,0{1,2}$/, "");
  if (!/^\d{1,3}(\.\d{3})*$|^\d+$/.test(semCentavos)) return "invalido";
  const n = Number(semCentavos.replace(/\./g, ""));
  if (!Number.isSafeInteger(n) || n < 1 || n > 1_000_000_000) return "invalido";
  return n;
}

export async function criarAviso(_: EstadoCriacao, form: FormData): Promise<EstadoCriacao> {
  const municipio = String(form.get("municipio") ?? "").trim();
  const limiarBruto = String(form.get("limiar") ?? "");
  if (!/^25\d{5}$/.test(municipio)) {
    return { tipo: "erro", mensagem: "Escolha o município.", limiar: limiarBruto };
  }
  const limiar = lerLimiar(limiarBruto);
  if (limiar === "invalido") {
    return {
      tipo: "erro",
      mensagem:
        "O valor mínimo precisa ser um número inteiro de reais, entre 1 e 1.000.000.000. Por exemplo: 50000. Ou deixe o campo vazio.",
      municipio,
      limiar: limiarBruto,
    };
  }
  try {
    const criada = await criarAssinatura(municipio, limiar);
    const nomes = await nomesDosMunicipios();
    return {
      tipo: "criada",
      chave: criada.chave,
      municipio: nomes.get(criada.municipio_codigo_ibge) ?? criada.municipio_codigo_ibge,
      limiar: criada.limiar_reais ? formatarReaisInteiros(criada.limiar_reais) : null,
    };
  } catch (e) {
    if (e instanceof SemDadosAinda) {
      return {
        tipo: "erro",
        mensagem: "Ainda não há dados publicados. Volte mais tarde para criar seus avisos.",
        municipio,
        limiar: limiarBruto,
      };
    }
    if (e instanceof ErroApi && e.status === 404) {
      return { tipo: "erro", mensagem: "Não encontramos esse município na Paraíba.", limiar: limiarBruto };
    }
    return {
      tipo: "erro",
      mensagem: "Não foi possível criar os avisos agora. Tente de novo em alguns minutos.",
      municipio,
      limiar: limiarBruto,
    };
  }
}

export interface AvisoFormatado {
  id: string;
  idEmenda: string;
  titulo: string;
  texto: string;
  novo: boolean;
  geradoEm: string;
  geradoEmTexto: string;
}

export type EstadoPainel =
  | { tipo: "inicial" }
  | { tipo: "erro"; mensagem: string }
  | { tipo: "cancelada" }
  | {
      tipo: "painel";
      chave: string;
      municipio: string;
      codigoMunicipio: string;
      limiar: string | null;
      criadaEm: string;
      criadaEmTexto: string;
      avisos: AvisoFormatado[];
    };

function lerChave(form: FormData): string | null {
  const chave = String(form.get("chave") ?? "").trim();
  return chave.length >= 16 && chave.length <= 64 ? chave : null;
}

const CHAVE_INVALIDA =
  "Não encontramos avisos com essa chave. Confira se ela foi digitada igual à que você guardou. Se a assinatura foi cancelada, a chave deixa de valer.";

export async function abrirPainel(_: EstadoPainel, form: FormData): Promise<EstadoPainel> {
  const chave = lerChave(form);
  if (!chave) return { tipo: "erro", mensagem: CHAVE_INVALIDA };
  try {
    const [p, nomes, termos] = await Promise.all([
      obterPainel(chave),
      nomesDosMunicipios(),
      termosPorEstado(),
    ]);
    const estado = (e: string | null) => (e ? (termos.get(e)?.traducao ?? e) : "não informada");
    return {
      tipo: "painel",
      chave,
      municipio: nomes.get(p.municipio_codigo_ibge) ?? p.municipio_codigo_ibge,
      codigoMunicipio: p.municipio_codigo_ibge,
      limiar: p.limiar_reais ? formatarReaisInteiros(p.limiar_reais) : null,
      criadaEm: p.criada_em,
      criadaEmTexto: formatarDataHora(p.criada_em),
      avisos: p.avisos.map((a) => ({
        id: `${a.lote_id}-${a.id_emenda}-${a.campo}`,
        idEmenda: a.id_emenda,
        titulo: TIPO_MUDANCA[a.tipo]?.titulo ?? a.tipo,
        texto: descreverMudanca(a, estado),
        novo: a.novo,
        geradoEm: a.gerado_em,
        geradoEmTexto: formatarDataHora(a.gerado_em),
      })),
    };
  } catch (e) {
    if (e instanceof ErroApi && (e.status === 404 || e.status === 422)) {
      return { tipo: "erro", mensagem: CHAVE_INVALIDA };
    }
    return {
      tipo: "erro",
      mensagem: "Não foi possível abrir seus avisos agora. Tente de novo em alguns minutos.",
    };
  }
}

export async function cancelarAviso(_: EstadoPainel, form: FormData): Promise<EstadoPainel> {
  const chave = lerChave(form);
  if (!chave) return { tipo: "erro", mensagem: CHAVE_INVALIDA };
  try {
    await cancelarAssinatura(chave);
    return { tipo: "cancelada" };
  } catch (e) {
    if (e instanceof ErroApi && (e.status === 404 || e.status === 422)) {
      return { tipo: "erro", mensagem: "Essa assinatura não existe mais ou já foi cancelada." };
    }
    return {
      tipo: "erro",
      mensagem: "Não foi possível cancelar agora. Tente de novo em alguns minutos.",
    };
  }
}

/** Uma só ação para o painel: abrir com a chave ou cancelar a assinatura. */
export async function acaoPainel(anterior: EstadoPainel, form: FormData): Promise<EstadoPainel> {
  return form.get("operacao") === "cancelar"
    ? cancelarAviso(anterior, form)
    : abrirPainel(anterior, form);
}
