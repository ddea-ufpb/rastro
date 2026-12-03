# Imagem da API (FastAPI) e da CLI de migração (rastro_ingestao.bd).
# Contexto de build: raiz do repositório (docker build -f app/Dockerfile .).

FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.11@sha256:798712e57f879c5393777cbda2bb309b29fcdeb0532129d4b1c3125c5385975a /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.12
WORKDIR /app

# Camada 1: dependências de terceiros (muda pouco).
COPY pyproject.toml uv.lock ./
COPY app/pyproject.toml app/
COPY modulos/ingestao/pyproject.toml modulos/ingestao/
COPY modulos/nucleo/pyproject.toml modulos/nucleo/
COPY modulos/consulta/pyproject.toml modulos/consulta/
COPY modulos/saida/pyproject.toml modulos/saida/
RUN uv sync --locked --no-dev --package rastro-app --no-install-workspace

# Camada 2: código do produto (só src/ de cada pacote).
COPY app/src app/src
COPY modulos/ingestao/src modulos/ingestao/src
COPY modulos/nucleo/src modulos/nucleo/src
COPY modulos/consulta/src modulos/consulta/src
COPY modulos/saida/src modulos/saida/src
RUN uv sync --locked --no-dev --package rastro-app --no-editable

FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin rastro
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status != 200)"]
CMD ["uvicorn", "rastro_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
