"""Escreve na saída padrão um ZIP pequeno no formato da CGU, com emendas fictícias da PB.

Usado no CI para que o teste de acessibilidade veja páginas com dados. Roda dentro da
imagem da API (precisa de rastro_ingestao):

    docker compose run --rm -T --entrypoint python carga - < implantacao/exemplo/zip_de_exemplo.py > exemplo.zip
"""

import csv
import io
import sys
import zipfile

from rastro_ingestao import fonte_cgu

BASE = {
    "Ano da Emenda": "2025",
    "Tipo de Emenda": "Emenda Individual - Transferências com Finalidade Definida",
    "Código do Autor da Emenda": "1234",
    "Nome do Autor da Emenda": "PARLAMENTAR DE EXEMPLO",
    "Localidade de aplicação do recurso": "JOÃO PESSOA - PB",
    "Código Município IBGE": "2507507",
    "Código UF IBGE": fonte_cgu.UF_IBGE_PB,
    "Código Função": "10",
    "Nome Função": "Saúde",
    "Código Subfunção": "301",
    "Nome Subfunção": "Atenção básica",
    "Código Ação": "2E89",
    "Nome Ação": "Ação de exemplo",
    "Código Plano Orçamentário": "0000",
    "Valor Empenhado": "100000,00",
    "Valor Liquidado": "0,00",
    "Valor Pago": "0,00",
    "Valor Restos A Pagar Inscritos": "0,00",
    "Valor Restos A Pagar Cancelados": "0,00",
    "Valor Restos A Pagar Pagos": "0,00",
}
EMENDAS = [
    {"Código da Emenda": "202599990001", "Valor Liquidado": "60000,00", "Valor Pago": "60000,00"},
    {"Código da Emenda": "202599990002", "Valor Liquidado": "100000,00",
     "Valor Pago": "100000,00", "Nome Função": "Educação", "Código Função": "12"},
    {"Código da Emenda": "202599990003"},
    {"Código da Emenda": "202599990004", "Localidade de aplicação do recurso": "PARAÍBA (UF)",
     "Código Município IBGE": "Sem informação"},
]
PAGAMENTOS = [
    {"Código da Emenda": "202599990001", "Ano/Mês": "202605", "Código do Favorecido":
     "00360305000104", "Favorecido": "CAIXA ECONOMICA FEDERAL", "Natureza Jurídica":
     "Empresa Pública", "Tipo Favorecido": "Pessoa Jurídica", "UF Favorecido": "DF",
     "Município Favorecido": "BRASÍLIA", "Valor Recebido": "60000,00"},
    {"Código da Emenda": "202599990002", "Ano/Mês": "202606", "Código do Favorecido":
     "***.000.000-**", "Favorecido": "PESSOA", "Natureza Jurídica": "Sem informação",
     "Tipo Favorecido": "Pessoa Fisica", "UF Favorecido": "PB",
     "Município Favorecido": "JOÃO PESSOA", "Valor Recebido": "100000,00"},
]


def _csv(nomes: tuple[str, ...], linhas: list[dict[str, str]]) -> bytes:
    texto = io.StringIO(newline="")
    escritor = csv.writer(texto, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    escritor.writerow(nomes)
    for linha in linhas:
        escritor.writerow([linha.get(nome, "Não se aplica") for nome in nomes])
    return texto.getvalue().encode("cp1252")


saida = io.BytesIO()
with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(
        zipfile.ZipInfo(fonte_cgu.CSV_EMENDAS, (2026, 12, 14, 6, 0, 0)),
        _csv(fonte_cgu.COLUNAS_EXIGIDAS, [{**BASE, **e} for e in EMENDAS]),
    )
    z.writestr(fonte_cgu.CSV_FAVORECIDOS, _csv(fonte_cgu.COLUNAS_FAVORECIDO, PAGAMENTOS))
sys.stdout.buffer.write(saida.getvalue())
