"""Banco de teste: PostgreSQL 16 real (testcontainers) ou RASTRO_TEST_DATABASE_URL."""

import csv
import io
import os
import threading
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg
import pytest

from rastro_ingestao import download, fonte_cgu
from rastro_ingestao.bd import migrar, rebaixar

# postgres:16.16-alpine, fixado por digest.
IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"


@pytest.fixture(scope="session")
def url_bd() -> Iterator[str]:
    """URL SQLAlchemy (postgresql+psycopg://...) do banco de teste."""
    url = os.environ.get("RASTRO_TEST_DATABASE_URL")
    if url:
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_POSTGRES, driver="psycopg") as pg:
        yield pg.get_connection_url()


@pytest.fixture(scope="session")
def dsn(url_bd: str) -> str:
    """Mesma URL, no formato que o psycopg aceita."""
    return url_bd.replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture
def bd(url_bd: str) -> Iterator[str]:
    """Schema ingestao migrado até head; desfeito ao final de cada teste."""
    migrar(url_bd)
    yield url_bd
    rebaixar(url_bd)


Conectar = Callable[..., psycopg.Connection]


@pytest.fixture
def conectar(bd: str, dsn: str) -> Iterator[Conectar]:
    """Abre conexões (autocommit por padrão), opcionalmente com SET ROLE."""
    abertas: list[psycopg.Connection] = []

    def _abrir(papel: str | None = None, autocommit: bool = True) -> psycopg.Connection:
        conexao = psycopg.connect(dsn, autocommit=autocommit)
        abertas.append(conexao)
        if papel:
            conexao.execute(f"SET ROLE {papel}")
            if not autocommit:
                conexao.commit()
        return conexao

    yield _abrir
    for conexao in abertas:
        conexao.close()


# Colunas da 0002 com valores neutros, para montar emendas em SQL direto.
EMENDA_COLUNAS_EXTRAS = (
    "codigo_oficial, tipo_emenda, autor_tipo, abrangencia, localidade, funcao_codigo,"
    " funcao_nome, subfuncao_codigo, subfuncao_nome, acao_codigo, acao_nome,"
    " empenhado_centavos, liquidado_centavos, pago_centavos, rap_inscrito_centavos,"
    " rap_cancelado_centavos, rap_pago_centavos"
)


def _sql_emenda(
    valores: str,
    abrangencia: str = "estadual",
    codigo_oficial: str = "false",
    tipo: str = "relator",
    autor_tipo: str = "nao_informado",
    empenhado: str = "0",
) -> str:
    """INSERT de uma emenda. `valores`: as oito colunas da 0001, em SQL."""
    return (
        "INSERT INTO ingestao.emenda (lote_id, codigo, ano, municipio_codigo_ibge, fonte_id,"
        f" arquivo, linha, extraido_em, {EMENDA_COLUNAS_EXTRAS})"
        f" VALUES ({valores}, {codigo_oficial}, '{tipo}', '{autor_tipo}', '{abrangencia}',"
        f" 'LOCAL', '10', 'Saúde', '301', 'Atenção', '0EC2', 'Ação', {empenhado},"
        " 0, 0, 0, 0, 0)"
    )


@pytest.fixture(scope="session")
def sql_emenda() -> Callable[..., str]:
    return _sql_emenda


