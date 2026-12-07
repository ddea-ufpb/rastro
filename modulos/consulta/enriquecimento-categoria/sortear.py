"""Gabarito da Etapa 2: sorteia 40 itens do corpus e fecha a rotulagem humana.

    python3 sortear.py            # 1. grava rotular.csv com 40 itens e a coluna categoria VAZIA
    (a Sarah preenche a coluna categoria à mão, seguindo ROTULAGEM.md)
    python3 sortear.py --fechar   # 2. valida a planilha e grava gabarito.jsonl + gabarito.meta.json

O gabarito tem que ir para um commit ANTES da primeira execução do enriquecedor; o agente.py
se recusa a rodar se gabarito.jsonl não estiver commitado e igual ao HEAD.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI.parent / "coleta-emendas" / "corpus.jsonl"
PLANILHA = AQUI / "rotular.csv"
GABARITO = AQUI / "gabarito.jsonl"
META = AQUI / "gabarito.meta.json"
SEMENTE = 20261201
TAMANHO = 40
COLUNAS = ["id", "origem_objeto", "municipio", "funcao_oficial", "texto", "categoria", "nota"]


def categorias_validas() -> set[str]:
    ref = json.loads((AQUI / "referencia" / "categorias_boa.json").read_text(encoding="utf-8"))
    return {c["categoria"] for c in ref["categorias"]}


def sortear() -> None:
    if PLANILHA.exists():
        sys.exit(f"{PLANILHA.name} já existe; apague à mão se quiser sortear de novo")
    corpus = [json.loads(l) for l in CORPUS.open(encoding="utf-8")]
    corpus.sort(key=lambda i: i["id"])  # ordem estável, independente da ordem do arquivo
    amostra = random.Random(SEMENTE).sample(corpus, TAMANHO)
    with PLANILHA.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        w.writeheader()
        for i in amostra:
            c = i["campos"]
            w.writerow({"id": i["id"], "origem_objeto": c["origem_objeto"], "municipio": c["municipio"],
                        "funcao_oficial": c["funcao_oficial"], "texto": i["texto"], "categoria": "", "nota": ""})
    print(f"{PLANILHA.name}: {TAMANHO} itens (semente {SEMENTE}). Preencha a coluna categoria à mão.")


def fechar() -> None:
    validas = categorias_validas()
    linhas = list(csv.DictReader(PLANILHA.open(encoding="utf-8", newline="")))
    erros = [f"{l['id']}: categoria {l['categoria']!r}" for l in linhas if l["categoria"].strip() not in validas]
    if len(linhas) != TAMANHO or erros:
        sys.exit(f"{len(linhas)} linhas; inválidas:\n  " + "\n  ".join(erros or ["(nenhuma)"]))
    with GABARITO.open("w", encoding="utf-8", newline="\n") as f:
        for l in linhas:
            f.write(json.dumps({"id": l["id"], "texto": l["texto"], "categoria": l["categoria"].strip(),
                                "nota": l["nota"].strip()}, ensure_ascii=False) + "\n")
    meta = {
        "rotulado_por": "Sarah (rotulagem humana, coluna categoria de rotular.csv)",
        "guia": "ROTULAGEM.md + referencia/categorias_boa.json",
        "semente": SEMENTE, "tamanho": TAMANHO,
        "corpus_sha256": hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
        "gabarito_sha256": hashlib.sha256(GABARITO.read_bytes()).hexdigest(),
        "fechado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{GABARITO.name} gravado. Faça o commit AGORA, antes de rodar o agente.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fechar", action="store_true")
    fechar() if p.parse_args().fechar else sortear()
