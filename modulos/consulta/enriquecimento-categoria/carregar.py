"""Carrega dados.jsonl no banco SQLite do módulo consulta.

    python3 carregar.py dados.jsonl --banco rastro.db

Cria a tabela CategoriaObjeto (esquema em ESQUEMA.md) se faltar e grava uma linha por objeto,
com chave = `chave` do corpus. Rodar de novo substitui a linha da mesma chave, não duplica.
Tudo numa transação: se uma linha for inválida, nada é gravado.

Regra de uso (ESQUEMA.md): a tela só mostra a categoria quando revisar = 0. revisar = 1 quando
o item não foi resolvido ou a confiança não é 'alta'.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CATEGORIAS = [c["categoria"] for c in
              json.loads((AQUI / "referencia" / "categorias_boa.json").read_text(encoding="utf-8"))["categorias"]]

ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS CategoriaObjeto (
    chave TEXT PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    codigo_emenda TEXT NOT NULL CHECK (length(codigo_emenda) = 12),
    municipio_codigo_ibge TEXT NOT NULL CHECK (length(municipio_codigo_ibge) = 7),
    municipio TEXT NOT NULL,
    origem_objeto TEXT NOT NULL CHECK (origem_objeto IN ('convenio', 'plano_acao_te')),
    numero_convenio TEXT,
    plano_acao TEXT,
    texto_objeto TEXT NOT NULL,
    valor_objeto_centavos INTEGER NOT NULL,
    estado_execucao TEXT NOT NULL CHECK (estado_execucao IN
        ('sem_execucao', 'empenhada', 'liquidada', 'paga_em_parte', 'paga')),
    estado_execucao_escopo TEXT NOT NULL CHECK (estado_execucao_escopo IN ('municipio', 'emenda')),
    funcao_oficial TEXT NOT NULL,
    categoria TEXT CHECK (categoria IN ({", ".join(f"'{c}'" for c in CATEGORIAS)}, '')),
    confianca TEXT CHECK (confianca IN ('alta', 'media', 'baixa', '')),
    status TEXT NOT NULL CHECK (status IN ('resolvido', 'nao_resolvido')),
    motivo TEXT NOT NULL,
    revisar BOOLEAN NOT NULL,
    modelo TEXT NOT NULL,
    spec TEXT NOT NULL,
    fonte TEXT NOT NULL,
    coletado_em DATE NOT NULL,
    CHECK ((status = 'resolvido') = (categoria <> ''))
);
CREATE INDEX IF NOT EXISTS ix_categoria_municipio ON CategoriaObjeto (municipio_codigo_ibge, categoria);
"""


def linha_para_registro(l: dict) -> dict:
    c = l["campos"]
    return {
        "chave": l["chave"], "id": l["id"], "codigo_emenda": c["codigo_emenda"],
        "municipio_codigo_ibge": c["municipio_codigo_ibge"], "municipio": c["municipio"],
        "origem_objeto": c["origem_objeto"], "numero_convenio": c["numero_convenio"], "plano_acao": c["plano_acao"],
        "texto_objeto": l["texto"], "valor_objeto_centavos": c["valor_objeto_centavos"],
        "estado_execucao": c["estado_execucao"], "estado_execucao_escopo": c["estado_execucao_escopo"],
        "funcao_oficial": c["funcao_oficial"], "categoria": l["categoria"], "confianca": l["confianca"],
        "status": l["status"], "motivo": l["motivo"],
        "revisar": int(l["status"] != "resolvido" or l["confianca"] != "alta"),
        "modelo": l["execucao"]["modelo"], "spec": l["execucao"]["spec"],
        "fonte": l["fonte"], "coletado_em": l["coletado_em"],
    }


def carregar(dados: Path, banco: Path) -> int:
    registros = []
    for n, texto in enumerate(dados.open(encoding="utf-8"), 1):
        try:
            registros.append(linha_para_registro(json.loads(texto)))
        except (KeyError, json.JSONDecodeError) as e:
            sys.exit(f"{dados}:{n}: linha inválida ({type(e).__name__}: {e}); nada foi gravado")
    con = sqlite3.connect(banco)
    try:
        with con:  # uma transação: ou tudo, ou nada
            con.executescript(ESQUEMA)
            cols = list(registros[0]) if registros else []
            con.executemany(f"INSERT OR REPLACE INTO CategoriaObjeto ({', '.join(cols)}) "
                            f"VALUES ({', '.join(':' + c for c in cols)})", registros)
    except sqlite3.IntegrityError as e:
        sys.exit(f"restrição violada ({e}); nada foi gravado")
    finally:
        con.close()
    return len(registros)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dados", type=Path)
    p.add_argument("--banco", type=Path, default=AQUI / "rastro.db")
    a = p.parse_args()
    print(f"{carregar(a.dados, a.banco)} linhas em CategoriaObjeto ({a.banco})")
