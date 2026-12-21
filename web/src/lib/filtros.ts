/* Leitura segura dos parâmetros de URL (?ano=, ?estado=, ...). Valor inválido é ignorado. */

export const ESTADOS = [
  "paga",
  "paga_em_parte",
  "liquidada",
  "empenhada",
  "cancelada",
  "sem_execucao",
] as const;

export type ParametrosBusca = Record<string, string | string[] | undefined>;

export function texto(p: ParametrosBusca, nome: string): string | undefined {
  const v = p[nome];
  const s = Array.isArray(v) ? v[0] : v;
  const t = s?.trim();
  return t ? t : undefined;
}

export interface Lido<T> {
  valor: T | undefined;
  /** O parâmetro veio na URL mas foi ignorado por ser inválido. */
  ignorado: boolean;
}

export function inteiro(p: ParametrosBusca, nome: string, min: number, max: number): Lido<number> {
  const t = texto(p, nome);
  if (t === undefined) return { valor: undefined, ignorado: false };
  if (!/^\d{1,9}$/.test(t)) return { valor: undefined, ignorado: true };
  const n = Number(t);
  if (n < min || n > max) return { valor: undefined, ignorado: true };
  return { valor: n, ignorado: false };
}

export function umDe<T extends string>(
  p: ParametrosBusca,
  nome: string,
  opcoes: readonly T[],
): Lido<T> {
  const t = texto(p, nome);
  if (t === undefined) return { valor: undefined, ignorado: false };
  return (opcoes as readonly string[]).includes(t)
    ? { valor: t as T, ignorado: false }
    : { valor: undefined, ignorado: true };
}

export function textoLimitado(p: ParametrosBusca, nome: string, max: number): Lido<string> {
  const t = texto(p, nome);
  if (t === undefined) return { valor: undefined, ignorado: false };
  return t.length <= max ? { valor: t, ignorado: false } : { valor: undefined, ignorado: true };
}

/** Monta "?a=1&b=2" só com os valores definidos. */
export function consulta(valores: Record<string, string | number | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(valores)) {
    if (v !== undefined && v !== null && v !== "") sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}
