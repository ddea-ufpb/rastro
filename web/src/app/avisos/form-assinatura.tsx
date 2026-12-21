"use client";

import Link from "next/link";
import { useActionState } from "react";

import { criarAviso, type EstadoCriacao } from "./acoes";

interface Opcao {
  codigo: string;
  nome: string;
}

export function FormAssinatura({ municipios, inicial }: { municipios: Opcao[]; inicial?: string }) {
  const [estado, acao, enviando] = useActionState<EstadoCriacao, FormData>(criarAviso, {
    tipo: "inicial",
  });

  if (estado.tipo === "criada") {
    return (
      <section aria-labelledby="chave-titulo" className="cartao mt-6 border-2 border-primary" role="status">
        <h2 id="chave-titulo" className="text-2xl font-semibold">
          Seus avisos de {estado.municipio} foram criados
        </h2>
        <p className="mt-3 font-semibold">Guarde esta chave agora. Ela aparece só esta vez.</p>
        <p className="mt-3">Sua chave:</p>
        <p className="mt-1 rounded-md border-2 border-dashed border-foreground bg-muted p-3 font-mono text-xl break-all select-all">
          {estado.chave}
        </p>
        <ul className="mt-4 list-disc space-y-1 pl-6">
          <li>Copie a chave e guarde num lugar seguro, como um bloco de notas ou uma mensagem para você mesmo.</li>
          <li>Não temos como mostrar a chave de novo nem recuperá-la: não guardamos a chave, só um código feito a partir dela.</li>
          <li>Não compartilhe a chave: quem tiver a chave vê e pode cancelar estes avisos.</li>
          <li>
            Para ver os avisos, entre em <Link href="/avisos/painel">Meus avisos</Link> e digite a
            chave.
          </li>
        </ul>
        <p className="mt-3">
          {estado.limiar
            ? `Você vai ver mudanças de fase, de destino e de emendas novas ou que saíram. Mudanças de valor aparecem quando a diferença for de ${estado.limiar} ou mais.`
            : "Você vai ver mudanças de fase, de destino e de emendas novas ou que saíram. Mudanças de valor não aparecem, porque você não escolheu um valor mínimo."}
        </p>
      </section>
    );
  }

  const municipioAtual = estado.tipo === "erro" && estado.municipio ? estado.municipio : (inicial ?? "");
  const limiarAtual = estado.tipo === "erro" ? (estado.limiar ?? "") : "";

  return (
    <form action={acao} className="mt-6 space-y-6" aria-describedby={estado.tipo === "erro" ? "erro-form" : undefined}>
      {estado.tipo === "erro" ? (
        <p id="erro-form" role="alert" className="aviso font-semibold">
          {estado.mensagem}
        </p>
      ) : null}
      <div>
        <label htmlFor="municipio" className="rotulo">
          Município
        </label>
        <select
          id="municipio"
          name="municipio"
          required
          defaultValue={municipioAtual}
          key={municipioAtual}
          className="campo"
        >
          <option value="">Escolha o município</option>
          {municipios.map((m) => (
            <option key={m.codigo} value={m.codigo}>
              {m.nome}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="limiar" className="rotulo">
          Valor mínimo para avisar mudanças de valor, em reais (opcional)
        </label>
        <span id="limiar-dica" className="dica">
          Só números, sem centavos. Por exemplo: 50000 para R$ 50.000,00. Deixe vazio para não
          receber avisos de mudança de valor.
        </span>
        <input
          id="limiar"
          name="limiar"
          type="text"
          inputMode="numeric"
          autoComplete="off"
          defaultValue={limiarAtual}
          key={`limiar-${limiarAtual}`}
          aria-describedby="limiar-dica"
          className="campo sm:w-64"
        />
      </div>
      <button type="submit" className="botao" disabled={enviando}>
        {enviando ? "Criando…" : "Criar meus avisos"}
      </button>
    </form>
  );
}
