import "server-only";

import { notFound } from "next/navigation";
import { cache } from "react";

import { obterEmenda } from "@/lib/api";

const ID_EMENDA = /^([0-9]{12}|SI-[0-9]{4}-[0-9a-f]{8})$/;

/** Detalhe da emenda, uma chamada por requisição (página e metadados). */
export const carregarEmenda = cache(async (id: string) => {
  if (!ID_EMENDA.test(id)) notFound();
  return obterEmenda(id);
});
