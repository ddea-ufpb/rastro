"""Leitor do ZIP de emendas da CGU: valida o formato, filtra a PB e normaliza.

Não usa banco nem rede. Formato da fonte: `fonte-portal.md` nas especificações.

As colunas são lidas pelo nome. A CGU inseriu uma coluna no meio do arquivo em
novembro de 2026; ler por posição trocaria os valores em silêncio.
"""

import csv
import hashlib
import io
import re
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from typing import BinaryIO

CSV_EMENDAS = "EmendasParlamentares.csv"
UF_IBGE_PB = "2500000"
TAMANHO_MAXIMO = 500 * 1024 * 1024

# Na ordem do arquivo e das colunas *_centavos de ingestao.emenda.
COLUNAS_DE_VALOR = (
    "Valor Empenhado",
    "Valor Liquidado",
    "Valor Pago",
    "Valor Restos A Pagar Inscritos",
    "Valor Restos A Pagar Cancelados",
    "Valor Restos A Pagar Pagos",
)

COLUNAS_EXIGIDAS = (
    "Código da Emenda",
    "Ano da Emenda",
    "Tipo de Emenda",
    "Código do Autor da Emenda",
    "Nome do Autor da Emenda",
    "Localidade de aplicação do recurso",
    "Código Município IBGE",
    "Código UF IBGE",
    "Código Função",
    "Nome Função",
    "Código Subfunção",
    "Nome Subfunção",
    "Código Ação",
    "Nome Ação",
    "Código Plano Orçamentário",
    *COLUNAS_DE_VALOR,
)

# Tipo na fonte -> (tipo_emenda, autor_tipo)
TIPOS = {
    "Emenda Individual - Transferências com Finalidade Definida": (
        "individual_finalidade_definida",
        "individual",
    ),
    "Emenda Individual - Transferências Especiais": (
        "individual_transferencia_especial",
        "individual",
    ),
    "Emenda de Relator": ("relator", "relator"),
    "Emenda de Bancada": ("bancada", "bancada"),
    "Emenda de Comissão": ("comissao", "comissao"),
}

ABRANGENCIA_SEM_MUNICIPIO = {"PARAÍBA (UF)": "estadual", "MÚLTIPLO": "multiplo"}

SEM_INFORMACAO = frozenset({"Sem informação", "S/I"})
AUTOR_RELATOR_GERAL = "-99"

_VALOR = re.compile(r"(-?)([0-9]{1,15}),([0-9]{2})")
_CODIGO = re.compile(r"[0-9]{12}")
_ANO = re.compile(r"[0-9]{4}")
_MUNICIPIO_PB = re.compile(r"25[0-9]{5}")


class FormatoInesperado(Exception):
    """O arquivo não segue o formato conhecido da fonte: nada dele pode ser usado."""


@dataclass(frozen=True, slots=True)
class Emenda:
    """Uma linha do recorte. Os campos têm os nomes das colunas de ingestao.emenda."""

    linha: int
    codigo: str
    codigo_oficial: bool
    ano: int
    tipo_emenda: str
    autor_tipo: str
    autor_codigo: str | None
    autor_nome: str | None
    abrangencia: str
    municipio_codigo_ibge: str | None
    localidade: str
    funcao_codigo: str
    funcao_nome: str
    subfuncao_codigo: str
    subfuncao_nome: str
    acao_codigo: str
    acao_nome: str
    empenhado_centavos: int
    liquidado_centavos: int
    pago_centavos: int
    rap_inscrito_centavos: int
    rap_cancelado_centavos: int
    rap_pago_centavos: int


@dataclass(frozen=True, slots=True)
class Descartada:
    """Linha do recorte que não virou emenda, e por quê."""

    linha: int
    motivo: str
    codigo: str | None
    municipio_codigo_ibge: str | None
    empenhado_centavos: int | None


@dataclass(frozen=True, slots=True)
class Leitura:
    linhas_lidas: int
    emendas: list[Emenda]
    descartadas: list[Descartada]

    @property
    def linhas_recorte(self) -> int:
        return len(self.emendas) + len(self.descartadas)


def chave_sem_codigo(linha: dict[str, str]) -> str:
    """Chave `SI-<ano>-<8 hex>` de uma linha sem código de emenda (REQ-57).

    É contrato: o núcleo compara lotes por esta chave. Mudar os campos, a ordem, o
    separador ou a codificação faz toda emenda sem código parecer removida e recriada.
    """
    campos = (
        "Ano da Emenda",
        "Tipo de Emenda",
        "Localidade de aplicação do recurso",
        "Código Função",
        "Código Ação",
        "Código Plano Orçamentário",
    )
    texto = "|".join(linha[c] for c in campos)
    return f"SI-{linha['Ano da Emenda']}-{hashlib.sha256(texto.encode()).hexdigest()[:8]}"


def data_interna(arquivo: BinaryIO) -> date | None:
    """Data do CSV registrada no ZIP, ou None se não der para ler."""
    try:
        with zipfile.ZipFile(arquivo) as z:
            return date(*z.getinfo(CSV_EMENDAS).date_time[:3])
    except (zipfile.BadZipFile, KeyError, ValueError):
        return None


