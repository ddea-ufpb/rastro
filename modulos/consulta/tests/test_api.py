"""As rotas de consulta sobre o duplo do contrato."""

from typing import TYPE_CHECKING, Any

import psycopg
from fastapi.testclient import TestClient

from rastro_consulta.api import reais

if TYPE_CHECKING:
    from conftest import Publicar


JP = "2507507"
MIL = 100_000  # R$ 1.000,00 em centavos


def emenda(n: int, **campos: Any) -> dict[str, Any]:
    return {"codigo": f"20251234{n:04d}", "empenhado_centavos": MIL, **campos}


def test_reais_sem_float() -> None:
    assert (reais(150), reais(-5), reais(None)) == ("1.50", "-0.05", "0.00")


def test_saude(cliente: TestClient) -> None:
    assert cliente.get("/api/v1/saude").json()["status"] == "ok"


def test_sem_dados_responde_503(cliente: TestClient) -> None:
    for url in (
        f"/api/v1/municipios/{JP}",
        "/api/v1/emendas/202512340001",
        "/api/v1/dados/versao-ativa",
        "/api/v1/emendas-sem-municipio",
    ):
        assert cliente.get(url).status_code == 503, url
    assert cliente.get("/api/v1/dados/verificacoes").json() == {"itens": []}


def test_busca_de_municipio(cliente: TestClient) -> None:
    nomes = [
        m["nome"] for m in cliente.get("/api/v1/municipios", params={"q": "RITA"}).json()["itens"]
    ]
    assert nomes == ["Santa Rita"]
    # quem começa com o texto vem antes de quem só contém
    ordem = cliente.get("/api/v1/municipios", params={"q": "jo"}).json()["itens"]
    assert ordem[0]["nome"] == "João Pessoa"
    assert len(cliente.get("/api/v1/municipios", params={"limite": 2}).json()["itens"]) == 2


def test_resumo_agrupa_areas_e_separa_sem_municipio(
    cliente: TestClient, publicar: "Publicar"
) -> None:
    areas = ["Saúde", "Educação", "Urbanismo", "Cultura", "Esporte", "Agricultura", "Turismo"]
    publicar(
        1,
        [
            *[
                emenda(i, funcao_nome=a, empenhado_centavos=MIL * (10 - i))
                for i, a in enumerate(areas)
            ],
            emenda(20, estado="paga", pago_centavos=MIL, ano=2024),
            emenda(30, abrangencia="estadual", municipio_codigo_ibge=None),
        ],
    )
    r = cliente.get(f"/api/v1/municipios/{JP}").json()
    assert [a["funcao"] for a in r["areas"]][-1] == "Outras áreas"
    assert r["areas"][-1]["quantidade"] == 2 and len(r["areas"]) == 6
    assert [a["funcao"] for a in r["funcoes_disponiveis"]] == sorted(areas)
    assert r["anos_disponiveis"] == [2025, 2024]
    assert r["destinadas"]["quantidade"] == 8 and r["sem_municipio_unico"] == 1
    assert r["manchete"].startswith("Desde 2024, 8 emendas")
    no_ano = cliente.get(f"/api/v1/municipios/{JP}", params={"ano": 2024}).json()
    assert no_ano["manchete"] == (
        "Em 2024, 1 emendas tiveram João Pessoa como destino: R$ 1.000,00 reservados,"
        " R$ 1.000,00 já pagos."
    )
    assert cliente.get("/api/v1/municipios/2599999").status_code == 404


