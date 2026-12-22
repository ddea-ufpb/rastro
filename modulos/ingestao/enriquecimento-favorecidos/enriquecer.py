"""Enriquecedor de favorecidos: laço de ferramentas escrito à mão sobre o qwen3:1.7b local (Ollama).

Trabalho 2, Etapa 2. Só as entidades que o parser não resolve (regras_natureza.ambiguas) passam pelo modelo.
Cada item termina numa linha de saida.jsonl, resolvido ou não (com o motivo). Não lê rótulo nenhum:
a seleção "gabarito" refaz o sorteio por sortear.sortear(), só pelos ids.

Uso (desta pasta):
    python enriquecer.py --spec boa --itens fumaca --saida execucoes/fumaca
    python enriquecer.py --spec pobre --itens gabarito --saida execucoes/gabarito-pobre --gpu "nenhuma"

Saída: 0 concluída (mesmo com itens não resolvidos); 2 pré-condição faltando ou saída já existe;
3 abortada após 3 erros seguidos do modelo.
"""
import argparse
import json
import platform
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import ferramentas
import sortear
from candidatos import CORPUS, carregar_corpus
from regras_natureza import ambiguas

MODELO = 'qwen3:1.7b'  # tag explícita e fixa (zero no B4 sem ela)
URL = 'http://localhost:11434'
OPCOES = {'temperature': 0, 'seed': 42, 'num_ctx': 8192}
THINK = False
AVISO = 'Responda chamando uma ferramenta. Termine com registrar.'
MAX_ERROS_SEGUIDOS = 3
AQUI = Path(__file__).resolve().parent


class PreCondicao(Exception):
    pass


def chamar(historico, tools, timeout=120):
    corpo = {'model': MODELO, 'messages': historico, 'tools': tools, 'stream': False, 'think': THINK, 'options': OPCOES}
    req = urllib.request.Request(f'{URL}/api/chat', data=json.dumps(corpo).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get_json(caminho, timeout=10):
    with urllib.request.urlopen(f'{URL}{caminho}', timeout=timeout) as r:
        return json.loads(r.read())


def verificar_ollama():
    """Versão do Ollama em URL; PreCondicao se ele não responde ou não tem MODELO."""
    try:
        versao = get_json('/api/version')['version']
        nomes = {m['name'] for m in get_json('/api/tags')['models']}
    except (OSError, ValueError, KeyError) as e:
        raise PreCondicao(f'o Ollama não responde em {URL} ({type(e).__name__}). Suba o Ollama do Windows.')
    if MODELO not in nomes:
        raise PreCondicao(f'{URL} (Ollama {versao}) não tem {MODELO}; tem {sorted(nomes)}. '
                          f'Rode "ollama pull {MODELO}", ou pare o outro servidor que ocupa a porta (ex.: o do WSL).')
    return versao


def mensagem_usuario(c):
    return ('Entidade a classificar:\n'
            f'- razao_social: {c["razao_social"]}\n'
            f'- natureza_fonte: {c["natureza"] or "(vazia)"}\n'
            f'- municipio: {c["municipio_nome"] or "(vazio)"}\n'
            f'- uf: {c["uf"] or "(vazia)"}\n'
            f'- cnpj: {c["cnpj"]}')


def processar(item, spec, chamar, max_passos, corpus, indice):
    """Laço de um item (§5.3). Devolve (linha de saida.jsonl, linha de traco.jsonl). Passo = uma resposta do modelo."""
    ctx = ferramentas.contexto(spec, item, corpus, indice)
    tools = ferramentas.tools(spec)
    historico = [{'role': 'system', 'content': spec['sistema']},
                 {'role': 'user', 'content': mensagem_usuario(item['campos'])}]
    traco, registro, motivo, passos = [], None, 'teto_de_passos', 0
    t0 = time.monotonic()
    while registro is None and passos < max_passos:
        passos += 1
        try:
            resp = chamar(historico, tools)
        except (OSError, ValueError) as e:  # URLError, HTTPError, timeout, JSON quebrado
            motivo = f'erro_modelo: {type(e).__name__}'
            traco.append({'passo': passos, 'erro': motivo})
            break
        msg = resp.get('message') or {}
        historico.append(msg)
        passo = {'passo': passos, 'prompt_eval_count': resp.get('prompt_eval_count'), 'chamadas': []}
        traco.append(passo)
        chamadas = msg.get('tool_calls') or []
        if not chamadas:
            passo['sem_tool_call'] = (msg.get('content') or '')[:500]
            historico.append({'role': 'user', 'content': AVISO})
            continue
        for tc in chamadas:
            f = tc.get('function') or {}
            nome, entrada = f.get('name'), {'ferramenta': f.get('name'), 'argumentos': f.get('arguments')}
            passo['chamadas'].append(entrada)
            if registro is not None:  # registrar válido já encerrou o item
                entrada['ignorada'] = True
                continue
            try:
                entrada['argumentos'] = args = ferramentas.normalizar(f.get('arguments'))
                resultado = ferramentas.executar(nome, args, ctx)
                entrada['resultado'] = resultado
                if nome == 'registrar':
                    registro = resultado
                conteudo = resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)
            except ferramentas.ErroFerramenta as e:
                entrada['erro'] = str(e)
                conteudo = json.dumps({'erro': str(e)}, ensure_ascii=False)
            historico.append({'role': 'tool', 'tool_name': nome, 'content': conteudo})
    c = item['campos']
    linha = {'id': c['cnpj'], 'chave': item['chave'],
             **(registro or dict.fromkeys(('natureza_rastro', 'confianca', 'mesma_entidade_que', 'justificativa'))),
             'resolvido': registro is not None, 'motivo': None if registro else motivo,
             'passos': passos, 'segundos': round(time.monotonic() - t0, 2)}
    return linha, {'id': c['cnpj'], 'chave': item['chave'], 'passos': traco}


