"""Testes do carregar e do medir com dados sintéticos. python3 -m pytest test_carregar_medir.py ou python3 test_carregar_medir.py"""

import json
import sqlite3
import tempfile
from pathlib import Path

import carregar
import medir


def _linha(id_, categoria, confianca="alta", status="resolvido"):
    return {"id": id_, "chave": "k" + id_, "texto": "Reforma de Ginásio", "fonte": "f:2", "coletado_em": "2026-12-01",
            "campos": {"codigo_emenda": "202412700001", "municipio_codigo_ibge": "2516805", "municipio": "Triunfo",
                       "origem_objeto": "plano_acao_te", "numero_convenio": None, "plano_acao": "0903-1",
                       "valor_objeto_centavos": 100, "estado_execucao": "paga", "estado_execucao_escopo": "emenda",
                       "funcao_oficial": "Encargos especiais"},
            "categoria": categoria, "confianca": confianca, "justificativa": "", "status": status,
            "motivo": "" if status == "resolvido" else "teto",
            "execucao": {"modelo": "qwen3:1.7b", "spec": "boa-1", "passos": 2, "segundos": 1.5,
                         "chamadas": [], "max_passos": 6, "pensar": False}}


def _arquivo(linhas):
    d = Path(tempfile.mkdtemp())
    (d / "dados.jsonl").write_text("".join(json.dumps(l) + "\n" for l in linhas), encoding="utf-8")
    return d


def test_carregar_idempotente_e_revisar():
    d = _arquivo([_linha("a", "esporte_cultura_lazer"), _linha("b", "saude", "media"),
                  _linha("c", "", "", "nao_resolvido")])
    for _ in range(2):
        assert carregar.carregar(d / "dados.jsonl", d / "r.db") == 3
    con = sqlite3.connect(d / "r.db")
    assert con.execute("SELECT id, revisar FROM CategoriaObjeto ORDER BY id").fetchall() == [("a", 0), ("b", 1), ("c", 1)]


def test_carregar_tudo_ou_nada():
    d = _arquivo([_linha("a", "saude"), _linha("b", "categoria_inventada")])
    try:
        carregar.carregar(d / "dados.jsonl", d / "r.db")
        raise AssertionError("devia falhar")
    except SystemExit:
        pass
    con = sqlite3.connect(d / "r.db")
    assert con.execute("SELECT count(*) FROM CategoriaObjeto").fetchone() == (0,)


def test_medir():
    gab = {"a": "saude", "b": "educacao", "c": "infraestrutura"}
    m = medir.medir(gab, [_linha("a", "saude"), _linha("b", "saude", "baixa"), _linha("c", "", "", "nao_resolvido")])
    assert m["acertos"] == 1 and m["nao_resolvidos"] == 1 and m["formato_valido"] == 3
    assert {"gabarito": "educacao", "modelo": "saude", "n": 1} in m["confusao"]
    assert len(m["erros"]) == 2


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
    print("ok")