def test_lista_pagina_e_volta_a_versao_ativa(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(1, [emenda(i) for i in range(60)])
    url = f"/api/v1/municipios/{JP}/emendas"
    p2 = cliente.get(url, params={"pagina": 2}).json()
    assert (p2["total"], len(p2["itens"]), p2["versao"]) == (60, 10, 1)
    assert cliente.get(url, params={"versao": 1}).json()["total"] == 60
    r = cliente.get(url, params={"versao": 7, "ano": 2025}, follow_redirects=False)
    assert (r.status_code, r.headers["location"]) == (303, f"http://testserver{url}?ano=2025")
    assert cliente.get(url, params={"funcao": "Cultura"}).json()["total"] == 0
    assert cliente.get("/api/v1/municipios/2599999/emendas").status_code == 404


def test_sem_municipio_unico(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(
        1,
        [
            emenda(1, abrangencia="estadual", municipio_codigo_ibge=None),
            emenda(2, abrangencia="multiplo", municipio_codigo_ibge=None),
            emenda(3),
        ],
    )
    assert cliente.get("/api/v1/emendas-sem-municipio").json()["total"] == 2
    so = cliente.get("/api/v1/emendas-sem-municipio", params={"abrangencia": "multiplo"})
    assert [e["id_emenda"] for e in so.json()["itens"]] == ["202512340002"]


def test_frase_resposta_por_situacao(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(
        1,
        [
            emenda(1, estado="cancelada", rap_cancelado_centavos=MIL),
            emenda(2, estado="cancelada", pago_centavos=50_000, rap_cancelado_centavos=MIL),
            emenda(3, estado="sem_execucao", empenhado_centavos=0),
            emenda(4),
            emenda(5, estado="paga_em_parte", pago_centavos=40_000, rap_pago_centavos=10_000),
            emenda(6, estado="paga", pago_centavos=MIL),
        ],
    )
    frases = {
        n: cliente.get(f"/api/v1/emendas/20251234000{n}").json()["resposta"] for n in range(1, 7)
    }
    assert frases == {
        1: "A reserva desta emenda foi cancelada. Nenhum valor foi pago.",
        2: "A reserva desta emenda foi cancelada depois de pagar R$ 500,00.",
        3: "Esta emenda não tinha dinheiro reservado nem pago até dez/2026.",
        4: "R$ 1.000,00 estão reservados para esta emenda, mas nada foi pago até dez/2026.",
        5: "R$ 500,00 desta emenda já foram pagos. A fonte não informa a quem.",
        6: "R$ 1.000,00 desta emenda já foram pagos. A fonte não informa a quem.",
    }


def pagar(banco: psycopg.Connection, n: int, mes: str, centavos: int, **campos: Any) -> None:
    linha = {
        "lote_id": 1,
        "codigo": f"20251234{n:04d}",
        "ano_mes": mes,
        "valor_centavos": centavos,
        **campos,
    }
    banco.execute(
        f"INSERT INTO ingestao.favorecido_por_lote ({', '.join(linha)})"
        f" VALUES ({', '.join(['%s'] * len(linha))})",
        list(linha.values()),
    )


def test_frase_com_favorecidos(
    cliente: TestClient, publicar: "Publicar", banco: psycopg.Connection
) -> None:
    publicar(
        1,
        [
            emenda(1, estado="paga_em_parte", pago_centavos=60_000),
            emenda(2, estado="paga", pago_centavos=MIL),
        ],
    )
    pagar(banco, 1, "2026-05-01", 40_000)
    pagar(banco, 1, "2026-06-01", 10_000)
    pagar(
        banco,
        1,
        "2026-06-01",
        10_000,
        favorecido_codigo="12345678000199",
        favorecido_nome="EMPRESA X LTDA",
        categoria="empresa",
    )
    pagar(
        banco,
        2,
        "2025-07-01",
        MIL,
        favorecido_codigo="00360305000104",
        favorecido_nome="CAIXA ECONOMICA FEDERAL",
        categoria="intermediario_financeiro",
    )
    banco.execute(
        "INSERT INTO ingestao.favorecido_nao_identificado_por_lote VALUES"
        " (1, '202512340001', 'pessoa_fisica', 3, 1800), (1, '202512340001', 'sem_identificacao',"
        " 1, 5)"
    )
    e = cliente.get("/api/v1/emendas/202512340001").json()
    assert e["resposta"] == (
        "R$ 600,00 desta emenda já foram pagos a FUNDO MUNICIPAL DE SAUDE e mais 1,"
        " entre mai/2026 e jun/2026. Faltam R$ 400,00."
    )
    assert [(f["nome"], f["valor_recebido"], f["pagamentos"]) for f in e["favorecidos"]] == [
        ("FUNDO MUNICIPAL DE SAUDE", "500.00", 2),
        ("EMPRESA X LTDA", "100.00", 1),
    ]
    assert e["favorecidos"][0]["primeiro_mes"] == "2026-05"
    assert e["nao_identificados"] == [
        {"categoria": "pessoa_fisica", "pagamentos": 3, "valor_recebido": "18.00"}
    ]
    banco_frase = cliente.get("/api/v1/emendas/202512340002").json()["resposta"]
    assert banco_frase == (
        "R$ 1.000,00 desta emenda já foram pagos a CAIXA ECONOMICA FEDERAL, banco que repassa"
        " o dinheiro, em jul/2025. O destino final não aparece nos dados."
    )
    r = cliente.get(f"/api/v1/municipios/{JP}").json()["principais_favorecidos"]
    assert [(p["nome"], p["categoria"], p["valor_recebido"]) for p in r] == [
        ("CAIXA ECONOMICA FEDERAL", "intermediario_financeiro", "1000.00"),
        ("FUNDO MUNICIPAL DE SAUDE", "prefeitura_ou_fundo_municipal", "500.00"),
        ("EMPRESA X LTDA", "empresa", "100.00"),
        ("Pessoas físicas", "pessoa_fisica", "18.00"),
    ]
    assert (
        cliente.get(f"/api/v1/municipios/{JP}", params={"ano": 2024}).json()[
            "principais_favorecidos"
        ]
        == []
    )


def test_detalhe(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(1, [emenda(1, estado="paga", pago_centavos=MIL, rap_cancelado_centavos=1)])
    e = cliente.get("/api/v1/emendas/202512340001").json()
    assert e["fase"] == {
        "estado": "paga",
        "traducao": "Tradução paga",
        "explicacao": "Explica paga",
        "termo_slug": "paga",
    }
    assert e["valores"]["valor_final"] == "999.99" and e["municipio_nome"] == "João Pessoa"
    assert e["origem"]["url_fonte"].endswith("?codigoEmenda=202512340001")
    assert e["aviso"].startswith("Pago quer dizer")
    assert cliente.get("/api/v1/emendas/202512349999").status_code == 404
    assert cliente.get("/api/v1/emendas/abc").status_code == 422
    achou = cliente.get("/api/v1/emendas", params={"codigo": "202512340001"}).json()
    assert len(achou["itens"]) == 1


def test_citacao(cliente: TestClient, publicar: "Publicar", monkeypatch: Any) -> None:
    monkeypatch.setenv("RASTRO_URL_PUBLICA", "https://rastro.exemplo/")
    publicar(
        1,
        [
            emenda(1, pago_centavos=30_000),
            {
                "codigo": "SI-2025-0123abcd",
                "codigo_oficial": False,
                "abrangencia": "estadual",
                "municipio_codigo_ibge": None,
                "autor_nome": None,
            },
        ],
    )
    c = cliente.get("/api/v1/emendas/202512340001/citacao").json()
    assert c["url_permanente"] == "https://rastro.exemplo/emendas/202512340001"
    assert c["texto"].startswith(
        "Emenda 202512340001 (2025), de FULANO, para JOÃO PESSOA - PB: R$ 1.000,00 reservados"
    )
    assert "Portal da Transparência de 11/12/2026" in c["texto"]
    si = cliente.get("/api/v1/emendas/SI-2025-0123abcd/citacao").json()
    assert "identificador SI-2025-0123abcd do Rastro" in si["texto"]
    assert "autor não informado na fonte, para a Paraíba (estado todo)" in si["texto"]
    assert si["url_fonte"].endswith("emendas-parlamentares/UNICO")


def test_origem_dos_dados(
    cliente: TestClient, publicar: "Publicar", banco: psycopg.Connection
) -> None:
    publicar(1, [emenda(1)])
    sem = cliente.get("/api/v1/dados/versao-ativa").json()
    assert sem["ultima_verificacao"] is None and sem["emendas"] == 1
    banco.execute("INSERT INTO ingestao.verificacao (resultado, lote_id) VALUES ('nova_versao', 1)")
    banco.execute("INSERT INTO ingestao.verificacao (resultado) VALUES ('sem_mudanca')")
    v = cliente.get("/api/v1/dados/versao-ativa").json()
    assert v["ultimo_resultado"] == "sem_mudanca"
    itens = cliente.get("/api/v1/dados/verificacoes", params={"limite": 1}).json()["itens"]
    assert [i["resultado"] for i in itens] == ["sem_mudanca"]


def test_textos_sem_expressao_proibida() -> None:
    """N-04 / REQ-15: os textos fixos da API não falam do que foi feito com o dinheiro."""
    import re
    import unicodedata

    from rastro_consulta import api

    proibidas = r"\b(obra|entreg|conclu|pront|executad|inaugur|servico prestado|desvi|atrasad)"
    for texto in (api.AVISO_PAGO,):
        plano = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
        assert re.search(proibidas, plano) is None, texto