class Dados:
    """Atalhos SQL para montar cenários (os testes escrevem SQL direto, sem código de carga)."""

    def __init__(self, conexao: psycopg.Connection) -> None:
        self.c = conexao

    def fonte(self, nome: str = "portal") -> int:
        return self.c.execute(
            "INSERT INTO ingestao.fonte (nome, url_download) VALUES (%s, %s) RETURNING id",
            (nome, f"https://exemplo.gov.br/{nome}.zip"),
        ).fetchone()[0]

    def lote(self, fonte_id: int, sha256: str | None = None) -> int:
        return self.c.execute(
            "INSERT INTO ingestao.lote (fonte_id, status, arquivo_nome, sha256, data_referencia,"
            " linhas_lidas, linhas_recorte, linhas_descartadas)"
            " VALUES (%s, 'em_andamento', 'emendas.zip', %s, DATE '2026-11-30', 10, 10, 0)"
            " RETURNING id",
            (fonte_id, sha256),
        ).fetchone()[0]

    def emenda(self, lote_id: int, fonte_id: int, codigo: str, linha: int = 1) -> None:
        self.c.execute(
            _sql_emenda("%s, %s, 2025, '2507507', %s, 'emendas.csv', %s, now()", "municipal"),
            (lote_id, codigo, fonte_id, linha),
        )

    def validar(self, lote_id: int) -> None:
        self.c.execute("UPDATE ingestao.lote SET status = 'validado' WHERE id = %s", (lote_id,))

    def publicar(self, lote_id: int) -> None:
        self.c.execute(
            "UPDATE ingestao.lote SET status = 'publicado', publicado_em = now() WHERE id = %s",
            (lote_id,),
        )

    def tornar_vigente(self, lote_id: int) -> None:
        self.c.execute(
            "INSERT INTO ingestao.lote_vigente (id, lote_id) VALUES (1, %s)"
            " ON CONFLICT (id) DO UPDATE SET lote_id = EXCLUDED.lote_id, trocado_em = now()",
            (lote_id,),
        )

    def lote_publicado(self, fonte_id: int, sha256: str, n_emendas: int) -> int:
        lote_id = self.lote(fonte_id, sha256)
        for i in range(n_emendas):
            self.emenda(lote_id, fonte_id, f"E{i:04d}", linha=i + 1)
        self.validar(lote_id)
        self.publicar(lote_id)
        return lote_id


@pytest.fixture
def dados(conectar: Conectar) -> Dados:
    return Dados(conectar())


LINHA_CGU = {
    "Ano da Emenda": "2025",
    "Tipo de Emenda": "Emenda Individual - Transferências com Finalidade Definida",
    "Código do Autor da Emenda": "1234",
    "Nome do Autor da Emenda": "PARLAMENTAR FICTÍCIO",
    "Localidade de aplicação do recurso": "LOCAL DE TESTE - PB",
    "Código Município IBGE": "2507507",
    "Código UF IBGE": fonte_cgu.UF_IBGE_PB,
    "Código Função": "10",
    "Nome Função": "Saúde",
    "Código Subfunção": "301",
    "Nome Subfunção": "Atenção básica",
    "Código Ação": "2E89",
    "Nome Ação": "Ação fictícia",
    "Código Plano Orçamentário": "0000",
    "Valor Empenhado": "1000,01",
    "Valor Liquidado": "800,02",
    "Valor Pago": "700,03",
    "Valor Restos A Pagar Inscritos": "300,04",
    "Valor Restos A Pagar Cancelados": "0,05",
    "Valor Restos A Pagar Pagos": "200,06",
}


PAGAMENTO_CGU = {
    "Código da Emenda": "202512340001",
    "Código do Autor da Emenda": "1234",
    "Nome do Autor da Emenda": "PARLAMENTAR FICTÍCIO",
    "Número da emenda": "0001",
    "Tipo de Emenda": "Emenda Individual - Transferências com Finalidade Definida",
    "Ano/Mês": "202605",
    "Código do Favorecido": "08778326000156",
    "Favorecido": "FUNDO MUNICIPAL DE SAUDE DE TESTE",
    "Natureza Jurídica": "Fundo Público da Administração Direta Municipal",
    "Tipo Favorecido": "Pessoa Jurídica",
    "UF Favorecido": "PB",
    "Município Favorecido": "JOÃO PESSOA",
    "Valor Recebido": "500,00",
}


