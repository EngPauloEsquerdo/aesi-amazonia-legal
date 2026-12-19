"""Testes do motor fuzzy contra casos calculados a mao.

Rodar:  python test_fuzzy_mamdani.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'scripts'))
import fuzzy_mamdani as fm  # noqa: E402

TERMOS = {'baixo': ['tri', [0, 0, 1]], 'alto': ['tri', [0, 1, 1]]}


def sistema_simples(defuzz='centroide'):
    return {'operadores': {'e': 'min', 'implicacao': 'min', 'agregacao': 'max',
                           'defuzzificacao': defuzz, 'pontos': 100001},
            'subsistemas': [{'nome': 's', 'entradas': {'x': {'universo': [0, 1], 'termos': TERMOS}},
                             'saida': {'nome': 'y', 'universo': [0, 1], 'termos': TERMOS},
                             'regras': [{'se': {'x': 'baixo'}, 'entao': 'baixo'},
                                        {'se': {'x': 'alto'}, 'entao': 'alto'}]}]}


def test_pertinencia():
    assert fm.pertinencia('tri', [0, 0.5, 1], 0.25) == 0.5
    assert fm.pertinencia('tri', [0, 0, 1], 0.0) == 1.0          # ombro esquerdo
    assert fm.pertinencia('trap', [0, 0.2, 0.6, 1], 0.4) == 1.0
    assert abs(fm.pertinencia('trap', [0, 0.2, 0.6, 1], 0.8) - 0.5) < 1e-12
    assert abs(fm.pertinencia('gauss', [0.5, 0.1], 0.6) - np.exp(-0.5)) < 1e-12


def test_centroide_a_mao():
    # x = 0,25: baixo 0,75 e alto 0,25. Saida agregada:
    #   0,75 em [0; 0,25], 1 - y em [0,25; 0,75], 0,25 em [0,75; 1].
    # Integral de y.mu = 0,0234375 + 0,1145833 + 0,0546875 = 0,1927083
    # Integral de mu   = 0,1875 + 0,25 + 0,0625 = 0,5  ->  centroide 0,385417
    y = fm.avalia(sistema_simples(), {'x': 0.25})['y']
    assert abs(y - 0.385417) < 1e-4, y


def test_simetria():
    y = fm.avalia(sistema_simples(), {'x': 0.5})['y']
    assert abs(y - 0.5) < 1e-6, y


def test_monotonia():
    ys = [fm.avalia(sistema_simples(), {'x': x})['y'] for x in np.linspace(0, 1, 11)]
    assert all(b >= a - 1e-9 for a, b in zip(ys, ys[1:])), ys


def test_hierarquia():
    c = sistema_simples()
    seg = {'nome': 'final', 'entradas': {'y': {'universo': [0, 1], 'termos': TERMOS}},
           'saida': {'nome': 'z', 'universo': [0, 1], 'termos': TERMOS},
           'regras': [{'se': {'y': 'baixo'}, 'entao': 'baixo'}, {'se': {'y': 'alto'}, 'entao': 'alto'}]}
    c['subsistemas'].append(seg)
    s = fm.avalia(c, {'x': 0.25})
    direto = fm.avalia(sistema_simples(), {'x': s['y']})['y']
    assert abs(s['z'] - direto) < 1e-9


def test_normaliza():
    assert fm.normaliza(50, 0, 100, '+') == 0.5
    assert fm.normaliza(25, 0, 100, '-') == 0.75
    assert fm.normaliza(150, 0, 100, '+') == 1.0                 # satura fora dos limites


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
