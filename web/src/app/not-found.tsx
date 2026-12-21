import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Página não encontrada" };

export default function NaoEncontrada() {
  return (
    <>
      <h1 className="text-3xl font-bold">Não encontramos esta página</h1>
      <p className="mt-4">
        O endereço pode estar errado, ou o que você procura não está na versão atual dos dados.
        Se era uma emenda, a fonte pode ter corrigido ou reorganizado esse registro.
      </p>
      <form action="/" method="get" role="search" aria-label="Buscar município" className="mt-6">
        <label htmlFor="q-404" className="rotulo">
          Busque sua cidade
        </label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id="q-404"
            name="q"
            type="search"
            minLength={2}
            maxLength={60}
            autoComplete="off"
            className="campo sm:flex-1"
          />
          <button type="submit" className="botao">
            Buscar
          </button>
        </div>
      </form>
      <ul className="lista-links mt-6">
        <li>
          <Link href="/municipios">Ver todos os municípios da Paraíba</Link>
        </li>
        <li>
          <Link href="/dados">De onde vêm os dados e quando foram atualizados</Link>
        </li>
        <li>
          <Link href="/">Voltar ao início</Link>
        </li>
      </ul>
    </>
  );
}
