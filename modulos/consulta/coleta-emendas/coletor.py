"""Trabalho 2, Etapa 1 (Sarah) — coletor das emendas destinadas a municípios da PB.

Cada item do corpus é um OBJETO declarado para uma emenda num município da PB:
  - o objeto de um convênio (EmendasParlamentares_Convenios.csv), ou
  - o detalhamento do objeto de um plano de ação de transferência especial, a emenda "Pix"
    (EmendasParlamentares_PlanodeTrabalhoTransferenciasEspeciais.csv),
junto com o valor e o estado de execução da emenda (EmendasParlamentares.csv).
O texto do objeto é o que a Etapa 2 vai classificar.

    python3 coletor.py            # usa o bruto mais recente em bruto/ (não acessa a rede)
    python3 coletor.py --baixar   # baixa de novo da CGU e do IBGE, grava um bruto novo e processa

As cinco funções do esqueleto do tutorial: obter, extrair, normalizar, chave, gravar.
Cada regra do REGRAS.md aparece no código com o seu número (R01…).
Só biblioteca padrão.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import time
import unicodedata
import urllib.request
import zipfile
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BRUTO = AQUI / "bruto"
CACHE = AQUI / "cache"  # zip inteiro (47 MB), fora do git; na máquina da Sarah é symlink para /dados/rastro/cache

URL_ZIP = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"
URL_IBGE = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/25/municipios"
LICENCA_CGU = ("Dados abertos do Portal da Transparência (CGU), publicados por obrigação legal (LAI, "
               "Lei 12.527/2011); acesso sem cadastro; citar a fonte — "
               "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares")
LICENCA_IBGE = "API de localidades do IBGE, pública, sem chave"
INTERVALO_S = 2  # sem limite documentado: 2 s entre as duas requisições (CGU, depois IBGE)

# arquivo dentro do zip -> prefixo do bruto filtrado para a PB
ARQUIVOS = {
    "EmendasParlamentares.csv": "emendas-pb",
    "EmendasParlamentares_Convenios.csv": "convenios-pb",
    "EmendasParlamentares_PlanodeTrabalhoTransferenciasEspeciais.csv": "planos-te-pb",
}
ETAPAS = ["empenhado", "liquidado", "pago", "rap_inscrito", "rap_cancelado", "rap_pago"]
COLUNAS_VALOR = {
    "empenhado": "Valor Empenhado", "liquidado": "Valor Liquidado", "pago": "Valor Pago",
    "rap_inscrito": "Valor Restos A Pagar Inscritos", "rap_cancelado": "Valor Restos A Pagar Cancelados",
    "rap_pago": "Valor Restos A Pagar Pagos",
}
SEM_INFO = {"", "Sem informação", "S/I"}
# texto fixo que a fonte põe no lugar do objeto quando o plano tem vários; não descreve nada (R04b)
TEXTO_PADRAO_TRANSFEREGOV = ("Esse Plano de Trabalho possui mais de um executor e objeto. "
                             "Consulte o Transferegov.br para acessar mais informações.")


class Descarte(Exception):
    def __init__(self, motivo: str, detalhe: str = ""):
        super().__init__(motivo)
        self.motivo, self.detalhe = motivo, detalhe


# ───────────────────────── 1. OBTER ─────────────────────────

def _e_da_pb(prefixo: str, campos: list[str], cab: list[str]) -> bool:
    r = dict(zip(cab, campos))
    if prefixo == "emendas-pb":
        return r["UF"] == "PARAÍBA"
    if prefixo == "convenios-pb":  # município da PB ou "PARAÍBA (UF)"; a regra R07 decide depois
        return r["Localidade do gasto"].endswith("- PB") or r["Localidade do gasto"] == "PARAÍBA (UF)"
    return r["UF do Beneficiário"] == "PB"


def obter(baixar: bool) -> dict:
    """Devolve o manifesto do bruto a usar. Com --baixar, baixa o zip e a lista do IBGE e grava em
    bruto/ as linhas da PB *byte a byte como vieram* (sem reescrever o CSV), com a data no nome."""
    if not baixar:
        manifestos = sorted(BRUTO.glob("manifesto-*.json"))
        if not manifestos:
            sys.exit("bruto/ vazio: rode com --baixar")
        return json.loads(manifestos[-1].read_text(encoding="utf-8"))

    hoje = date.today().isoformat()
    CACHE.mkdir(exist_ok=True)
    BRUTO.mkdir(exist_ok=True)
    zip_path = CACHE / f"EmendasParlamentares-{hoje}.zip"
    with urllib.request.urlopen(URL_ZIP, timeout=300) as resp:
        cabecalhos = {k: resp.headers.get(k) for k in ("ETag", "Last-Modified", "Content-Length")}
        url_final = resp.geturl()
        zip_path.write_bytes(resp.read())
    time.sleep(INTERVALO_S)
    with urllib.request.urlopen(URL_IBGE, timeout=60) as resp:
        (BRUTO / f"municipios-pb-ibge-{hoje}.json").write_bytes(resp.read())

    arquivos = {}
    with zipfile.ZipFile(zip_path) as z:
        for nome, prefixo in ARQUIVOS.items():
            destino = BRUTO / f"{prefixo}-{hoje}.csv"
            lidas = gravadas = 0
            with z.open(nome) as entrada, destino.open("wb") as saida:
                linhas = iter(entrada)
                cab_bytes = next(linhas)
                cab = next(csv.reader([cab_bytes.decode("cp1252")], delimiter=";"))
                saida.write(cab_bytes)
                for linha in linhas:
                    lidas += 1
                    campos = next(csv.reader([linha.decode("cp1252")], delimiter=";"))
                    # nenhum campo da fonte tem quebra de linha; se um dia tiver, a linha vem cortada e paramos
                    if len(campos) != len(cab):
                        sys.exit(f"{nome}: linha {lidas + 1} com {len(campos)} colunas (esperado {len(cab)})")
                    if _e_da_pb(prefixo, campos, cab):
                        saida.write(linha)
                        gravadas += 1
            arquivos[prefixo] = {"arquivo": destino.name, "origem_no_zip": nome,
                                 "linhas_no_zip": lidas, "linhas_da_pb": gravadas}

    manifesto = {
        "coletado_em": hoje,
        "baixado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "url": URL_ZIP, "url_final": url_final, "cabecalhos": cabecalhos,
        "zip_sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
        "licenca": LICENCA_CGU,
        "url_municipios": URL_IBGE, "licenca_municipios": LICENCA_IBGE,
        "municipios": f"municipios-pb-ibge-{hoje}.json",
        "intervalo_entre_requisicoes_s": INTERVALO_S,
        "arquivos": arquivos,
    }
    (BRUTO / f"manifesto-{hoje}.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifesto


# ───────────────────────── 2. EXTRAIR ─────────────────────────

def extrair(arquivo: str):
    """CSV do bruto (cp1252, ';') -> (número da linha no arquivo, registro). Parser csv, sem regex."""
    with (BRUTO / arquivo).open(encoding="cp1252", newline="") as f:  # R01
        for i, r in enumerate(csv.DictReader(f, delimiter=";"), start=2):
            yield i, r


# ───────────────────────── 3. NORMALIZAR ─────────────────────────

def texto(s: str) -> str:
    """R02: espaços colapsados, sem quebra de linha, sem espaço nas pontas."""
    return " ".join(s.split())


def sem_acento(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().strip()


def centavos(s: str, campo: str) -> int:
    """R05: '250000,00' -> 25000000. Formato fixo da fonte: vírgula decimal, sem milhar."""
    s = s.strip()
    if not re.fullmatch(r"-?\d+,\d{2}", s):
        raise Descarte("valor_invalido", f"{campo}={s!r}")
    return int(s.replace(",", ""))


def data_iso(s: str) -> str:
    """R06: 'dd/mm/aaaa' -> 'aaaa-mm-dd'."""
    return datetime.strptime(s.strip(), "%d/%m/%Y").date().isoformat()


def estado_execucao(v: dict) -> str:
    """R11, a mesma regra do contrato do grupo (CONTRATOS.md §4 e coletor do núcleo):
    etapa mais avançada e, havendo pagamento, se ele alcança o devido."""
    pagamento = v["pago_centavos"] + v["rap_pago_centavos"]
    devido = v["empenhado_centavos"] - v["rap_cancelado_centavos"]
    if pagamento > 0:
        return "paga" if pagamento >= devido else "paga_em_parte"
    if v["liquidado_centavos"] > 0:
        return "liquidada"
    if v["empenhado_centavos"] > 0:
        return "empenhada"
    return "sem_execucao"


def indexar_emendas(arquivo: str, contagem: Counter) -> dict:
    """Linhas da PB do EmendasParlamentares.csv agrupadas por código da emenda."""
    emendas: dict[str, list[dict]] = {}
    for _, r in extrair(arquivo):
        cod = r["Código da Emenda"]
        if cod in SEM_INFO:
            continue  # sem código não dá para ligar a convênio nem a plano
        valores = {f"{e}_centavos": centavos(r[COLUNAS_VALOR[e]], e) for e in ETAPAS}
        emendas.setdefault(cod, []).append({
            "localidade": r["Localidade de aplicação do recurso"],
            "ano": int(r["Ano da Emenda"]), "tipo_emenda": texto(r["Tipo de Emenda"]),
            "autor": texto(r["Nome do Autor da Emenda"]),
            "funcao": texto(r["Nome Função"]), "subfuncao": texto(r["Nome Subfunção"]),
            "acao": texto(r["Nome Ação"]), **valores,
        })
    return emendas


def execucao(cod: str, localidade: str | None, emendas: dict, contagem: Counter) -> dict:
    """R11/R12: valores e estado da emenda. Usa só as linhas do município quando a fonte as separa;
    senão (transferência especial vem como 'MÚLTIPLO') usa a emenda inteira e diz isso no escopo."""
    linhas = emendas.get(cod)
    if not linhas:
        raise Descarte("execucao_sem_linha_da_pb", f"codigo_emenda={cod}")
    do_municipio = [l for l in linhas if localidade and l["localidade"] == localidade]
    escopo = "municipio" if do_municipio else "emenda"
    contagem[f"R12_escopo_{escopo}"] += 1
    usar = do_municipio or linhas
    v = {f"{e}_centavos": sum(l[f"{e}_centavos"] for l in usar) for e in ETAPAS}
    base = usar[0]
    return {"ano": base["ano"], "tipo_emenda": base["tipo_emenda"], "autor": base["autor"],
            "funcao_oficial": base["funcao"], "subfuncao_oficial": base["subfuncao"],
            "acao_orcamentaria": base["acao"], **v,
            "estado_execucao": estado_execucao(v), "estado_execucao_escopo": escopo}


def objeto(s: str, contagem: Counter) -> str:
    t = texto(s)
    if t != s:
        contagem["R02"] += 1
    if t in SEM_INFO:  # R03
        raise Descarte("objeto_ausente", repr(s))
    if sum(c.isalpha() for c in t) < 3:  # R04
        raise Descarte("objeto_sem_texto", repr(t))
    if t == TEXTO_PADRAO_TRANSFEREGOV:  # R04b
        raise Descarte("objeto_remete_ao_transferegov", t)
    return t


def municipio(nome: str, municipios: dict, contagem: Counter) -> tuple[str, str]:
    """R08: nome do beneficiário/localidade -> (código IBGE, nome oficial) pela lista do IBGE."""
    k = sem_acento(nome)
    for prefixo in ("MUNICIPIO DE ", "MUNICIPIO DO ", "MUNICIPIO DA "):
        if k.startswith(prefixo):
            k = k.removeprefix(prefixo)
            contagem["R08_prefixo"] += 1
    if k not in municipios:
        raise Descarte("municipio_nao_identificado", nome)
    return municipios[k]


def normalizar_convenio(r: dict, emendas: dict, municipios: dict, contagem: Counter) -> dict:
    loc = r["Localidade do gasto"]
    if loc == "PARAÍBA (UF)":  # R07
        raise Descarte("destino_estadual", loc)
    cod = r["Código da Emenda"]
    if cod in SEM_INFO:  # R09
        raise Descarte("codigo_emenda_ausente", r["Número Convênio"])
    ibge, nome = municipio(loc.removesuffix(" - PB"), municipios, contagem)
    texto_objeto = objeto(r["Objeto Convênio"], contagem)
    return {
        "texto": texto_objeto,
        "campos": {
            "origem_objeto": "convenio", "codigo_emenda": cod,
            "municipio_codigo_ibge": ibge, "municipio": nome,
            "beneficiario": texto(r["Convenente"]),
            "numero_convenio": r["Número Convênio"].strip(), "plano_acao": None,
            "situacao_plano": None,
            "data_publicacao": data_iso(r["Data Publicação Convênio"]),
            "valor_objeto_centavos": centavos(r["Valor Convênio"], "Valor Convênio"),
            **execucao(cod, loc, emendas, contagem),
        },
    }


def normalizar_plano_te(r: dict, emendas: dict, municipios: dict, contagem: Counter) -> dict:
    benef = texto(r["Beneficiário"])
    if sem_acento(benef).startswith("ESTADO DA"):  # R07
        raise Descarte("destino_estadual", benef)
    cod = r["Emenda Parlamentar"]
    ibge, nome = municipio(benef, municipios, contagem)
    texto_objeto = objeto(r["Detalhamento do Objeto"], contagem)
    return {
        "texto": texto_objeto,
        "campos": {
            "origem_objeto": "plano_acao_te", "codigo_emenda": cod,
            "municipio_codigo_ibge": ibge, "municipio": nome,
            "beneficiario": benef,
            "numero_convenio": None, "plano_acao": r["Plano de Ação"].strip(),
            "situacao_plano": r["Situação do Plano de Ação"].strip(),
            "data_publicacao": None,
            "valor_objeto_centavos": centavos(r["Valor"], "Valor"),
            **execucao(cod, None, emendas, contagem),
        },
    }


def normalizar(origem: str, r: dict, emendas: dict, municipios: dict, contagem: Counter) -> dict:
    """registro -> item | Descarte(motivo)."""
    if origem == "convenios-pb":
        return normalizar_convenio(r, emendas, municipios, contagem)
    return normalizar_plano_te(r, emendas, municipios, contagem)


# ───────────────────────── 4. DEDUPLICAR ─────────────────────────

def chave(item: dict) -> str:
    """R10: hash dos campos que identificam o objeto — não a posição no arquivo. O mesmo convênio
    pode ser pago por várias emendas, por isso o código da emenda entra na chave."""
    c = item["campos"]
    ident = "|".join([c["origem_objeto"], c["codigo_emenda"], c["municipio_codigo_ibge"],
                      c["numero_convenio"] or c["plano_acao"]])
    return hashlib.sha256(ident.encode()).hexdigest()


# ───────────────────────── 5. GRAVAR ─────────────────────────

def gravar(caminho: Path, linhas: list[dict]) -> None:
    """Uma linha JSON por item. Reescreve o arquivo inteiro a partir do bruto (via arquivo temporário),
    então rodar duas vezes dá o mesmo arquivo e não duplica nada."""
    tmp = caminho.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False, sort_keys=False) + "\n")
    tmp.replace(caminho)


# ───────────────────────── principal ─────────────────────────

def processar(manifesto: dict) -> tuple[list[dict], list[dict], Counter]:
    contagem: Counter = Counter()
    municipios = {sem_acento(m["nome"]): (str(m["id"]), m["nome"])
                  for m in json.loads((BRUTO / manifesto["municipios"]).read_text(encoding="utf-8"))}
    arqs = manifesto["arquivos"]
    emendas = indexar_emendas(arqs["emendas-pb"]["arquivo"], contagem)
    corpus, descartes, vistos = [], [], {}
    for origem in ("convenios-pb", "planos-te-pb"):
        arquivo = arqs[origem]["arquivo"]
        for linha, r in extrair(arquivo):
            contagem[f"lidas_{origem}"] += 1
            fonte = f"{arquivo}:{linha}"
            try:
                item = normalizar(origem, r, emendas, municipios, contagem)
                k = chave(item)
                if k in vistos:  # R10
                    raise Descarte("duplicado", f"mesma chave que {vistos[k]}")
                vistos[k] = fonte
            except Descarte as d:
                contagem[f"descarte_{d.motivo}"] += 1
                descartes.append({"fonte": fonte, "motivo": d.motivo, "detalhe": d.detalhe,
                                  "coletado_em": manifesto["coletado_em"]})
                continue
            corpus.append({"id": f"rastro-sarah-{k[:12]}", "texto": item["texto"], "campos": item["campos"],
                           "fonte": f"cgu-emendas/{fonte}", "coletado_em": manifesto["coletado_em"], "chave": k})
    return corpus, descartes, contagem


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--baixar", action="store_true", help="baixa de novo da CGU e do IBGE")
    args = p.parse_args()
    manifesto = obter(args.baixar)
    corpus, descartes, contagem = processar(manifesto)
    gravar(AQUI / "corpus.jsonl", corpus)
    gravar(AQUI / "descartes.jsonl", descartes)
    print(f"bruto de {manifesto['coletado_em']}: {len(corpus)} itens no corpus, {len(descartes)} descartes")
    for k, v in sorted(contagem.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
