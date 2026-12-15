"""Carrega o dados.jsonl num banco SQLite: Favorecido, RegistroFavorecido e ClassificacaoFavorecido.

Trabalho 2, Etapa 2. Só stdlib. Nomes do CONTRATOS.md §4 e do modelo-de-dados.md do T1; o que é novo
está marcado no ESQUEMA.md.

Uso (desta pasta):
    python carregar.py dados.jsonl --banco rastro.db

Valida todas as linhas antes de gravar; uma linha inválida aborta a carga inteira (código 2, banco intocado),
com o número da linha e o motivo. Roda numa transação só e pode ser repetido sem duplicar nada.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

from ferramentas import CONFIANCAS
from regras_natureza import CATEGORIAS

ORIGENS = ('parser', 'modelo')


def _lista(valores):
    return ', '.join(f"'{v}'" for v in valores)


DDL = f"""
CREATE TABLE IF NOT EXISTS Favorecido (
    cnpj TEXT PRIMARY KEY CHECK (length(cnpj) = 14),
    cnpj_raiz TEXT NOT NULL,
    razao_social TEXT NOT NULL,
    natureza TEXT,
    uf TEXT,
    municipio_nome TEXT,
    fonte TEXT NOT NULL,
    coletado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS RegistroFavorecido (
    fonte TEXT PRIMARY KEY,
    cnpj TEXT NOT NULL REFERENCES Favorecido (cnpj),
    codigo_emenda TEXT,
    ano_mes TEXT NOT NULL,
    valor_centavos INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS ClassificacaoFavorecido (
    cnpj TEXT PRIMARY KEY REFERENCES Favorecido (cnpj),
    natureza_rastro TEXT CHECK (natureza_rastro IS NULL OR natureza_rastro IN ({_lista(CATEGORIAS)})),
    origem_natureza TEXT NOT NULL CHECK (origem_natureza IN ({_lista(ORIGENS)})),
    confianca TEXT CHECK (confianca IS NULL OR confianca IN ({_lista(CONFIANCAS)})),
    mesma_entidade_que TEXT,
    justificativa TEXT,
    resolvido INTEGER NOT NULL CHECK (resolvido IN (0, 1)),
    motivo TEXT,
    revisar INTEGER NOT NULL CHECK (revisar IN (0, 1)),
    CHECK (origem_natureza = 'parser' OR revisar = 1)
);
"""


class LinhaInvalida(Exception):
    pass


def _inteiro(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validar(n, l):
    """Devolve o motivo da recusa da linha n, ou None se a linha é válida."""
    try:
        c = l['campos']
        if not (isinstance(c['cnpj'], str) and len(c['cnpj']) == 14 and c['cnpj'].isdigit()):
            return f'cnpj {c["cnpj"]!r} sem 14 dígitos'
        if l['origem_natureza'] not in ORIGENS:
            return f'origem_natureza {l["origem_natureza"]!r}'
        if l['natureza_rastro'] is not None and l['natureza_rastro'] not in CATEGORIAS:
            return f'natureza_rastro {l["natureza_rastro"]!r} fora das categorias'
        if l['confianca'] is not None and l['confianca'] not in CONFIANCAS:
            return f'confianca {l["confianca"]!r}'
        if not isinstance(l['resolvido'], bool) or not isinstance(l['revisar'], bool):
            return 'resolvido/revisar não booleanos'
        if l['origem_natureza'] == 'modelo' and not l['revisar']:
            return 'item do modelo com revisar false (regra C4)'
        if l['resolvido'] == (l['natureza_rastro'] is None):
            return 'resolvido não bate com natureza_rastro'
        if not l['resolvido'] and not l['motivo']:
            return 'não resolvido sem motivo'
        regs = c['registros_favorecido']
        if not all(_inteiro(r['valor_centavos']) for r in regs) or not _inteiro(c['valor_total_centavos']):
            return 'valor não inteiro (centavos)'
        if c['quantidade_registros'] != len(regs):
            return 'quantidade_registros diferente do número de registros'
        if c['valor_total_centavos'] != sum(r['valor_centavos'] for r in regs):
            return 'valor_total_centavos diferente da soma dos registros'
    except (KeyError, TypeError) as e:
        return f'campo ausente ou de tipo errado: {e}'
    return None


def ler(caminho):
    linhas, cnpjs, fontes = [], set(), set()
    for n, texto in enumerate(Path(caminho).read_text(encoding='utf-8').splitlines(), 1):
        if not texto.strip():
            continue
        try:
            l = json.loads(texto)
        except ValueError:
            raise LinhaInvalida(f'linha {n}: JSON ilegível')
        motivo = validar(n, l)
        if motivo is None and l['campos']['cnpj'] in cnpjs:
            motivo = 'cnpj repetido'
        if motivo is None and any(r['fonte'] in fontes for r in l['campos']['registros_favorecido']):
            motivo = 'fonte de registro repetida'
        if motivo:
            raise LinhaInvalida(f'linha {n}: {motivo}')
        cnpjs.add(l['campos']['cnpj'])
        fontes.update(r['fonte'] for r in l['campos']['registros_favorecido'])
        linhas.append(l)
    return linhas


def gravar(con, linhas):
    con.execute('BEGIN')
    try:
        for comando in DDL.split(';'):
            if comando.strip():
                con.execute(comando)
        for l in linhas:
            c = l['campos']
            con.execute('INSERT INTO Favorecido VALUES (?,?,?,?,?,?,?,?) ON CONFLICT (cnpj) DO UPDATE SET '
                        'cnpj_raiz=excluded.cnpj_raiz, razao_social=excluded.razao_social, natureza=excluded.natureza, '
                        'uf=excluded.uf, municipio_nome=excluded.municipio_nome, fonte=excluded.fonte, '
                        'coletado_em=excluded.coletado_em',
                        (c['cnpj'], c['cnpj_raiz'], c['razao_social'], c['natureza'], c['uf'], c['municipio_nome'],
                         l['fonte'], l['coletado_em']))
            # Recarga troca os registros do CNPJ inteiros: não duplica e não deixa registro que saiu do arquivo.
            con.execute('DELETE FROM RegistroFavorecido WHERE cnpj = ?', (c['cnpj'],))
            con.executemany('INSERT INTO RegistroFavorecido VALUES (?,?,?,?,?)',
                            [(r['fonte'], c['cnpj'], r['codigo_emenda'], r['ano_mes'], r['valor_centavos'])
                             for r in c['registros_favorecido']])
            con.execute('INSERT OR REPLACE INTO ClassificacaoFavorecido VALUES (?,?,?,?,?,?,?,?,?)',
                        (c['cnpj'], l['natureza_rastro'], l['origem_natureza'], l['confianca'],
                         l['mesma_entidade_que'], l['justificativa'], int(l['resolvido']), l['motivo'],
                         int(l['revisar'])))
        con.execute('COMMIT')
    except BaseException:
        con.execute('ROLLBACK')
        raise


def contagens(con):
    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
    return {'favorecidos': q('SELECT count(*) FROM Favorecido'),
            'registros': q('SELECT count(*) FROM RegistroFavorecido'),
            'valor_centavos': q('SELECT coalesce(sum(valor_centavos), 0) FROM RegistroFavorecido'),
            'revisar': q('SELECT count(*) FROM ClassificacaoFavorecido WHERE revisar = 1')}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('dados', type=Path)
    p.add_argument('--banco', type=Path, required=True)
    a = p.parse_args(argv)
    try:
        linhas = ler(a.dados)
    except LinhaInvalida as e:
        print(f'carga recusada, nada gravado: {e}', file=sys.stderr)
        return 2
    con = sqlite3.connect(a.banco, isolation_level=None)
    try:
        con.execute('PRAGMA foreign_keys = ON')
        gravar(con, linhas)
        cont = contagens(con)
    finally:
        con.close()
    print(json.dumps(cont))
    meta = a.dados.with_name('dados.meta.json')
    if meta.exists():
        esperado = json.loads(meta.read_text(encoding='utf-8'))['contagens']
        if (cont['favorecidos'], cont['revisar']) != (esperado['total'], esperado['revisar']):
            print(f'aviso: contagens diferem de {meta.name} ({esperado["total"]} favorecidos, '
                  f'{esperado["revisar"]} a revisar); o banco tem linhas de outra carga?', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
