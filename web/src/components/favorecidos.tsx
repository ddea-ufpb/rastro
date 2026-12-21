import type { Favorecido, NaoIdentificado, PrincipalFavorecido } from "@/lib/api";
import { capitalizar, formatarPeriodo, formatarReais, plural } from "@/lib/formato";
import { AVISO_INTERMEDIARIO, CATEGORIA_FAVORECIDO } from "@/lib/rotulos";

const categoria = (c: string) => CATEGORIA_FAVORECIDO[c] ?? "Outro";

function lugar(f: Favorecido): string {
  const cidade = f.municipio ? capitalizar(f.municipio) : null;
  if (cidade && f.uf) return `${cidade} (${f.uf})`;
  return cidade ?? f.uf ?? "não informado";
}

function AvisoBanco() {
  return <p className="mt-1 text-sm font-medium">{AVISO_INTERMEDIARIO}</p>;
}

/** A05 · "Para quem foi pago" (REQ-59, REQ-60). Tabela no desktop, cartões no celular. */
export function ParaQuemFoiPago({
  favorecidos,
  naoIdentificados,
}: {
  favorecidos: Favorecido[];
  naoIdentificados: NaoIdentificado[];
}) {
  if (favorecidos.length === 0 && naoIdentificados.length === 0) {
    return <p>A fonte ainda não registra pagamentos a favorecidos para esta emenda.</p>;
  }
  return (
    <>
      {favorecidos.length > 0 ? (
        <>
          <table className="hidden w-full border-collapse text-left sm:table">
            <caption className="mb-2 text-left text-muted-foreground">
              Quem recebeu o dinheiro desta emenda, do maior para o menor valor
            </caption>
            <thead>
              <tr className="border-b-2 border-foreground">
                <th scope="col" className="py-2 pr-3">Favorecido</th>
                <th scope="col" className="py-2 pr-3">Onde fica</th>
                <th scope="col" className="py-2 pr-3">Período</th>
                <th scope="col" className="py-2 text-right">Valor recebido</th>
              </tr>
            </thead>
            <tbody>
              {favorecidos.map((f) => (
                <tr key={f.favorecido_codigo} className="border-b border-border align-top">
                  <th scope="row" className="py-2 pr-3 font-normal">
                    <span className="font-semibold">{f.nome}</span>
                    <span className="block text-sm text-muted-foreground">{categoria(f.categoria)}</span>
                    {f.categoria === "intermediario_financeiro" ? <AvisoBanco /> : null}
                  </th>
                  <td className="py-2 pr-3">{lugar(f)}</td>
                  <td className="py-2 pr-3">
                    {formatarPeriodo(f.primeiro_mes, f.ultimo_mes)}
                    <span className="block text-sm text-muted-foreground">
                      {plural(f.pagamentos, "pagamento", "pagamentos")}
                    </span>
                  </td>
                  <td className="py-2 text-right font-semibold whitespace-nowrap tabular-nums">
                    {formatarReais(f.valor_recebido)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <ul className="space-y-3 sm:hidden">
            {favorecidos.map((f) => (
              <li key={f.favorecido_codigo} className="cartao">
                <p className="font-semibold">{f.nome}</p>
                <p className="text-sm text-muted-foreground">{categoria(f.categoria)}</p>
                <dl className="mt-2 space-y-1">
                  <div>
                    <dt className="text-sm text-muted-foreground">Valor recebido</dt>
                    <dd className="font-semibold tabular-nums">{formatarReais(f.valor_recebido)}</dd>
                  </div>
                  <div>
                    <dt className="text-sm text-muted-foreground">Período</dt>
                    <dd>
                      {formatarPeriodo(f.primeiro_mes, f.ultimo_mes)} (
                      {plural(f.pagamentos, "pagamento", "pagamentos")})
                    </dd>
                  </div>
                  <div>
                    <dt className="text-sm text-muted-foreground">Onde fica</dt>
                    <dd>{lugar(f)}</dd>
                  </div>
                </dl>
                {f.categoria === "intermediario_financeiro" ? <AvisoBanco /> : null}
              </li>
            ))}
          </ul>
        </>
      ) : null}

      {naoIdentificados.length > 0 ? (
        <ul className="mt-4 space-y-2">
          {naoIdentificados.map((n) => (
            <li key={n.categoria} className="cartao">
              <p className="font-semibold">{categoria(n.categoria)}</p>
              <p>
                {formatarReais(n.valor_recebido)} em{" "}
                {plural(n.pagamentos, "pagamento", "pagamentos")}. Por regra de privacidade, os
                nomes não são mostrados.
              </p>
            </li>
          ))}
        </ul>
      ) : null}

    </>
  );
}

/** A03 · "Quem mais recebeu" (REQ-79, REQ-60). */
export function QuemMaisRecebeu({ itens, nome }: { itens: PrincipalFavorecido[]; nome: string }) {
  return (
    <section aria-labelledby="quem-recebeu" className="mt-10">
      <h2 id="quem-recebeu" className="text-2xl font-semibold">
        Quem mais recebeu
      </h2>
      <p className="mt-1 text-muted-foreground">
        Quem recebeu mais dinheiro das emendas destinadas a {nome}.
      </p>
      <ul className="mt-3 space-y-3">
        {itens.map((f, i) => (
          <li key={f.favorecido_codigo ?? `${f.categoria}-${i}`} className="cartao">
            <p className="font-semibold">{f.nome}</p>
            <p className="text-sm text-muted-foreground">{categoria(f.categoria)}</p>
            <p className="mt-1">
              <span className="font-semibold tabular-nums">{formatarReais(f.valor_recebido)}</span>{" "}
              em {plural(f.pagamentos, "pagamento", "pagamentos")}
            </p>
            {f.categoria === "intermediario_financeiro" ? <AvisoBanco /> : null}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-muted-foreground">
        Receber o pagamento quer dizer que o dinheiro chegou a essa conta. Não diz como ele foi usado.
      </p>
    </section>
  );
}

