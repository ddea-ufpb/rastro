"""Trabalho 2, Etapa 2 (Sarah) — agente que classifica o objeto da emenda na categoria do morador.

    python3 agente.py --spec pobre --itens gabarito --saida execucoes/exec1-pobre.jsonl
    python3 agente.py --spec boa   --itens gabarito --saida execucoes/exec2-boa.jsonl
    python3 agente.py --spec boa   --itens corpus   --saida dados.jsonl

O laço é o do tutorial (§5.3), escrito à mão, sem framework de agente. Fala com o Ollama local
por HTTP (/api/chat). Só biblioteca padrão.

O que NÃO vai para o modelo (é parser, Etapa 1): valores, datas, município, estado de execução,
função oficial. O modelo só decide a categoria a partir do texto livre do objeto.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI.parent / "coleta-emendas" / "corpus.jsonl"
GABARITO = AQUI / "gabarito.jsonl"
OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO_PADRAO = "qwen3:1.7b"  # tag fixa, nunca :latest
MAX_PASSOS_PADRAO = 6
CONFIANCAS = ["alta", "media", "baixa"]


# ───────────────────────── referência e ferramentas ─────────────────────────

def carregar_referencia(spec: str) -> dict:
    return json.loads((AQUI / "referencia" / f"categorias_{spec}.json").read_text(encoding="utf-8"))


def palavras(s: str) -> set[str]:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z]{4,}", s)}


class Ferramentas:
    """Implementação das ferramentas de domínio. Cada uma lê de arquivo (corpus e referência)."""

    def __init__(self, referencia: dict, corpus: dict[str, dict]):
        self.referencia = referencia
        self.corpus = corpus
        self.ja_classificados: list[dict] = []  # memória desta execução, para buscar_semelhante

    def consultar_categorias(self) -> dict:
        return self.referencia

    def consultar_funcao_oficial(self, codigo_emenda: str) -> dict:
        for item in self.corpus.values():
            c = item["campos"]
            if c["codigo_emenda"] == codigo_emenda:
                return {"codigo_emenda": codigo_emenda, "funcao_oficial": c["funcao_oficial"],
                        "subfuncao_oficial": c["subfuncao_oficial"], "acao_orcamentaria": c["acao_orcamentaria"]}
        return {"erro": f"emenda {codigo_emenda!r} não está no corpus"}

    def buscar_semelhante(self, texto: str) -> dict:
        alvo = palavras(texto)
        pontuados = []
        for j in self.ja_classificados:
            comum = alvo & palavras(j["texto"])
            if comum:
                pontuados.append((len(comum) / len(alvo | palavras(j["texto"])), j))
        pontuados.sort(key=lambda p: -p[0])
        return {"semelhantes": [{"texto": j["texto"], "categoria": j["categoria"], "similaridade": round(s, 2)}
                                for s, j in pontuados[:3]]}


def contrato(spec: str, categorias: list[str]) -> list[dict]:
    """TOOLS. A diferença entre 'pobre' e 'boa' está nas descriptions (QUANDO usar) e na referência."""
    boa = spec == "boa"
    d = {
        "consultar_categorias": (
            "Devolve as categorias permitidas, com descrição e regras de desempate. Chame PRIMEIRO, "
            "antes de decidir qualquer item: só valem as categorias desta lista."
            if boa else "Devolve as categorias."),
        "consultar_funcao_oficial": (
            "Devolve a função, subfunção e ação orçamentária oficiais da emenda. Use SÓ quando o texto "
            "do objeto for curto ou genérico (ex.: 'Custeio PAP', 'Diversas obras', 'Aquisição de "
            "equipamento') e você estiver em dúvida. Se a função for 'Encargos especiais', ela não "
            "indica área: ignore-a e decida pelo texto."
            if boa else "Devolve a função oficial da emenda."),
        "buscar_semelhante": (
            "Procura objetos parecidos já classificados nesta execução e devolve a categoria dada a "
            "eles. Use quando estiver entre duas categorias, para manter a coerência; não use para "
            "textos claros."
            if boa else "Procura objetos parecidos."),
        "registrar": (
            "Entrega a categoria final do item e ENCERRA. Chame uma única vez, depois de consultar as "
            "categorias. confianca 'baixa' quando o texto não permite decidir com segurança."
            if boa else "Registra o resultado."),
    }
    return [
        {"type": "function", "function": {"name": "consultar_categorias", "description": d["consultar_categorias"],
                                          "parameters": {"type": "object", "properties": {}, "required": []}}},
        {"type": "function", "function": {"name": "consultar_funcao_oficial",
                                          "description": d["consultar_funcao_oficial"],
                                          "parameters": {"type": "object", "properties": {
                                              "codigo_emenda": {"type": "string", "description": "12 dígitos"}},
                                              "required": ["codigo_emenda"]}}},
        {"type": "function", "function": {"name": "buscar_semelhante", "description": d["buscar_semelhante"],
                                          "parameters": {"type": "object", "properties": {
                                              "texto": {"type": "string"}}, "required": ["texto"]}}},
        {"type": "function", "function": {"name": "registrar", "description": d["registrar"],
                                          "parameters": {"type": "object", "properties": {
                                              "categoria": {"type": "string", "enum": categorias},
                                              "confianca": {"type": "string", "enum": CONFIANCAS},
                                              "justificativa": {"type": "string"}},
                                              "required": ["categoria", "confianca"]}}},
    ]


SISTEMA = {
    "pobre": "Você classifica emendas parlamentares. Use as ferramentas.",
    "boa": ("Você classifica o objeto de uma emenda parlamentar na categoria que um morador entenderia: "
            "para que serve o dinheiro. Decida pelo texto do objeto. Primeiro chame consultar_categorias; "
            "depois, se precisar, as outras ferramentas; no fim chame registrar uma única vez. "
            "Responda só com chamadas de ferramenta."),
}


# ───────────────────────── argumentos e lista branca ─────────────────────────

def normalizar_args(nome: str, args, categorias: list[str]) -> dict:
    """Argumentos do modelo -> dict validado. Levanta ValueError com mensagem para devolver ao modelo.
    Nada do que o modelo manda vira comando, código ou caminho de arquivo."""
    if isinstance(args, str):  # alguns modelos mandam o JSON como texto
        try:
            args = json.loads(args) if args.strip() else {}
        except json.JSONDecodeError:
            raise ValueError("argumentos não são JSON")
    if not isinstance(args, dict):
        raise ValueError("argumentos devem ser um objeto")
    if nome == "registrar":
        cat = unicodedata.normalize("NFKD", str(args.get("categoria", ""))).encode("ascii", "ignore").decode()
        cat = re.sub(r"[\s\-]+", "_", cat.strip().lower())
        if cat not in categorias:
            raise ValueError(f"categoria {args.get('categoria')!r} inválida; use uma de {categorias}")
        conf = unicodedata.normalize("NFKD", str(args.get("confianca", ""))).encode("ascii", "ignore").decode()
        conf = conf.strip().lower()
        if conf not in CONFIANCAS:
            conf = ""  # confiança ausente ou fora do enum: grava vazia, e o carregar manda revisar
        return {"categoria": cat, "confianca": conf, "justificativa": str(args.get("justificativa", ""))[:500]}
    if nome == "consultar_funcao_oficial":
        cod = re.sub(r"\D", "", str(args.get("codigo_emenda", "")))
        if len(cod) != 12:
            raise ValueError("codigo_emenda deve ter 12 dígitos")
        return {"codigo_emenda": cod}
    if nome == "buscar_semelhante":
        t = str(args.get("texto", "")).strip()
        if not t:
            raise ValueError("texto vazio")
        return {"texto": t[:500]}
    return {}


def executar(ferr: Ferramentas, nome: str, args: dict) -> dict:
    lista_branca = {
        "consultar_categorias": lambda a: ferr.consultar_categorias(),
        "consultar_funcao_oficial": lambda a: ferr.consultar_funcao_oficial(a["codigo_emenda"]),
        "buscar_semelhante": lambda a: ferr.buscar_semelhante(a["texto"]),
    }
    return lista_branca[nome](args)


# ───────────────────────── modelo ─────────────────────────

def chamar_ollama(modelo: str, historico: list[dict], tools: list[dict], pensar: bool) -> dict:
    corpo = {"model": modelo, "messages": historico, "tools": tools, "stream": False, "think": pensar,
             "options": {"temperature": 0, "seed": 42}}
    req = urllib.request.Request(OLLAMA, data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read())["message"]


# ───────────────────────── laço ─────────────────────────

def mensagem_item(item: dict) -> str:
    return json.dumps({"id": item["id"], "codigo_emenda": item["campos"]["codigo_emenda"],
                       "origem_objeto": item["campos"]["origem_objeto"], "texto_do_objeto": item["texto"]},
                      ensure_ascii=False)


def processar_item(item: dict, ferr: Ferramentas, tools: list[dict], spec: str, chamar, max_passos: int) -> dict:
    categorias = [c["categoria"] for c in ferr.referencia["categorias"]]
    historico = [{"role": "system", "content": SISTEMA[spec]}, {"role": "user", "content": mensagem_item(item)}]
    inicio = time.monotonic()
    chamadas: list[str] = []
    for passo in range(1, max_passos + 1):
        resposta = chamar(historico, tools)
        historico.append({k: v for k, v in resposta.items() if k in ("role", "content", "tool_calls")})
        tool_calls = resposta.get("tool_calls") or []
        if not tool_calls:
            aviso = ("Resposta veio vazia." if not (resposta.get("content") or "").strip()
                     else "Resposta em texto não vale.")
            historico.append({"role": "user", "content": f"{aviso} Chame a ferramenta registrar."})
            chamadas.append("(texto)")
            continue
        for tc in tool_calls:
            nome = tc.get("function", {}).get("name", "")
            chamadas.append(nome)
            try:
                if nome not in ("registrar", "consultar_categorias", "consultar_funcao_oficial", "buscar_semelhante"):
                    raise ValueError(f"ferramenta {nome!r} não existe")
                args = normalizar_args(nome, tc["function"].get("arguments", {}), categorias)
                if nome == "registrar":
                    ferr.ja_classificados.append({"texto": item["texto"], "categoria": args["categoria"]})
                    return {**args, "status": "resolvido", "motivo": "", "passos": passo,
                            "segundos": round(time.monotonic() - inicio, 2), "chamadas": chamadas}
                saida = executar(ferr, nome, args)
            except ValueError as e:
                saida = {"erro": str(e)}
            historico.append({"role": "tool", "tool_name": nome, "content": json.dumps(saida, ensure_ascii=False)})
    return {"categoria": "", "confianca": "", "justificativa": "", "status": "nao_resolvido",
            "motivo": f"teto de {max_passos} passos sem chamar registrar", "passos": max_passos,
            "segundos": round(time.monotonic() - inicio, 2), "chamadas": chamadas}


# ───────────────────────── guarda do gabarito ─────────────────────────

def gabarito_commitado() -> bool:
    """O gabarito tem que estar num commit e sem alteração local antes da primeira execução."""
    rel = str(GABARITO.relative_to(AQUI))
    try:
        no_git = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=AQUI, capture_output=True).returncode == 0
        limpo = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=AQUI).returncode == 0
    except FileNotFoundError:
        return False
    return GABARITO.exists() and no_git and limpo


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", choices=["pobre", "boa"], required=True)
    p.add_argument("--itens", choices=["gabarito", "corpus"], required=True)
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--modelo", default=MODELO_PADRAO)
    p.add_argument("--max-passos", type=int, default=MAX_PASSOS_PADRAO)
    p.add_argument("--pensar", action="store_true", help="liga o modo de raciocínio do qwen3 (mais lento)")
    p.add_argument("--limite", type=int, help="processa só os N primeiros itens (teste)")
    a = p.parse_args()
    if a.modelo.endswith(":latest") or ":" not in a.modelo:
        sys.exit("modelo sem tag fixa")
    if not gabarito_commitado():
        sys.exit("gabarito.jsonl não está commitado (ou foi alterado depois do commit): rotule e faça o commit antes")

    corpus = {i["id"]: i for i in map(json.loads, CORPUS.open(encoding="utf-8"))}
    if a.itens == "gabarito":
        ids = [json.loads(l)["id"] for l in GABARITO.open(encoding="utf-8")]
    else:
        ids = list(corpus)
    ids = ids[: a.limite] if a.limite else ids
    ref = carregar_referencia(a.spec)
    ferr = Ferramentas(ref, corpus)
    tools = contrato(a.spec, [c["categoria"] for c in ref["categorias"]])
    chamar = lambda h, t: chamar_ollama(a.modelo, h, t, a.pensar)

    a.saida.parent.mkdir(parents=True, exist_ok=True)
    inicio = time.monotonic()
    with a.saida.open("w", encoding="utf-8", newline="\n") as f:
        for n, id_ in enumerate(ids, 1):
            item = corpus[id_]
            try:
                r = processar_item(item, ferr, tools, a.spec, chamar, a.max_passos)
            except Exception as e:  # falha do servidor não pode sumir com o item
                r = {"categoria": "", "confianca": "", "justificativa": "", "status": "nao_resolvido",
                     "motivo": f"erro: {type(e).__name__}: {e}"[:300], "passos": 0, "segundos": 0, "chamadas": []}
            linha = {**item, **{k: r[k] for k in ("categoria", "confianca", "justificativa", "status", "motivo")},
                     "execucao": {"passos": r["passos"], "segundos": r["segundos"], "chamadas": r["chamadas"],
                                  "modelo": a.modelo, "spec": ref["versao"], "max_passos": a.max_passos,
                                  "pensar": a.pensar}}
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{n}/{len(ids)}] {r['status']:13} {r['categoria']:22} {r['passos']}p {r['segundos']:6.1f}s  {item['texto'][:60]}",
                  flush=True)
    print(f"total {time.monotonic() - inicio:.1f}s")


if __name__ == "__main__":
    main()
