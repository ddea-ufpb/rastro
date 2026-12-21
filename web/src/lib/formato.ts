/*
 * Formatação em pt-BR. Dinheiro chega como texto decimal ("192706767.94") ou
 * como centavos ("19270676794") e é formatado só com texto e BigInt, nunca float.
 */

const ZERO = BigInt(0);
const UM = BigInt(1);
const CEM = BigInt(100);
const MIL = BigInt(1000);

function agruparMilhares(inteiro: string): string {
  return inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

/** Converte texto decimal da API em centavos (BigInt). Lança erro se o texto não for número. */
export function paraCentavos(valor: string): bigint {
  const t = valor.trim();
  const m = /^(-)?(\d+)(?:\.(\d+))?$/.exec(t);
  if (!m) throw new Error(`Valor em dinheiro inválido: ${valor}`);
  const [, sinal, inteiro, frac = ""] = m;
  // Arredonda para centavos (meio para cima), só com texto.
  let centavos = BigInt(inteiro) * CEM + BigInt((frac + "00").slice(0, 2));
  if (frac.length > 2 && Number(frac[2]) >= 5) centavos += UM;
  return sinal ? -centavos : centavos;
}

/** Formata centavos (BigInt ou texto de inteiro) como "R$ 1.234,56". */
export function formatarCentavos(centavos: bigint | string): string {
  let c = typeof centavos === "bigint" ? centavos : BigInt(centavos.trim());
  const negativo = c < ZERO;
  if (negativo) c = -c;
  const inteiro = (c / CEM).toString();
  const resto = (c % CEM).toString().padStart(2, "0");
  return `${negativo ? "-" : ""}R$ ${agruparMilhares(inteiro)},${resto}`;
}

/** "192706767.94" → "R$ 192.706.767,94" */
export function formatarReais(valor: string): string {
  return formatarCentavos(paraCentavos(valor));
}

/** Limiar em reais inteiros (assinatura) → "R$ 1.000,00" */
export function formatarReaisInteiros(reais: number): string {
  return formatarCentavos(BigInt(Math.trunc(reais)) * CEM);
}

export function maiorQueZero(valor: string): boolean {
  return paraCentavos(valor) > ZERO;
}

/** Proporção (0–100) de `valor` sobre `maximo`, para a largura das barras. Só visual. */
export function percentual(valor: string, maximo: string): number {
  const v = paraCentavos(valor);
  const m = paraCentavos(maximo);
  if (m <= ZERO || v <= ZERO) return 0;
  return Number((v * MIL) / m) / 10;
}

export function formatarNumero(n: number): string {
  return agruparMilhares(String(n));
}

/** Plural simples: plural(3, "emenda", "emendas") → "3 emendas" */
export function plural(n: number, um: string, varios: string): string {
  return `${formatarNumero(n)} ${n === 1 ? um : varios}`;
}

const FUSO = "America/Recife";

/** "2026-12-18" → "18/12/2026" (data sem hora, sem conversão de fuso). */
export function formatarData(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return iso;
  if (iso.length <= 10) return `${m[3]}/${m[2]}/${m[1]}`;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return `${m[3]}/${m[2]}/${m[1]}`;
  return new Intl.DateTimeFormat("pt-BR", {
    timeZone: FUSO,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(d);
}

/** Data e hora no fuso de Recife: "20/12/2026 às 19:36". */
export function formatarDataHora(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const partes = new Intl.DateTimeFormat("pt-BR", {
    timeZone: FUSO,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(d);
  const p = (t: string) => partes.find((x) => x.type === t)?.value ?? "";
  return `${p("day")}/${p("month")}/${p("year")} às ${p("hour")}:${p("minute")}`;
}

/** Texto em MAIÚSCULAS da fonte → "Maiúsculas Só na Inicial" para leitura. */
export function capitalizar(texto: string): string {
  const minusculas = new Set(["de", "da", "do", "das", "dos", "e", "em", "para", "a", "o"]);
  return texto
    .toLocaleLowerCase("pt-BR")
    .split(/(\s+)/)
    .map((p, i) =>
      i > 0 && minusculas.has(p) ? p : p.charAt(0).toLocaleUpperCase("pt-BR") + p.slice(1),
    )
    .join("");
}

const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

/** "2026-05" → "mai/2026" */
export function formatarMes(anoMes: string): string {
  const m = /^(\d{4})-(\d{2})/.exec(anoMes);
  if (!m) return anoMes;
  return `${MESES[Number(m[2]) - 1] ?? m[2]}/${m[1]}`;
}

/** Período entre dois meses: "fev/2022 a ago/2022" ou só "mai/2026". */
export function formatarPeriodo(inicio: string | null, fim: string | null): string {
  if (!inicio && !fim) return "não informado";
  if (!inicio || !fim || inicio === fim) return formatarMes((inicio ?? fim) as string);
  return `${formatarMes(inicio)} a ${formatarMes(fim)}`;
}
