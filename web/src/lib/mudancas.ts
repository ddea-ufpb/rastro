import { formatarCentavos } from "@/lib/formato";
import { CAMPO_VALOR, textoLocal } from "@/lib/rotulos";

interface MudancaBase {
  tipo: string;
  campo: string;
  antes: string | null;
  depois: string | null;
}

function centavos(v: string | null): string {
  if (v === null || !/^-?\d+$/.test(v.trim())) return v ?? "não informado";
  return formatarCentavos(v);
}

/**
 * Frase em linguagem simples para uma mudança entre atualizações.
 * Valores chegam em centavos (texto de inteiro); estados chegam como código e são traduzidos.
 */
export function descreverMudanca(m: MudancaBase, estado: (e: string | null) => string): string {
  switch (m.tipo) {
    case "nova":
      return `Emenda nova nos dados. Fase: ${estado(m.depois)}.`;
    case "removida":
      return `Saiu dos dados. Última fase registrada: ${estado(m.antes)}.`;
    case "estado":
      return `A fase mudou de “${estado(m.antes)}” para “${estado(m.depois)}”.`;
    case "local":
      return `O destino mudou de “${textoLocal(m.antes)}” para “${textoLocal(m.depois)}”.`;
    case "valor": {
      const rotulo = CAMPO_VALOR[m.campo]?.rotulo ?? m.campo;
      return `${rotulo}: de ${centavos(m.antes)} para ${centavos(m.depois)}.`;
    }
    default:
      return `${m.campo}: de “${m.antes ?? "vazio"}” para “${m.depois ?? "vazio"}”.`;
  }
}