def selecionar(nome, corpus):
    pop = sorted(ambiguas(corpus), key=lambda it: it['chave'])
    if nome == 'ambiguas':
        return pop
    # cópia rasa: sortear() anota _candidatos nos itens e não deve mexer no corpus usado aqui
    sorteados = {it['id'] for it, _ in sortear.sortear([dict(it) for it in corpus])[0]}
    if nome == 'gabarito':
        return [it for it in pop if it['id'] in sorteados]
    return [it for it in pop if it['id'] not in sorteados][:3]  # fumaca


def ram_gb():
    if sys.platform != 'win32':
        return None
    import ctypes

    class Mem(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + \
                   [(n, ctypes.c_ulonglong) for n in ('total', 'livre', 'pf_total', 'pf_livre', 'v_total', 'v_livre', 'v_ext')]
    m = Mem()
    m.dwLength = ctypes.sizeof(Mem)
    return round(m.total / 2 ** 30, 1) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else None


def agora():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def gravar_meta(caminho, meta):
    caminho.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--spec', choices=('pobre', 'boa'), required=True)
    p.add_argument('--itens', choices=('ambiguas', 'gabarito', 'fumaca'), required=True)
    p.add_argument('--max-passos', type=int, default=6)
    p.add_argument('--saida', type=Path, required=True)
    p.add_argument('--timeout', type=float, default=120)
    p.add_argument('--gpu', default='nenhuma', help='GPU usada pelo Ollama, declarada à mão')
    p.add_argument('--sobrescrever', action='store_true')
    a = p.parse_args(argv)

    saida = a.saida if a.saida.is_absolute() else AQUI / a.saida
    if (saida / 'saida.jsonl').exists() and not a.sobrescrever:
        print(f'{saida / "saida.jsonl"} já existe; não sobrescrevo. Use outra --saida ou --sobrescrever.', file=sys.stderr)
        return 2
    try:
        versao = verificar_ollama()
    except PreCondicao as e:
        print(f'pré-condição: {e}', file=sys.stderr)
        return 2

    corpus = carregar_corpus()
    indice = {it['campos']['cnpj']: it for it in corpus}
    itens = selecionar(a.itens, corpus)
    spec = ferramentas.carregar_spec(a.spec)
    saida.mkdir(parents=True, exist_ok=True)
    meta = {
        'modelo': MODELO, 'ollama_versao': versao, 'url': URL, 'think': THINK, **OPCOES,
        'nota_temperature': 'temperature 0 e seed fixa reduzem a variação, mas não garantem o mesmo resultado '
                            'em outra máquina ou outra versão do Ollama.',
        'max_passos': a.max_passos, 'timeout_s': a.timeout, 'spec': a.spec, 'itens': a.itens, 'quantidade': len(itens),
        'sha256': {'spec': sortear.sha256(AQUI / 'specs' / f'{a.spec}.json'), 'referencia': sortear.sha256(AQUI / spec['referencia']),
                   'corpus': sortear.sha256(CORPUS), 'enriquecer.py': sortear.sha256(__file__),
                   'ferramentas.py': sortear.sha256(ferramentas.__file__)},
        'maquina': {'processador': platform.processor(), 'sistema': platform.platform(), 'ram_gb': ram_gb(), 'gpu': a.gpu},
        'inicio': agora(), 'fim': None, 'status': 'em_andamento', 'itens_feitos': 0, 'resolvidos': 0,
    }
    gravar_meta(saida / 'meta.json', meta)

    erros_seguidos, codigo = 0, 0
    with open(saida / 'saida.jsonl', 'w', encoding='utf-8', newline='\n') as fs, \
         open(saida / 'traco.jsonl', 'w', encoding='utf-8', newline='\n') as ft:
        for it in itens:
            linha, traco = processar(it, spec, lambda h, t: chamar(h, t, a.timeout), a.max_passos, corpus, indice)
            fs.write(json.dumps(linha, ensure_ascii=False) + '\n')
            ft.write(json.dumps(traco, ensure_ascii=False) + '\n')
            fs.flush()
            ft.flush()
            meta['itens_feitos'] += 1
            meta['resolvidos'] += linha['resolvido']
            print(f'{meta["itens_feitos"]}/{len(itens)} {linha["chave"]} {linha["natureza_rastro"] or linha["motivo"]} '
                  f'({linha["passos"]} passos, {linha["segundos"]} s)', flush=True)
            erros_seguidos = erros_seguidos + 1 if (linha['motivo'] or '').startswith('erro_modelo') else 0
            if erros_seguidos >= MAX_ERROS_SEGUIDOS:
                print(f'{MAX_ERROS_SEGUIDOS} erros seguidos do modelo; execução abortada.', file=sys.stderr)
                codigo = 3
                break
    meta['status'] = 'abortada' if codigo == 3 else 'concluida'
    meta['fim'] = agora()
    gravar_meta(saida / 'meta.json', meta)
    return codigo


if __name__ == '__main__':
    sys.exit(main())
