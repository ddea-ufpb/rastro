/* Rótulos em linguagem simples para códigos que a API devolve. */

export const ABRANGENCIA: Record<string, string> = {
  municipal: "Um município",
  estadual: "Paraíba (estado todo)",
  multiplo: "Várias localidades",
};

export const AUTOR_TIPO: Record<string, string> = {
  individual: "Parlamentar (emenda individual)",
  bancada: "Bancada da Paraíba",
  comissao: "Comissão do Congresso",
  relator: "Relator do orçamento",
};

export const TIPO_EMENDA: Record<string, string> = {
  individual_finalidade_definida: "Emenda individual com finalidade definida",
  individual_transferencia_especial: "Emenda individual de transferência especial",
  relator: "Emenda de relator",
  bancada: "Emenda de bancada",
  comissao: "Emenda de comissão",
};

/** Nome amigável dos campos de valor que mudam entre lotes. */
export const CAMPO_VALOR: Record<string, { rotulo: string; slug?: string }> = {
  empenhado: { rotulo: "Dinheiro reservado", slug: "empenhado" },
  liquidado: { rotulo: "Dinheiro conferido para pagar", slug: "liquidado" },
  pago: { rotulo: "Pago no ano da emenda", slug: "pago" },
  rap_inscrito: { rotulo: "Deixado para pagar em anos seguintes", slug: "restos-a-pagar" },
  rap_cancelado: { rotulo: "Cancelado depois", slug: "restos-a-pagar" },
  rap_pago: { rotulo: "Pago nos anos seguintes", slug: "restos-a-pagar" },
};

export const TIPO_MUDANCA: Record<string, { titulo: string; explicacao: string }> = {
  nova: {
    titulo: "Emendas que apareceram",
    explicacao: "Estas emendas não estavam na atualização anterior.",
  },
  removida: {
    titulo: "Emendas que saíram",
    explicacao:
      "Estas emendas estavam na atualização anterior e não estão nesta. A fonte pode ter corrigido ou reorganizado o registro.",
  },
  estado: {
    titulo: "Mudança na fase do dinheiro",
    explicacao: "A fase do dinheiro destas emendas mudou.",
  },
  local: {
    titulo: "Mudança no destino",
    explicacao: "O lugar registrado como destino destas emendas mudou.",
  },
  valor: {
    titulo: "Mudança nos valores",
    explicacao: "Algum valor destas emendas mudou.",
  },
};

export const ORDEM_TIPOS_MUDANCA = ["nova", "removida", "estado", "local", "valor"];

export const RESULTADO_VERIFICACAO: Record<string, string> = {
  publicado: "dados novos carregados",
  nova_versao: "dados novos carregados",
  sem_mudanca: "a fonte não mudou",
  recusado: "a atualização não terminou: a data do arquivo da fonte não foi aceita; os dados anteriores continuaram no ar",
  falhou: "a atualização não terminou: os dados anteriores continuaram no ar",
  recusada_em_andamento: "já havia uma atualização em andamento",
};

export const MOTIVO_VERIFICACAO: Record<string, string> = {
  data_recusada: "o arquivo da fonte tinha uma data mais antiga que a dos dados em uso",
  interrompido: "a atualização foi interrompida",
  erro_interno: "houve um erro do nosso lado",
  ano_invalido: "o arquivo da fonte trouxe um ano que não reconhecemos",
  codigo_invalido: "o arquivo da fonte trouxe um código de emenda fora do formato",
  localidade_desconhecida: "o arquivo da fonte trouxe um lugar que não reconhecemos",
  tipo_desconhecido: "o arquivo da fonte trouxe um tipo de emenda que não reconhecemos",
  valor_fora_do_formato: "o arquivo da fonte trouxe um valor fora do formato",
  valor_negativo: "o arquivo da fonte trouxe um valor negativo",
};

/** Tira o código IBGE do começo do texto de "local" nas mudanças ("2507507 JOÃO PESSOA - PB"). */
export function textoLocal(valor: string | null): string {
  if (!valor) return "não informado";
  return valor.replace(/^\d{7}\s*/, "").trim() || valor;
}

export const CATEGORIA_FAVORECIDO: Record<string, string> = {
  prefeitura_ou_fundo_municipal: "Prefeitura ou fundo municipal",
  governo_estadual: "Governo estadual",
  orgao_federal: "Órgão federal",
  intermediario_financeiro: "Banco que repassa o dinheiro",
  entidade_sem_fins_lucrativos: "Entidade sem fins lucrativos",
  empresa: "Empresa",
  outro: "Outro",
  pessoa_fisica: "Pessoas físicas (não identificadas)",
  empresario_individual: "Empresários individuais (não identificados)",
};

export const AVISO_INTERMEDIARIO =
  "Pago a banco público que repassa o dinheiro. O destino final não aparece nestes dados.";
