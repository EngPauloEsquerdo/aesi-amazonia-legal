"""Testes da configuracao muniz_2024.json contra a Tabela 7 de Muniz et al. (2024).

Rodar:  python test_muniz_2024.py
"""
import csv
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, '06_sistema_fuzzy', 'scripts'))
import fuzzy_mamdani as fm  # noqa: E402

CFG = fm.carrega(os.path.join(RAIZ, '06_sistema_fuzzy', 'regras', 'muniz_2024.json'))
DIMS = ['TEC', 'ECO', 'SOC', 'ENV', 'INS']
with open(os.path.join(RAIZ, '04_dados_indicadores', '01_brutos', 'muniz_2024_tabelas',
                       'tabela7_subindices_AESI.csv'), encoding='utf-8') as f:
    T7 = {r['sigla']: {k: float(r[k]) for k in DIMS + ['AESI']} for r in csv.DictReader(f, delimiter=';')}


def test_contagem_de_regras():
    n = {s['nome']: len(s['regras']) for s in CFG['subsistemas']}
    assert all(n[d] == 9 for d in DIMS) and n['AESI'] == 243, n


def test_extremos_da_1a_etapa():
    # Centroide discreto (101 pontos) de tri(0.5,1,1) = 0,8366 e de tri(0,0,0.5) = 0,1634:
    # sao os maiores e menores subindices da Tabela 7 (TO 0,837; RO ECO 0,163).
    tec = [s for s in CFG['subsistemas'] if s['nome'] == 'TEC']
    cfg = dict(CFG, subsistemas=tec)
    assert abs(fm.avalia(cfg, {'TEC1': 1, 'TEC2': 1})['TEC'] - 0.8366) < 1e-4
    assert abs(fm.avalia(cfg, {'TEC1': 0, 'TEC2': 0})['TEC'] - 0.1634) < 1e-4


def test_2a_etapa_reproduz_tabela7():
    cfg = dict(CFG, subsistemas=[s for s in CFG['subsistemas'] if s['nome'] == 'AESI'])
    for u, v in T7.items():
        y = fm.avalia(cfg, {d: v[d] for d in DIMS})['AESI']
        assert abs(y - v['AESI']) <= 0.0015, (u, y, v['AESI'])


if __name__ == '__main__':
    falhas = 0
    for nome, f in sorted(globals().items()):
        if nome.startswith('test_') and callable(f):
            try:
                f()
                print('OK   ', nome)
            except AssertionError as e:
                falhas += 1
                print('FALHA', nome, e)
    sys.exit(1 if falhas else 0)
