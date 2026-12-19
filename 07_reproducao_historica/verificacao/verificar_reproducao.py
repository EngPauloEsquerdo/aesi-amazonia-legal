"""Verificacao da reproducao do indice de Muniz et al. (2024) pelos criterios
da secao 5 da metodologia (fixados ANTES de rodar).

Entrada: CSV `uf;indice` com o indice reproduzido (07_reproducao_historica/saidas).
Referencia: ranking publicado no resumo do artigo (sempre disponivel) e, quando
o texto completo for lido, os valores numericos em `referencia_valores.csv`
(`uf;indice`), nesta mesma pasta.

Uso: python verificar_reproducao.py <indice_reproduzido.csv>
"""
import csv
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
# Resumo de Muniz et al. (2024), do maior para o menor indice.
RANKING_PUBLICADO = ['MT', 'TO', 'AP', 'RR', 'RO', 'PA', 'AC', 'MA', 'AM']


def le(p):
    with open(p, encoding='utf-8') as f:
        return {r['uf'].strip().upper(): float(r['indice']) for r in csv.DictReader(f, delimiter=';')}


def postos(v):
    """Postos (1 = maior), com empates pela media."""
    v = np.asarray(v, dtype=float)
    ordem = (-v).argsort(kind='mergesort')
    p = np.empty(len(v))
    p[ordem] = np.arange(1, len(v) + 1)
    for x in np.unique(v):
        m = v == x
        p[m] = p[m].mean()
    return p


def spearman(a, b):
    return float(np.corrcoef(postos(a), postos(b))[0, 1])


def verifica(rep, ref_valores=None):
    ufs = RANKING_PUBLICADO
    faltam = [u for u in ufs if u not in rep]
    if faltam:
        raise SystemExit(f'faltam estados no indice reproduzido: {faltam}')
    r = np.array([rep[u] for u in ufs])
    ref_postos = -np.arange(1, len(ufs) + 1, dtype=float)       # maior valor = 1o
    out = {'spearman_ranking': round(spearman(r, ref_postos), 3)}
    ordem_rep = [u for _, u in sorted(zip(-r, ufs))]
    out['ranking_reproduzido'] = ordem_rep
    out['extremos_coincidem'] = ordem_rep[0] == ufs[0] and ordem_rep[-1] == ufs[-1]
    nivel = None
    if ref_valores:
        f = np.array([ref_valores[u] for u in ufs])
        d = np.abs(r - f)
        out['dif_max'] = round(float(d.max()), 4)
        out['frac_dif_ate_0_05'] = round(float((d <= 0.05).mean()), 3)
        if d.max() <= 0.01:
            nivel = 'R1'
        elif out['frac_dif_ate_0_05'] >= 0.8 and out['spearman_ranking'] >= 0.9 and out['extremos_coincidem']:
            nivel = 'R2'
    if nivel is None:
        # R3 so com o ranking: mesma ordem relativa na maior parte dos pares de estados
        pares = [(i, j) for i in range(len(ufs)) for j in range(i + 1, len(ufs))]
        concord = np.mean([(r[i] - r[j]) > 0 for i, j in pares])       # ufs ja vem em ordem decrescente
        out['fracao_pares_concordantes'] = round(float(concord), 3)
        nivel = 'R3' if concord >= 0.7 else 'FALHA'
    out['nivel'] = nivel
    return out


if __name__ == '__main__':
    rep = le(sys.argv[1])
    p_ref = os.path.join(AQUI, 'referencia_valores.csv')
    ref = le(p_ref) if os.path.exists(p_ref) else None
    for k, v in verifica(rep, ref).items():
        print(f'{k}: {v}')
