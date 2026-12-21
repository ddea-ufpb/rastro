import Link from "next/link";

import { obterVersaoAtiva, type VersaoAtiva } from "@/lib/api";
import { formatarData, formatarDataHora } from "@/lib/formato";

async function versaoOuNada(): Promise<VersaoAtiva | null> {
  try {
    return await obterVersaoAtiva();
  } catch {
    return null;
  }
}

export async function Rodape() {
  const versao = await versaoOuNada();
  return (
    <footer className="mt-12 border-t border-border bg-muted">
      <div className="mx-auto w-full max-w-3xl space-y-2 px-4 py-6 text-sm">
        {versao ? (
          <p>
            Dados do Portal da Transparência (CGU) publicados pela fonte em{" "}
            <time dateTime={versao.data_referencia}>{formatarData(versao.data_referencia)}</time>
            {versao.ultima_verificacao ? (
              <>
                ; verificados pelo Rastro em{" "}
                <time dateTime={versao.ultima_verificacao}>
                  {formatarDataHora(versao.ultima_verificacao)}
                </time>
              </>
            ) : null}
            .
          </p>
        ) : (
          <p>Dados do Portal da Transparência (CGU). Os dados ainda não foram carregados.</p>
        )}
        <p>
          <Link href="/dados" className="inline-block py-2">
            De onde vêm os dados
          </Link>
          {" · "}
          <Link href="/termos" className="inline-block py-2">
            O que cada termo quer dizer
          </Link>
        </p>
        <p className="text-muted-foreground">
          O Rastro mostra para onde foi o dinheiro. Ele não diz como o dinheiro foi usado.
        </p>
      </div>
    </footer>
  );
}
