#!/usr/bin/env node
/*
 * Verificação de acessibilidade (axe-core) das páginas públicas do Rastro.
 *
 * Uso:  BASE_URL=http://127.0.0.1:3000 pnpm test:a11y
 *
 * Visita uma lista fixa de rotas em 1280 px e em 320 px e falha se o axe achar
 * qualquer violação (WCAG 2.0/2.1/2.2 A e AA). Rotas que respondem 503 (ainda sem
 * dados publicados) são puladas. A emenda de exemplo vem da própria API, via página
 * de emendas de João Pessoa; se não houver emenda, essas rotas são puladas.
 */
import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright";

const BASE_URL = (process.env.BASE_URL || "http://127.0.0.1:3000").replace(/\/+$/, "");
const LARGURAS = [1280, 320];
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"];

const ROTAS = [
  "/",
  "/?q=jo",
  "/municipios",
  "/municipios/2507507",
  "/municipios/2507507/emendas",
  "/sem-municipio",
  "/termos",
  "/termos/paga",
  "/mudancas",
  "/dados",
  "/avisos",
  "/avisos/painel",
  "/pagina-que-nao-existe",
];

async function acharEmenda(page) {
  const r = await page.goto(`${BASE_URL}/municipios/2507507/emendas`, { waitUntil: "load" });
  if (!r || r.status() !== 200) return null;
  const href = await page
    .locator('a[href^="/emendas/"]')
    .first()
    .getAttribute("href")
    .catch(() => null);
  return href;
}

function resumir(v) {
  const alvos = v.nodes
    .slice(0, 5)
    .map((n) => `      - ${n.target.join(" ")}: ${n.failureSummary?.split("\n").join(" ")}`)
    .join("\n");
  return `  [${v.impact}] ${v.id}: ${v.help}\n    ${v.helpUrl}\n${alvos}`;
}

const browser = await chromium.launch();
let falhas = 0;
let verificadas = 0;
try {
  const contexto = await browser.newContext({ locale: "pt-BR" });
  const page = await contexto.newPage();

  const emenda = await acharEmenda(page);
  const rotas = [...ROTAS];
  if (emenda) rotas.push(emenda, `${emenda}/citar`);
  else console.log("Aviso: nenhuma emenda encontrada; /emendas/<id> e /citar foram pulados.");
  // Emenda com favorecidos e banco intermediário (tabela e cartões de "Para quem foi pago").
  const exemplo = "/emendas/202171160010";
  const r = await page.goto(`${BASE_URL}${exemplo}`, { waitUntil: "load" });
  if (r?.status() === 200 && exemplo !== emenda) rotas.push(exemplo);

  for (const largura of LARGURAS) {
    await page.setViewportSize({ width: largura, height: 900 });
    for (const rota of rotas) {
      const resposta = await page.goto(`${BASE_URL}${rota}`, { waitUntil: "load" });
      const status = resposta?.status() ?? 0;
      if (status === 503) {
        console.log(`pulada  ${largura}px ${rota} (503)`);
        continue;
      }
      const esperado = rota === "/pagina-que-nao-existe" ? 404 : 200;
      if (status !== esperado) {
        falhas++;
        console.log(`FALHOU  ${largura}px ${rota}: status ${status}, esperado ${esperado}`);
        continue;
      }
      // Sem rolagem horizontal em 320 px (WCAG 1.4.10).
      const transborda = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
      );
      const resultado = await new AxeBuilder({ page }).withTags(TAGS).analyze();
      verificadas++;
      const problemas = resultado.violations;
      if (problemas.length === 0 && !transborda) {
        console.log(`ok      ${largura}px ${rota}`);
        continue;
      }
      falhas++;
      console.log(`FALHOU  ${largura}px ${rota}`);
      if (transborda) console.log("  a página tem rolagem horizontal nesta largura");
      for (const v of problemas) console.log(resumir(v));
    }
  }
} finally {
  await browser.close();
}

console.log(`\n${verificadas} verificações, ${falhas} com problema.`);
process.exit(falhas > 0 || verificadas === 0 ? 1 : 0);
