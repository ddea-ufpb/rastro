import type { Metadata } from "next";
import Link from "next/link";

import { todosOsMunicipios } from "@/lib/dados";
import { texto } from "@/lib/filtros";

import { FormAssinatura } from "./form-assinatura";

export const metadata: Metadata = { title: "Receber avisos" };

export default async function Avisos({ searchParams }: PageProps<"/avisos">) {
  const bruto = texto(await searchParams, "municipio");
  const municipios = await todosOsMunicipios();
  const inicial = municipios.some((m) => m.codigo_ibge === bruto) ? bruto : undefined;

  return (
    <>
      <h1 className="text-3xl font-bold">Receber avisos de uma cidade</h1>
      <p className="mt-4">
        Escolha uma cidade e o Rastro guarda, a cada atualização dos dados, o que mudou nas
        emendas dela: emendas novas ou que saíram, mudança de fase, de destino e, se você quiser,
        de valor.
      </p>
      <p className="mt-2">
        Não precisa de conta, e-mail nem telefone. Você recebe uma chave e, com ela, vê seus
        avisos em <Link href="/avisos/painel">Meus avisos</Link>.
      </p>
      <FormAssinatura
        municipios={municipios.map((m) => ({ codigo: m.codigo_ibge, nome: m.nome }))}
        inicial={inicial}
      />
      <p className="mt-8">
        Já tem uma chave? <Link href="/avisos/painel">Ver meus avisos</Link>.
      </p>
    </>
  );
}