def csv_cgu(nomes: list[str], linhas: list[dict]) -> bytes:
    texto = io.StringIO(newline="")
    escritor = csv.writer(texto, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    escritor.writerow(nomes)
    for linha in linhas:
        escritor.writerow([linha.get(nome, "Não se aplica") for nome in nomes])
    return texto.getvalue().encode("cp1252")


@pytest.fixture(scope="session")
def montar_zip() -> Callable[..., bytes]:
    """ZIP como o da CGU. Cada linha só diz o que muda; `codigo: n` dá um código único.

    `pagamentos` vão para o CSV de favorecidos, sobre PAGAMENTO_CGU. Com
    `pagamentos=None` o ZIP vem sem esse arquivo.
    """

    def _montar(
        linhas: list[dict],
        colunas: list[str] | None = None,
        troca: tuple[bytes, bytes] | None = None,
        dia_zip: date = date(2026, 12, 14),
        pagamentos: list[dict] | None = [],  # noqa: B006 (só lido)
    ) -> bytes:
        nomes = colunas or list(fonte_cgu.COLUNAS_EXIGIDAS)
        texto = io.StringIO(newline="")
        escritor = csv.writer(texto, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        escritor.writerow(nomes)
        for linha in linhas:
            codigo = f"20251234{linha.get('codigo', 1):04d}"
            completa = {"Código da Emenda": codigo, **LINHA_CGU, **linha}
            escritor.writerow([completa.get(nome, "Não se aplica") for nome in nomes])
        conteudo = texto.getvalue().encode("cp1252")
        if troca:
            assert troca[0] in conteudo
            conteudo = conteudo.replace(*troca, 1)
        saida = io.BytesIO()
        with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
            membro = zipfile.ZipInfo(
                fonte_cgu.CSV_EMENDAS, (dia_zip.year, dia_zip.month, dia_zip.day, 6, 57, 0)
            )
            membro.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(membro, conteudo)
            if pagamentos is not None:
                z.writestr(
                    fonte_cgu.CSV_FAVORECIDOS,
                    csv_cgu(
                        list(PAGAMENTO_CGU),
                        [{**PAGAMENTO_CGU, **p} for p in pagamentos],
                    ),
                )
        return saida.getvalue()

    return _montar


@dataclass
class FonteFalsa:
    """Servidor HTTP local no lugar da CGU. `roteiro` troca a resposta dos próximos pedidos."""

    url: str
    porta: int
    corpo: bytes = b"zip"
    etag: str | None = '"v1"'
    last_modified: str | None = "Mon, 14 Dec 2026 18:13:02 GMT"
    tamanho_declarado: int | None = None
    roteiro: list[Callable[[BaseHTTPRequestHandler], None]] = field(default_factory=list)
    pedidos: list[dict[str, str]] = field(default_factory=list)

    def publicar(self, corpo: bytes, etag: str) -> None:
        self.corpo, self.etag = corpo, etag

    def responder(self, h: BaseHTTPRequestHandler) -> None:
        self.pedidos.append({"caminho": h.path, **h.headers})
        if self.roteiro:
            self.roteiro.pop(0)(h)
        elif h.path == "/inicio":
            h.send_response(302)
            h.send_header("Location", self.url.replace("/inicio", "/arquivo.zip"))
            h.end_headers()
        elif self.etag and h.headers.get("If-None-Match") == self.etag:
            h.send_response(304)
            h.end_headers()
        else:
            h.send_response(200)
            if self.etag:
                h.send_header("ETag", self.etag)
            if self.last_modified:
                h.send_header("Last-Modified", self.last_modified)
            h.send_header("Content-Length", str(self.tamanho_declarado or len(self.corpo)))
            h.end_headers()
            h.wfile.write(self.corpo)


@pytest.fixture
def fonte_falsa(monkeypatch: pytest.MonkeyPatch) -> Iterator[FonteFalsa]:
    class _Tratador(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            falsa.responder(self)

        def log_message(self, *_args: object) -> None:
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Tratador)
    servidor.daemon_threads = True
    porta = servidor.server_address[1]
    falsa = FonteFalsa(f"http://127.0.0.1:{porta}/inicio", porta)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    monkeypatch.setattr(download, "ORIGENS", frozenset({("http", "127.0.0.1")}))
    monkeypatch.setattr(download, "ESPERAS", (0.0, 0.0))
    yield falsa
    servidor.shutdown()
    servidor.server_close()
