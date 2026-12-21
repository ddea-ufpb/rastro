import type { Metadata } from "next";
import Link from "next/link";

import { LinkExterno } from "@/components/comuns";
import {
  listarVerificacoes,
  obterVersaoAtiva,
  SemDadosAinda,
  type VersaoAtiva,
  type Verificacao,
} from "@/lib/api";
import { formatarData, formatarDataHora, formatarNumero } from "@/lib/formato";
import { MOTIVO_VERIFICACAO, RESULTADO_VERIFICACAO } from "@/lib/rotulos";

export const metadata: Metadata = { title: "De onde vêm os dados" };

async function versaoOuNada(): Promise<VersaoAtiva | null> {
  try {
    return await obterVersaoAtiva();
  } catch (e) {
    if (e instanceof SemDadosAinda) return null;
    throw e;
  }
}

export default async function Dados() {
  const [versao, verificacoes] = await Promise.all([versaoOuNada(), listarVerificacoes(10)]);
  return (
    <>
      <h1 className="text-3xl font-bold">De onde vêm os dados</h1>

      <section aria-labelledby="fonte" className="mt-6">
        <h2 id="fonte" className="text-2xl font-semibold">
          Fonte
        </h2>
        <p className="mt-2">
          Os dados vêm do Portal da Transparência, mantido pela Controladoria-Geral da União (CGU):
          o arquivo de dados abertos de Emendas Parlamentares. O Rastro guarda só as emendas
          destinadas à Paraíba e aos seus municípios.
        </p>
        <p className="mt-2">
          <LinkExterno href="https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares">
            Página de download dos dados no Portal da Transparência
          </LinkExterno>
        </p>
      </section>

      <section aria-labelledby="versao" className="cartao mt-8">
        <h2 id="versao" className="text-2xl font-semibold">
          Versão em uso
        </h2>
        {versao ? (
          <dl className="mt-3 space-y-2">
            <div>
              <dt className="text-sm text-muted-foreground">Dados publicados pela fonte em</dt>
              <dd>
                <time dateTime={versao.data_referencia}>{formatarData(versao.data_referencia)}</time>
              </dd>
            </div>
            <div>
              <dt className="text-sm text-muted-foreground">Carregados no Rastro em</dt>
              <dd>
                <time dateTime={versao.publicado_em}>{formatarDataHora(versao.publicado_em)}</time>
              </dd>
            </div>
            <div>
              <dt className="text-sm text-muted-foreground">Número da atualização (lote)</dt>
              <dd>{versao.lote}</dd>
            </div>
            <div>
              <dt className="text-sm text-muted-foreground">Emendas da Paraíba nesta versão</dt>
              <dd>{formatarNumero(versao.emendas)}</dd>
            </div>
            <div>
              <dt className="text-sm text-muted-foreground">Última verificação da fonte</dt>
              <dd>
                {versao.ultima_verificacao ? (
                  <>
                    <time dateTime={versao.ultima_verificacao}>
                      {formatarDataHora(versao.ultima_verificacao)}
                    </time>
                    {versao.ultimo_resultado
                      ? `: ${RESULTADO_VERIFICACAO[versao.ultimo_resultado] ?? versao.ultimo_resultado}`
                      : null}
                  </>
                ) : (
                  "Ainda não houve verificação automática desde esta carga."
                )}
              </dd>
            </div>
          </dl>
        ) : (
          <p className="mt-3">Os dados ainda não foram carregados. Volte mais tarde.</p>
        )}
      </section>

      <section aria-labelledby="verificacoes" className="mt-8">
        <h2 id="verificacoes" className="text-2xl font-semibold">
          Últimas verificações
        </h2>
        {verificacoes.length === 0 ? (
          <p className="mt-2">Nenhuma verificação registrada ainda.</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {verificacoes.map((v) => (
              <LinhaVerificacao key={v.iniciada_em} v={v} />
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="como-funciona" className="mt-8">
        <h2 id="como-funciona" className="text-2xl font-semibold">
          Como funciona
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-6">
          <li>O Rastro confere a fonte todo dia.</li>
          <li>Ele só baixa os dados quando o arquivo da fonte mudou.</li>
          <li>Quem usa o site durante uma atualização vê a versão anterior inteira.</li>
          <li>Se algo falha na atualização, nada muda na tela.</li>
        </ul>
        <p className="mt-4">
          Veja também <Link href="/mudancas">o que mudou na última atualização</Link> e{" "}
          <Link href="/termos">o que cada termo quer dizer</Link>.
        </p>
      </section>
    </>
  );
}

function LinhaVerificacao({ v }: { v: Verificacao }) {
  const resultado = RESULTADO_VERIFICACAO[v.resultado] ?? "resultado registrado sem descrição";
  const motivo = v.motivo ? (MOTIVO_VERIFICACAO[v.motivo] ?? "motivo técnico registrado") : null;
  return (
    <li className="border-b border-border py-2">
      <time dateTime={v.iniciada_em} className="font-medium">
        {formatarDataHora(v.iniciada_em)}
      </time>
      : {resultado}
      {motivo ? ` (${motivo})` : ""}.
    </li>
  );
}
