"use client";

import Link from "next/link";
import { useActionState } from "react";

import { acaoPainel, type EstadoPainel } from "../acoes";

export function Painel() {
  const [estado, acao, enviando] = useActionState<EstadoPainel, FormData>(acaoPainel, {
    tipo: "inicial",
  });

  return (
    <>
      {estado.tipo === "cancelada" ? (
        <p role="status" className="aviso mt-6 font-semibold">
          Assinatura cancelada. A chave deixou de valer e você não vai mais ver estes avisos.
        </p>
      ) : null}

      {estado.tipo !== "painel" ? (
        <form action={acao} className="mt-6 space-y-4">
          {estado.tipo === "erro" ? (
            <p role="alert" className="aviso font-semibold">
              {estado.mensagem}
            </p>
          ) : null}
          <input type="hidden" name="operacao" value="abrir" />
          <div>
            <label htmlFor="chave" className="rotulo">
              Sua chave
            </label>
            <span id="chave-dica" className="dica">
              A chave que apareceu quando você criou os avisos.
            </span>
            <input
              id="chave"
              name="chave"
              type="text"
              required
              minLength={16}
              maxLength={64}
              autoComplete="off"
              autoCapitalize="off"
              spellCheck={false}
              aria-describedby="chave-dica"
              className="campo font-mono"
            />
          </div>
          <button type="submit" className="botao" disabled={enviando}>
            {enviando ? "Abrindo…" : "Ver meus avisos"}
          </button>
        </form>
      ) : (
        <ResultadoPainel estado={estado} acao={acao} enviando={enviando} />
      )}
    </>
  );
}

function ResultadoPainel({
  estado,
  acao,
  enviando,
}: {
  estado: Extract<EstadoPainel, { tipo: "painel" }>;
  acao: (f: FormData) => void;
  enviando: boolean;
}) {
  const novos = estado.avisos.filter((a) => a.novo).length;
  return (
    <>
      <section aria-labelledby="painel-titulo" className="mt-6" role="status">
        <h2 id="painel-titulo" className="text-2xl font-semibold">
          Avisos de {estado.municipio}
        </h2>
        <p className="mt-2">
          Assinatura criada em <time dateTime={estado.criadaEm}>{estado.criadaEmTexto}</time>.{" "}
          {estado.limiar
            ? `Mudanças de valor aparecem quando a diferença for de ${estado.limiar} ou mais.`
            : "Sem valor mínimo: mudanças de valor não aparecem."}
        </p>
        <p className="mt-2">
          <Link href={`/municipios/${estado.codigoMunicipio}`}>Ver a página de {estado.municipio}</Link>
        </p>
      </section>

      <section aria-labelledby="lista-avisos" className="mt-6">
        <h2 id="lista-avisos" className="text-xl font-semibold">
          {estado.avisos.length === 0
            ? "Nenhum aviso ainda"
            : `${estado.avisos.length} ${estado.avisos.length === 1 ? "aviso" : "avisos"}, ${novos} ${novos === 1 ? "novo" : "novos"}`}
        </h2>
        {estado.avisos.length === 0 ? (
          <p className="mt-2">
            Nada mudou em {estado.municipio} desde que você criou os avisos. Os avisos aparecem
            aqui depois de cada atualização dos dados.
          </p>
        ) : (
          <ul className="mt-3 space-y-3">
            {estado.avisos.map((a) => (
              <li key={a.id} className={`cartao ${a.novo ? "border-2 border-primary" : ""}`}>
                {a.novo ? (
                  <p className="mb-1 inline-block rounded-sm bg-primary px-2 text-sm font-semibold text-primary-foreground">
                    Novo
                  </p>
                ) : null}
                <p className="font-semibold">
                  {a.titulo}:{" "}
                  <Link href={`/emendas/${encodeURIComponent(a.idEmenda)}`}>Emenda {a.idEmenda}</Link>
                </p>
                <p>{a.texto}</p>
                <p className="text-sm text-muted-foreground">
                  Registrado em <time dateTime={a.geradoEm}>{a.geradoEmTexto}</time>
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="cancelar-titulo" className="mt-10 border-t border-border pt-6">
        <h2 id="cancelar-titulo" className="text-xl font-semibold">
          Cancelar estes avisos
        </h2>
        <p className="mt-2">Ao cancelar, a chave deixa de valer. Não dá para desfazer.</p>
        <form action={acao} className="mt-3 space-y-3">
          <input type="hidden" name="operacao" value="cancelar" />
          <input type="hidden" name="chave" value={estado.chave} />
          <div className="flex items-center gap-3">
            <input id="confirmar" name="confirmar" type="checkbox" required className="size-6" />
            <label htmlFor="confirmar">Sim, quero cancelar os avisos de {estado.municipio}</label>
          </div>
          <button type="submit" className="botao-secundario" disabled={enviando}>
            Cancelar a assinatura
          </button>
        </form>
      </section>
    </>
  );
}
