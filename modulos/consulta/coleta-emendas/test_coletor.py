"""Testes das regras do coletor. Rode com: python3 -m pytest test_coletor.py  (ou python3 test_coletor.py)."""

from collections import Counter

import coletor as c


def _descarta(f, *args, motivo):
    try:
        f(*args)
    except c.Descarte as d:
        assert d.motivo == motivo, d.motivo
        return
    raise AssertionError(f"esperava Descarte({motivo})")


def test_centavos():
    assert c.centavos("250000,00", "v") == 25_000_000
    assert c.centavos("0,05", "v") == 5
    _descarta(c.centavos, "1.250,00", "v", motivo="valor_invalido")


def test_data_iso():
    assert c.data_iso("04/01/2016") == "2016-01-04"


def test_objeto():
    k = Counter()
    assert c.objeto("Pavimentacao  de ruas ", k) == "Pavimentacao de ruas"
    assert k["R02"] == 1
    _descarta(c.objeto, "Sem informação", k, motivo="objeto_ausente")
    _descarta(c.objeto, "339.365,00", k, motivo="objeto_sem_texto")
    _descarta(c.objeto, c.TEXTO_PADRAO_TRANSFEREGOV, k, motivo="objeto_remete_ao_transferegov")


def test_municipio():
    m = {"CONDE": ("2504603", "Conde"), "SAO VICENTE DO SERIDO": ("2515401", "São Vicente do Seridó")}
    assert c.municipio("MUNICIPIO DO CONDE", m, Counter()) == ("2504603", "Conde")
    assert c.municipio("São Vicente do Seridó", m, Counter())[0] == "2515401"
    _descarta(c.municipio, "SERIDÓ", m, Counter(), motivo="municipio_nao_identificado")


def _v(emp=0, liq=0, pago=0, canc=0, rap_pago=0):
    return {"empenhado_centavos": emp, "liquidado_centavos": liq, "pago_centavos": pago,
            "rap_cancelado_centavos": canc, "rap_pago_centavos": rap_pago}


def test_estado_execucao():
    assert c.estado_execucao(_v()) == "sem_execucao"
    assert c.estado_execucao(_v(emp=100)) == "empenhada"
    assert c.estado_execucao(_v(emp=100, liq=50)) == "liquidada"
    assert c.estado_execucao(_v(emp=100, pago=40)) == "paga_em_parte"
    # pago em anos seguintes conta, e cancelado reduz o devido
    assert c.estado_execucao(_v(emp=100, pago=40, rap_pago=40, canc=20)) == "paga"


def test_execucao_escopo():
    linha = {"localidade": "CONDE - PB", "ano": 2020, "tipo_emenda": "t", "autor": "a", "funcao": "f",
             "subfuncao": "s", "acao": "x", **{f"{e}_centavos": 10 for e in c.ETAPAS}}
    outra = dict(linha, localidade="MÚLTIPLO")
    em = {"1": [linha, outra]}
    assert c.execucao("1", "CONDE - PB", em, Counter())["estado_execucao_escopo"] == "municipio"
    assert c.execucao("1", "CONDE - PB", em, Counter())["empenhado_centavos"] == 10
    r = c.execucao("1", None, em, Counter())
    assert r["estado_execucao_escopo"] == "emenda" and r["empenhado_centavos"] == 20
    _descarta(c.execucao, "2", None, em, Counter(), motivo="execucao_sem_linha_da_pb")


def test_chave_ignora_posicao_e_distingue_emenda():
    base = {"origem_objeto": "convenio", "codigo_emenda": "1", "municipio_codigo_ibge": "2504603",
            "numero_convenio": "842259", "plano_acao": None}
    a = c.chave({"campos": base})
    assert a == c.chave({"campos": dict(base)})
    assert a != c.chave({"campos": dict(base, codigo_emenda="2")})  # mesmo convênio, outra emenda


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
    print("ok")
