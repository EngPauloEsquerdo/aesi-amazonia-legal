"""Gera 06_sistema_fuzzy/regras/muniz_2024.json, a configuracao do indice AESI
de Muniz et al. (2024, JIFS 46(1):2433-2446) para o motor fuzzy_mamdani.py.

O artigo publica (P) e a reproducao deduziu (D) o seguinte:
- P: arquitetura em duas etapas (5 FIS de 2 entradas -> subindices; 1 FIS de
  5 entradas -> AESI), Mamdani, Matlab (Fig. 2, sec. 4.4).
- P: termos e faixas da Tabela 6; a Fig. 3 mostra que a saida do AESI e
  triangular. D: entradas e saidas da 1a etapa tambem triangulares; centroide
  com 101 pontos (padrao do Matlab). Os extremos da Tabela 7 (0,837 e 0,163)
  sao exatamente o centroide discreto de tri(0.5,1,1) e de tri(0,0,0.5).
- P: 9 regras por FIS da 1a etapa, com pesos iguais. D: o consequente e a soma
  dos niveis (Fraco=0, Medio=1, Forte=2) das duas entradas: soma <= 1 -> Fraco,
  2 -> Medio, >= 3 -> Forte. Oito das nove celulas sao identificadas pelos dados
  em cada dimensao; a nona (nunca disparada em 2018) foi preenchida por simetria.
- P: 243 regras (3^5) e pesos dos especialistas para os subindices, sem os
  valores. D (calibrado na Tabela 7, ver 07_reproducao_historica): consequente
  pela media ponderada dos niveis, s = sum(w*nivel)/2, com pesos TEC 0,3,
  ECO 0,2, SOC 0,2, ENV 0,2, INS 0,1, e cortes 0,25 / 0,4375 / 0,625 / 0,8125
  entre Pessimo, Ruim, Regular, Bom e Excelente.

Uso: python gera_config_muniz_2024.py
"""
import itertools
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(os.path.dirname(AQUI), 'regras', 'muniz_2024.json')

TERMOS_3 = {'fraco': ['tri', [0.0, 0.0, 0.5]],
            'medio': ['tri', [0.0, 0.5, 1.0]],
            'forte': ['tri', [0.5, 1.0, 1.0]]}
TERMOS_5 = {'pessimo': ['tri', [0.0, 0.0, 0.25]],
            'ruim': ['tri', [0.0, 0.25, 0.5]],
            'regular': ['tri', [0.25, 0.5, 0.75]],
            'bom': ['tri', [0.5, 0.75, 1.0]],
            'excelente': ['tri', [0.75, 1.0, 1.0]]}
NIVEIS = ['fraco', 'medio', 'forte']

DIMENSOES = {'TEC': ('TEC1', 'TEC2'), 'ECO': ('ECO1', 'ECO2'), 'SOC': ('SOC1', 'SOC2'),
             'ENV': ('ENV1', 'ENV2'), 'INS': ('INS1', 'INS2')}
# Pesos em decimos e cortes em dezesseis avos, para comparar sem erro de ponto flutuante.
PESOS_10 = {'TEC': 3, 'ECO': 2, 'SOC': 2, 'ENV': 2, 'INS': 1}
CORTES_16 = [4, 7, 10, 13]
CLASSES_5 = ['pessimo', 'ruim', 'regular', 'bom', 'excelente']


def consequente_1a(n1, n2):
    s = n1 + n2
    return 'fraco' if s <= 1 else ('medio' if s == 2 else 'forte')


def consequente_2a(niveis):
    # s = soma(w10 * nivel) / 20; classe = numero de cortes c/16 com s >= c/16
    soma = sum(PESOS_10[d] * n for d, n in niveis.items())      # s = soma / 20
    return CLASSES_5[sum(soma * 16 >= c * 20 for c in CORTES_16)]


def gera():
    subs = []
    for dim, (a, b) in DIMENSOES.items():
        regras = [{'se': {a: NIVEIS[i], b: NIVEIS[j]}, 'entao': consequente_1a(i, j)}
                  for i, j in itertools.product(range(3), repeat=2)]
        subs.append({'nome': dim,
                     'entradas': {a: {'universo': [0, 1], 'termos': TERMOS_3},
                                  b: {'universo': [0, 1], 'termos': TERMOS_3}},
                     'saida': {'nome': dim, 'universo': [0, 1], 'termos': TERMOS_3},
                     'regras': regras})
    dims = list(DIMENSOES)
    regras = []
    for comb in itertools.product(range(3), repeat=5):
        niveis = dict(zip(dims, comb))
        regras.append({'se': {d: NIVEIS[n] for d, n in niveis.items()},
                       'entao': consequente_2a(niveis)})
    subs.append({'nome': 'AESI',
                 'entradas': {d: {'universo': [0, 1], 'termos': TERMOS_3} for d in dims},
                 'saida': {'nome': 'AESI', 'universo': [0, 1], 'termos': TERMOS_5},
                 'regras': regras})
    return {
        '_fonte': 'Muniz et al. (2024), JIFS 46(1):2433-2446, DOI 10.3233/JIFS-235750',
        '_gerado_por': '06_sistema_fuzzy/scripts/gera_config_muniz_2024.py',
        '_status': {
            'publicado': 'arquitetura, Mamdani, termos e faixas (Tab. 6), saida triangular do AESI (Fig. 3), 9 e 243 regras',
            'deduzido_1a_etapa': 'regra da soma dos niveis; 8 de 9 celulas identificadas por dimensao, a 9a por simetria',
            'calibrado_2a_etapa': 'pesos TEC .3 ECO .2 SOC .2 ENV .2 INS .1 e cortes .25/.4375/.625/.8125 ajustados a Tabela 7',
            'normalizacao': 'min-max entre as unidades do ano (nao as faixas da Tab. 5); ver normalizacao abaixo'},
        'normalizacao': {
            'metodo': 'min-max entre as unidades avaliadas (Brasil, Norte, Amazonia Legal e 9 UF); 1 = melhor',
            'polaridade': {'TEC1': '-', 'TEC2': '+', 'ECO1': '-', 'ECO2': '+', 'SOC1': '+', 'SOC2': '-',
                           'ENV1': '-', 'ENV2': '-', 'INS1': '+', 'INS2': '+'}},
        'pesos_2a_etapa': {d: PESOS_10[d] / 10 for d in dims},
        'cortes_2a_etapa': [c / 16 for c in CORTES_16],
        'operadores': {'e': 'min', 'ou': 'max', 'implicacao': 'min', 'agregacao': 'max',
                       'defuzzificacao': 'centroide', 'pontos': 101},
        'subsistemas': subs,
        'saida_final': 'AESI',
    }


if __name__ == '__main__':
    cfg = gera()
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    n = sum(len(s['regras']) for s in cfg['subsistemas'])
    print(f'{SAIDA}: {len(cfg["subsistemas"])} subsistemas, {n} regras')
