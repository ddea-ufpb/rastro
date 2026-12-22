"""Testes do laço com um modelo falso (não chama o Ollama). python3 -m pytest test_agente.py ou python3 test_agente.py"""

import json

import agente as ag

ITEM = {"id": "x1", "texto": "Reforma de Ginásio Poliesportivo",
        "campos": {"codigo_emenda": "202412700001", "origem_objeto": "plano_acao_te", "funcao_oficial": "Encargos especiais",
                   "subfuncao_oficial": "Transferências", "acao_orcamentaria": "TRANSFERENCIAS ESPECIAIS"}}


def _ferr():
    return ag.Ferramentas(ag.carregar_referencia("boa"), {ITEM["id"]: ITEM})


def _tc(nome, args):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": nome, "arguments": args}}]}


def _roteiro(*respostas):
    fila = list(respostas)
    historicos = []

    def chamar(h, t):
        historicos.append(list(h))
        return fila.pop(0)
    return chamar, historicos


def _rodar(chamar, max_passos=6):
    f = _ferr()
    tools = ag.contrato("boa", [c["categoria"] for c in f.referencia["categorias"]])
    return ag.processar_item(ITEM, f, tools, "boa", chamar, max_passos), f


def test_caminho_feliz_consulta_e_registra():
    chamar, hs = _roteiro(_tc("consultar_categorias", {}),
                          _tc("registrar", {"categoria": "esporte_cultura_lazer", "confianca": "alta"}))
    r, f = _rodar(chamar)
    assert r["status"] == "resolvido" and r["categoria"] == "esporte_cultura_lazer" and r["passos"] == 2
    assert hs[1][-1]["role"] == "tool" and "regras_de_desempate" in hs[1][-1]["content"]
    assert f.ja_classificados == [{"texto": ITEM["texto"], "categoria": "esporte_cultura_lazer"}]


def test_argumentos_normalizados_texto_json_acento_e_caixa():
    chamar, _ = _roteiro(_tc("registrar", json.dumps({"categoria": "Saúde", "confianca": "ALTA"})))
    r, _ = _rodar(chamar)
    assert r["categoria"] == "saude" and r["confianca"] == "alta"


def test_categoria_invalida_volta_como_erro_e_o_modelo_corrige():
    chamar, hs = _roteiro(_tc("registrar", {"categoria": "esportes", "confianca": "alta"}),
                          _tc("registrar", {"categoria": "esporte_cultura_lazer", "confianca": "media"}))
    r, _ = _rodar(chamar)
    assert r["status"] == "resolvido" and r["passos"] == 2
    assert "inválida" in hs[1][-1]["content"]


def test_ferramenta_fora_da_lista_branca_nao_executa():
    chamar, hs = _roteiro(_tc("os_system", {"cmd": "rm -rf /"}),
                          _tc("registrar", {"categoria": "outra", "confianca": "baixa"}))
    r, _ = _rodar(chamar)
    assert "não existe" in hs[1][-1]["content"] and r["status"] == "resolvido"


def test_texto_sem_tool_call_recebe_aviso():
    chamar, hs = _roteiro({"role": "assistant", "content": "acho que é esporte"},
                          {"role": "assistant", "content": ""},
                          _tc("registrar", {"categoria": "esporte_cultura_lazer", "confianca": "alta"}))
    r, _ = _rodar(chamar)
    assert "texto não vale" in hs[1][-1]["content"] and "vazia" in hs[2][-1]["content"]
    assert r["chamadas"] == ["(texto)", "(texto)", "registrar"]


def test_teto_preserva_item_como_nao_resolvido():
    chamar, _ = _roteiro(*[_tc("consultar_categorias", {})] * 3)
    r, _ = _rodar(chamar, max_passos=3)
    assert r["status"] == "nao_resolvido" and r["categoria"] == "" and "teto de 3" in r["motivo"]


def test_confianca_fora_do_enum_vira_vazia():
    assert ag.normalizar_args("registrar", {"categoria": "saude", "confianca": "certeza"}, ["saude"])["confianca"] == ""


def test_funcao_oficial_e_semelhante():
    f = _ferr()
    assert f.consultar_funcao_oficial("202412700001")["funcao_oficial"] == "Encargos especiais"
    assert "erro" in f.consultar_funcao_oficial("999999999999")
    f.ja_classificados.append({"texto": "Construção de ginásio", "categoria": "esporte_cultura_lazer"})
    assert f.buscar_semelhante("Reforma do ginásio")["semelhantes"][0]["categoria"] == "esporte_cultura_lazer"


def test_descriptions_boa_dizem_quando_usar():
    boa = {t["function"]["name"]: t["function"]["description"] for t in ag.contrato("boa", ["saude"])}
    pobre = {t["function"]["name"]: t["function"]["description"] for t in ag.contrato("pobre", ["saude"])}
    assert all(len(boa[k]) > len(pobre[k]) for k in boa)
    assert "PRIMEIRO" in boa["consultar_categorias"] and "ENCERRA" in boa["registrar"]


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
    print("ok")
