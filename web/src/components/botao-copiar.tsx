"use client";

import { useState, useSyncExternalStore } from "react";

const assinar = () => () => {};

/**
 * Botão "Copiar citação": melhoria progressiva. Sem JavaScript ele não aparece,
 * e o texto continua selecionável na página.
 */
export function BotaoCopiar({ texto, rotulo = "Copiar citação" }: { texto: string; rotulo?: string }) {
  const montado = useSyncExternalStore(
    assinar,
    () => typeof navigator !== "undefined" && Boolean(navigator.clipboard),
    () => false,
  );
  const [mensagem, setMensagem] = useState("");

  async function copiar() {
    try {
      await navigator.clipboard.writeText(texto);
      setMensagem("Citação copiada");
    } catch {
      setMensagem("Não foi possível copiar. Selecione o texto e copie.");
    }
  }

  return (
    <div className="mt-3">
      {montado ? (
        <button type="button" onClick={copiar} className="botao">
          {rotulo}
        </button>
      ) : null}
      <p aria-live="polite" role="status" className="mt-2 min-h-6 font-medium">
        {mensagem}
      </p>
    </div>
  );
}
