import type { Metadata } from "next";
import Link from "next/link";

import { Painel } from "./painel";

export const metadata: Metadata = { title: "Meus avisos" };

export default function MeusAvisos() {
  return (
    <>
      <h1 className="text-3xl font-bold">Meus avisos</h1>
      <p className="mt-4">
        Digite a chave que você recebeu ao criar os avisos. A chave não aparece no endereço da
        página.
      </p>
      <Painel />
      <p className="mt-8">
        Ainda não tem uma chave? <Link href="/avisos">Crie seus avisos</Link>.
      </p>
    </>
  );
}
