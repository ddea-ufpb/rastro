"""Mede uma ou mais execuções contra o gabarito.

    python3 medir.py execucoes/exec1-pobre.jsonl execucoes/exec2-boa.jsonl --saida execucoes/medidas

Grava <saida>.json e <saida>.md com as cinco medidas do tutorial (formato válido, acurácia,
tempo total, passos por item, não resolvidos), a matriz de confusão, confiança × acerto e a
lista de erros com o texto do item.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CATEGORIAS = [c["categoria"] for c in
              json.loads((AQUI / "referencia" / "categorias_boa.json").read_text(encoding="utf-8"))["categorias"]]


def formato_valido(l: dict) -> bool:
    if l.get("status") == "resolvido":
        return l.get("categoria") in CATEGORIAS and l.get("confianca") in ("alta", "media", "baixa")
    return l.get("status") == "nao_resolvido" and l.get("categoria") == "" and bool(l.get("motivo"))


def medir(gabarito: dict[str, str], linhas: list[dict]) -> dict:
    por_id = {l["id"]: l for l in linhas}
    faltando = sorted(set(gabarito) - set(por_id))
    n = len(gabarito)
    acertos = sum(por_id.get(i, {}).get("categoria") == c for i, c in gabarito.items())
    resolvidos = [l for l in linhas if l["status"] == "resolvido"]
    confusao = Counter((gabarito[l["id"]], l["categoria"] or "(nao_resolvido)") for l in linhas if l["id"] in gabarito)
    conf = Counter((l["confianca"] or "(vazia)", l["categoria"] == gabarito.get(l["id"])) for l in resolvidos)
    passos = [l["execucao"]["passos"] for l in linhas]
    return {
        "execucao": {k: linhas[0]["execucao"][k] for k in ("modelo", "spec", "max_passos", "pensar")} if linhas else {},
        "itens": n, "faltando_na_saida": faltando,
        "formato_valido": sum(map(formato_valido, linhas)),
        "acertos": acertos, "acuracia": round(acertos / n, 3),
        "acuracia_entre_resolvidos": round(sum(l["categoria"] == gabarito[l["id"]] for l in resolvidos) / len(resolvidos), 3)
        if resolvidos else None,
        "tempo_total_s": round(sum(l["execucao"]["segundos"] for l in linhas), 1),
        "passos_medio": round(sum(passos) / len(passos), 2) if passos else None,
        "passos_max": max(passos, default=None),
        "nao_resolvidos": sum(l["status"] == "nao_resolvido" for l in linhas),
        "confusao": [{"gabarito": g, "modelo": m, "n": v} for (g, m), v in sorted(confusao.items())],
        "confianca_x_acerto": [{"confianca": c, "acertou": a, "n": v} for (c, a), v in sorted(conf.items())],
        "erros": [{"id": l["id"], "texto": l["texto"], "gabarito": gabarito[l["id"]], "modelo": l["categoria"],
                   "confianca": l["confianca"], "justificativa": l["justificativa"], "motivo": l["motivo"],
                   "chamadas": l["execucao"]["chamadas"]}
                  for l in linhas if l["id"] in gabarito and l["categoria"] != gabarito[l["id"]]],
    }


def tabela_confusao(m: dict) -> str:
    cols = CATEGORIAS + ["(nao_resolvido)"]
    usadas_l = [c for c in CATEGORIAS if any(x["gabarito"] == c for x in m["confusao"])]
    usadas_c = [c for c in cols if any(x["modelo"] == c for x in m["confusao"])]
    cel = {(x["gabarito"], x["modelo"]): x["n"] for x in m["confusao"]}
    linhas = ["| gabarito \\ modelo | " + " | ".join(usadas_c) + " |", "| :-- |" + " --: |" * len(usadas_c)]
    for g in usadas_l:
        linhas.append(f"| **{g}** | " + " | ".join(str(cel.get((g, c), "")) for c in usadas_c) + " |")
    return "\n".join(linhas)


def markdown(nome: str, m: dict) -> str:
    e = m["execucao"]
    s = [f"## {nome}", "",
         f"Modelo `{e.get('modelo')}`, spec `{e.get('spec')}`, teto {e.get('max_passos')} passos, raciocínio {'ligado' if e.get('pensar') else 'desligado'}.", "",
         "| Medida | Valor |", "| :-- | --: |",
         f"| Formato válido | {m['formato_valido']}/{m['itens']} |",
         f"| Acurácia | {m['acertos']}/{m['itens']} = {m['acuracia']:.1%} |",
         f"| Acurácia entre os resolvidos | {m['acuracia_entre_resolvidos'] if m['acuracia_entre_resolvidos'] is None else format(m['acuracia_entre_resolvidos'], '.1%')} |",
         f"| Tempo total | {m['tempo_total_s']} s |",
         f"| Passos por item | média {m['passos_medio']}, máximo {m['passos_max']} |",
         f"| Não resolvidos | {m['nao_resolvidos']} |", "",
         "### Matriz de confusão", "", tabela_confusao(m), "",
         "### Confiança declarada × acerto", "", "| confiança | acertou | n |", "| :-- | :-- | --: |"]
    s += [f"| {x['confianca']} | {'sim' if x['acertou'] else 'não'} | {x['n']} |" for x in m["confianca_x_acerto"]]
    s += ["", f"### Erros ({len(m['erros'])})", "", "| id | texto | gabarito | modelo | confiança |", "| :-- | :-- | :-- | :-- | :-- |"]
    s += [f"| {x['id']} | {x['texto'][:90].replace('|', '/')} | {x['gabarito']} | {x['modelo'] or '(' + x['motivo'][:30] + ')'} | {x['confianca']} |"
          for x in m["erros"]]
    return "\n".join(s) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("execucoes", nargs="+", type=Path)
    p.add_argument("--saida", type=Path, required=True)
    a = p.parse_args()
    gabarito = {g["id"]: g["categoria"] for g in map(json.loads, (AQUI / "gabarito.jsonl").open(encoding="utf-8"))}
    todas = {}
    md = ["# Medidas", ""]
    for arq in a.execucoes:
        linhas = [json.loads(l) for l in arq.open(encoding="utf-8")]
        todas[arq.name] = m = medir(gabarito, linhas)
        md.append(markdown(arq.name, m))
    if len(a.execucoes) == 2:
        e1, e2 = (set(x["id"] for x in todas[arq.name]["erros"]) for arq in a.execucoes)
        md += ["## Erros que persistiram nas duas", ""] + [f"- {i}" for i in sorted(e1 & e2)] + [""]
    a.saida.with_suffix(".json").write_text(json.dumps(todas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    a.saida.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    for nome, m in todas.items():
        print(f"{nome}: acurácia {m['acuracia']:.1%}, formato {m['formato_valido']}/{m['itens']}, "
              f"{m['tempo_total_s']}s, {m['passos_medio']} passos/item, {m['nao_resolvidos']} não resolvidos")


if __name__ == "__main__":
    main()