def ler_emendas(arquivo: BinaryIO) -> Leitura:
    """Lê o recorte da PB. Levanta FormatoInesperado se o arquivo não servir."""
    emendas: list[Emenda] = []
    descartadas: list[Descartada] = []
    linha_do_codigo: dict[str, int] = {}
    lidas = 0
    try:
        for numero, linha in _linhas(arquivo):
            lidas += 1
            if linha["Código UF IBGE"] != UF_IBGE_PB:
                continue
            item = _normalizar(numero, linha)
            if item.codigo is not None:
                anterior = linha_do_codigo.setdefault(item.codigo, numero)
                if anterior != numero:
                    raise FormatoInesperado(
                        f"emenda {item.codigo} repetida nas linhas {anterior} e {numero}"
                    )
            if isinstance(item, Emenda):
                emendas.append(item)
            else:
                descartadas.append(item)
    except (
        zipfile.BadZipFile,
        zlib.error,
        EOFError,
        NotImplementedError,  # método de compressão desconhecido
        UnicodeDecodeError,
        csv.Error,
    ) as erro:
        raise FormatoInesperado(f"{type(erro).__name__}: {erro}") from erro
    if not emendas and not descartadas:
        raise FormatoInesperado(f"nenhuma linha com Código UF IBGE = {UF_IBGE_PB}")
    return Leitura(lidas, emendas, descartadas)


def _linhas(arquivo: BinaryIO) -> Iterator[tuple[int, dict[str, str]]]:
    """Gera (número da linha no CSV, colunas exigidas). O cabeçalho é a linha 1."""
    with zipfile.ZipFile(arquivo) as z:
        membros = [m for m in z.infolist() if m.filename == CSV_EMENDAS]
        if len(membros) != 1:
            raise FormatoInesperado(f"o ZIP tem {len(membros)} arquivos {CSV_EMENDAS}")
        membro = membros[0]
        if membro.flag_bits & 0x1:
            raise FormatoInesperado(f"{CSV_EMENDAS} está cifrado")
        if membro.file_size > TAMANHO_MAXIMO:
            raise FormatoInesperado(f"{CSV_EMENDAS} tem {membro.file_size} bytes")
        with z.open(membro) as bruto:
            texto = io.TextIOWrapper(bruto, encoding="cp1252", errors="strict", newline="")
            leitor = csv.reader(texto, delimiter=";", strict=True)
            cabecalho = [c.strip() for c in next(leitor, [])]
            posicao = _posicoes(cabecalho)
            fim_anterior = leitor.line_num
            for campos in leitor:
                numero, fim_anterior = fim_anterior + 1, leitor.line_num
                if len(campos) != len(cabecalho):
                    raise FormatoInesperado(
                        f"linha {numero} tem {len(campos)} campos; o cabeçalho, {len(cabecalho)}"
                    )
                yield numero, {nome: campos[i] for nome, i in posicao.items()}


def _posicoes(cabecalho: list[str]) -> dict[str, int]:
    for coluna in COLUNAS_EXIGIDAS:
        vezes = cabecalho.count(coluna)
        if vezes != 1:
            raise FormatoInesperado(f"coluna {coluna!r} aparece {vezes} vezes no cabeçalho")
    return {coluna: cabecalho.index(coluna) for coluna in COLUNAS_EXIGIDAS}


def _centavos(texto: str) -> int | None:
    """'-1234,56' -> -123456. None se estiver fora do formato."""
    partes = _VALOR.fullmatch(texto)
    if partes is None:
        return None
    sinal, reais, centavos = partes.groups()
    valor = int(reais + centavos)
    return -valor if sinal else valor


def _normalizar(numero: int, linha: dict[str, str]) -> Emenda | Descartada:
    valores = [_centavos(linha[c]) for c in COLUNAS_DE_VALOR]
    ano = linha["Ano da Emenda"]
    codigo_fonte = linha["Código da Emenda"]
    municipio = linha["Código Município IBGE"]
    localidade = linha["Localidade de aplicação do recurso"]

    codigo_oficial = _CODIGO.fullmatch(codigo_fonte) is not None
    ano_legivel = _ANO.fullmatch(ano) is not None
    if codigo_oficial:
        codigo = codigo_fonte
    elif codigo_fonte in SEM_INFORMACAO and ano_legivel:
        codigo = chave_sem_codigo(linha)
    else:
        codigo = None

    municipio_pb = municipio if _MUNICIPIO_PB.fullmatch(municipio) else None
    if municipio_pb:
        abrangencia = "municipal"
    elif municipio in SEM_INFORMACAO:
        abrangencia = ABRANGENCIA_SEM_MUNICIPIO.get(localidade)
    else:
        abrangencia = None

    tipo = TIPOS.get(linha["Tipo de Emenda"])

    motivo = None
    if any(v is not None and v < 0 for v in valores):
        motivo = "valor_negativo"
    elif None in valores:
        motivo = "valor_fora_do_formato"
    elif not codigo_oficial and codigo_fonte not in SEM_INFORMACAO:
        motivo = "codigo_invalido"
    elif not ano_legivel or not 2014 <= int(ano) <= 2100:
        motivo = "ano_invalido"
    elif tipo is None:
        motivo = "tipo_desconhecido"
    elif abrangencia is None:
        motivo = "localidade_desconhecida"
    if motivo:
        return Descartada(numero, motivo, codigo, municipio_pb, valores[0])

    tipo_emenda, autor_tipo = tipo
    autor_codigo = linha["Código do Autor da Emenda"]
    autor_nome = linha["Nome do Autor da Emenda"]
    if autor_codigo in SEM_INFORMACAO:
        autor_tipo, autor_codigo, autor_nome = "nao_informado", None, None
    elif autor_codigo == AUTOR_RELATOR_GERAL:
        autor_tipo = "relator"  # vem também em emendas de comissão

    return Emenda(
        numero,
        codigo,
        codigo_oficial,
        int(ano),
        tipo_emenda,
        autor_tipo,
        autor_codigo,
        autor_nome,
        abrangencia,
        municipio_pb,
        localidade,
        linha["Código Função"],
        linha["Nome Função"],
        linha["Código Subfunção"],
        linha["Nome Subfunção"],
        linha["Código Ação"],
        linha["Nome Ação"],
        *valores,
    )
