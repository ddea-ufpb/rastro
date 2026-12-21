"""A API sobre dados reais do banco, com o papel restrito da API."""

from fastapi.testclient import TestClient

JP = "2507507"


def test_saude_nao_toca_no_banco() -> None:
    from rastro_app.main import app

    with TestClient(app) as c:  # sem pool
        assert c.get("/api/v1/saude").json()["status"] == "ok"
        assert c.get("/health").json() == {"status": "ok"}


def test_busca_de_municipio_sem_acento(cliente: TestClient) -> None:
    itens = cliente.get("/api/v1/municipios", params={"q": "joao pes"}).json()["itens"]
    assert itens[0] == {"codigo_ibge": JP, "nome": "João Pessoa", "uf": "PB"}
    assert len(cliente.get("/api/v1/municipios").json()["itens"]) == 223
    assert cliente.get("/api/v1/municipios", params={"q": "xx-nada"}).json()["itens"] == []


def test_resumo_do_municipio(cliente: TestClient) -> None:
    r = cliente.get(f"/api/v1/municipios/{JP}").json()
    assert r["destinadas"] == {
        "quantidade": 3,
        "valor_final": "3000.00",
        "valor_pago_total": "1300.00",
    }
    assert {e["estado"]: e["quantidade"] for e in r["por_estado"]} == {
        "paga": 1,
        "paga_em_parte": 1,
        "empenhada": 1,
    }
    assert r["sem_municipio_unico"] == 2
    assert r["manchete"].startswith("Desde 2025, 3 emendas tiveram João Pessoa como destino")
    assert r["areas"] == [{"funcao": "Saúde", "quantidade": 3, "valor_final": "3000.00"}]
    assert [p["nome"] for p in r["principais_favorecidos"]] == [
        "FUNDO MUNICIPAL DE SAUDE DE JOAO PESSOA",
        "Pessoas físicas",
    ]
    sem = cliente.get(f"/api/v1/municipios/{JP}", params={"ano": 2014}).json()
    assert sem["destinadas"]["quantidade"] == 0
    assert (
        sem["manchete"] == "Nenhuma emenda federal registrada com João Pessoa como destino em 2014."
    )
    assert cliente.get("/api/v1/municipios/2599999").status_code == 404
    assert cliente.get("/api/v1/municipios/3550308").status_code == 422


def test_lista_filtros_e_versao(cliente: TestClient) -> None:
    url = f"/api/v1/municipios/{JP}/emendas"
    pagina = cliente.get(url).json()
    assert (pagina["total"], pagina["versao"]) == (3, 2)
    pagas = cliente.get(url, params={"estado": "paga"}).json()["itens"]
    assert [e["id_emenda"] for e in pagas] == ["202512340001"]
    antiga = cliente.get(url, params={"versao": 1}).json()
    assert {e["id_emenda"] for e in antiga["itens"]} == {
        "202512340001",
        "202512340002",
        "202512340003",
    }
    sumiu = cliente.get(url, params={"versao": 999, "estado": "paga"}, follow_redirects=False)
    assert sumiu.status_code == 303
    assert sumiu.headers["location"].endswith("emendas?estado=paga")


def test_sem_municipio_unico(cliente: TestClient) -> None:
    r = cliente.get("/api/v1/emendas-sem-municipio").json()
    assert {e["abrangencia"] for e in r["itens"]} == {"estadual", "multiplo"}
    so = cliente.get("/api/v1/emendas-sem-municipio", params={"abrangencia": "estadual"}).json()
    assert so["total"] == 1


def test_detalhe_e_citacao(cliente: TestClient) -> None:
    e = cliente.get("/api/v1/emendas/202512340002").json()
    assert e["estado"] == "paga_em_parte"
    assert e["fase"]["termo_slug"] == "paga-em-parte"
    assert e["resposta"] == (
        "R$ 300,00 desta emenda já foram pagos a FUNDO MUNICIPAL DE SAUDE DE JOAO PESSOA,"
        " em mai/2026. Faltam R$ 700,00."
    )
    assert [f["valor_recebido"] for f in e["favorecidos"]] == ["300.00"]
    assert e["nao_identificados"] == [
        {"categoria": "pessoa_fisica", "pagamentos": 1, "valor_recebido": "50.00"}
    ]
    assert e["origem"]["url_fonte"].endswith("codigoEmenda=202512340002")
    assert e["origem"]["lote"] == 2 and e["municipio_nome"] == "João Pessoa"
    reservada = cliente.get("/api/v1/emendas/202512340006").json()["resposta"]
    assert reservada.startswith("R$ 1.000,00 estão reservados") and "dez/2026" in reservada
    c = cliente.get("/api/v1/emendas/202512340002/citacao").json()
    assert "R$ 300,00 pagos" in c["texto"] and c["url_permanente"] in c["texto"]
    assert cliente.get("/api/v1/emendas/202512340003").status_code == 404  # sumiu no lote 2
    assert cliente.get("/api/v1/emendas", params={"codigo": "202512340001"}).json()["itens"]


def test_termos_e_mudancas(cliente: TestClient) -> None:
    t = cliente.get("/api/v1/termos").json()
    assert t["versao"] == 1 and len(t["itens"]) == 10
    assert cliente.get("/api/v1/termos/liquidada").json()["fonte_url"].startswith("https://")
    assert cliente.get("/api/v1/termos/nao-existe").status_code == 404
    m = cliente.get("/api/v1/mudancas", params={"municipio": JP}).json()
    assert (m["lote_id"], m["lote_anterior_id"]) == (2, 1)
    assert {(i["id_emenda"], i["tipo"], i["campo"]) for i in m["itens"]} == {
        ("202512340001", "estado", "estado"),
        ("202512340001", "valor", "pago"),
        ("202512340001", "valor", "liquidado"),
        ("202512340003", "removida", "emenda"),
        ("202512340006", "nova", "emenda"),
    }
    assert cliente.get("/api/v1/mudancas", params={"lote": 99}).status_code == 404


def test_origem_dos_dados(cliente: TestClient) -> None:
    v = cliente.get("/api/v1/dados/versao-ativa").json()
    assert (v["lote"], v["emendas"], v["data_referencia"]) == (2, 6, "2026-12-11")
    assert cliente.get("/api/v1/dados/verificacoes").json() == {"itens": []}


def test_assinatura_ciclo(cliente: TestClient) -> None:
    criada = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": JP})
    assert criada.status_code == 201
    chave = {"Chave-Assinatura": criada.json()["chave"]}
    painel = cliente.get("/api/v1/assinaturas/avisos", headers=chave).json()
    assert painel["avisos"] == []  # nada mudou depois de assinar
    assert cliente.delete("/api/v1/assinaturas", headers=chave).status_code == 204
    assert cliente.get("/api/v1/assinaturas/avisos", headers=chave).status_code == 404
    assert cliente.delete("/api/v1/assinaturas", headers=chave).status_code == 404
    fora = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": "3550308"})
    assert fora.status_code == 422
    inexistente = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": "2599999"})
    assert inexistente.status_code == 404
