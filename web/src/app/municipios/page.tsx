import type { Metadata } from "next";
import Link from "next/link";

import type { Municipio } from "@/lib/api";
import { todosOsMunicipios } from "@/lib/dados";

export const metadata: Metadata = { title: "Municípios da Paraíba" };

function inicial(nome: string): string {
  return nome.normalize("NFD").replace(/[\u0300-\u036f]/g, "").charAt(0).toUpperCase();
}

export default async function Municipios() {
  const municipios = await todosOsMunicipios();
  const grupos = new Map<string, Municipio[]>();
  for (const m of municipios) {
    const letra = inicial(m.nome);
    grupos.set(letra, [...(grupos.get(letra) ?? []), m]);
  }
  const letras = [...grupos.keys()];

  return (
    <>
      <h1 className="text-3xl font-bold">Municípios da Paraíba</h1>
      <p className="mt-3">
        Os {municipios.length} municípios da Paraíba, em ordem alfabética. Toque no nome da cidade
        para ver as emendas destinadas a ela.
      </p>

      <nav aria-label="Letras" className="mt-6">
        <ul className="flex flex-wrap gap-1">
          {letras.map((l) => (
            <li key={l}>
              <a
                href={`#letra-${l}`}
                className="inline-flex size-12 items-center justify-center rounded-md border border-border font-semibold"
              >
                <span className="sr-only">Municípios com a letra </span>
                {l}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      {letras.map((l) => (
        <section key={l} aria-labelledby={`letra-${l}`} className="mt-8">
          <h2 id={`letra-${l}`} className="border-b border-border pb-1 text-2xl font-semibold">
            {l}
          </h2>
          <ul className="lista-links mt-2 grid grid-cols-1 gap-x-6 sm:grid-cols-2">
            {grupos.get(l)!.map((m) => (
              <li key={m.codigo_ibge}>
                <Link href={`/municipios/${m.codigo_ibge}`}>{m.nome}</Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}
