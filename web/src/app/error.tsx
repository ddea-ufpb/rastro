"use client";

import Link from "next/link";

export default function Erro({ error, retry }: { error: unknown; retry: () => void }) {
  const referencia =
    error instanceof Error && "digest" in error && typeof error.digest === "string"
      ? error.digest
      : null;
  return (
    <>
      <h1 className="text-3xl font-bold">Algo deu errado do nosso lado</h1>
      <p className="mt-4">
        Não conseguimos mostrar esta página agora. Tente de novo em alguns minutos. O problema não
        foi causado por você.
      </p>
      {referencia ? (
        <p className="mt-2 text-muted-foreground">
          Código de referência: <code>{referencia}</code>
        </p>
      ) : null}
      <div className="mt-6 flex flex-wrap items-center gap-4">
        <button type="button" onClick={() => retry()} className="botao">
          Tentar de novo
        </button>
        <Link href="/">Voltar ao início</Link>
        <Link href="/municipios">Ver todos os municípios</Link>
      </div>
    </>
  );
}
