"""Figura das funcoes de pertinencia do AESI (16 cm, Times New Roman).

Le os termos de 06_sistema_fuzzy/regras/muniz_2024.json: a) entradas e saidas da 1a etapa
(3 termos); b) saida da 2a etapa, o AESI (5 termos).

Saida em 10_figuras_tabelas/graficos/fig_funcoes_pertinencia.png
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import numpy as np  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SAI = os.path.join(RAIZ, '10_figuras_tabelas', 'graficos')
CFG = os.path.join(RAIZ, '06_sistema_fuzzy', 'regras', 'muniz_2024.json')

CM = 1 / 2.54
VIRGULA = FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ','))
TINTA, TINTA_2, GRADE = '#2b2b2b', '#6b6b6b', '#e4e4e0'
# Paleta categorica de referencia, slots 1-5 em ordem fixa; tracejados como segunda codificacao.
CORES = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4']
TRACOS = ['-', '--', '-.', ':', (0, (5, 1, 1, 1))]
ROTULOS = {'fraco': 'Fraco', 'medio': 'Médio', 'forte': 'Forte', 'pessimo': 'Péssimo',
           'ruim': 'Ruim', 'regular': 'Regular', 'bom': 'Bom', 'excelente': 'Excelente'}

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'axes.edgecolor': TINTA_2,
                     'axes.labelcolor': TINTA, 'xtick.color': TINTA_2, 'ytick.color': TINTA_2,
                     'axes.spines.top': False, 'axes.spines.right': False})


def tri(x, a, b, c):
    esq = np.where(b > a, (x - a) / (b - a + 1e-12), 1.0)
    dir_ = np.where(c > b, (c - x) / (c - b + 1e-12), 1.0)
    return np.clip(np.minimum(np.where(x < b, esq, 1.0), np.where(x > b, dir_, 1.0)), 0, 1)


def termos(var):
    """[(nome, (a, b, c))] de uma variavel do JSON; os termos sao {"nome": ["tri", [a, b, c]]}."""
    return [(k, tuple(p)) for k, (forma, p) in var['termos'].items() if forma == 'tri']


def painel(ax, var, titulo):
    x = np.linspace(0, 1, 501)
    for k, (nome, p) in enumerate(termos(var)):
        ax.plot(x, tri(x, *p), color=CORES[k], ls=TRACOS[k], lw=1.6)
        # rotulo direto no pico, em tinta de texto (a cor fica so na linha)
        ha = 'left' if p[1] == 0 else ('right' if p[1] == 1 else 'center')
        ax.text(p[1], 1.07, ROTULOS.get(nome, nome), ha=ha, va='bottom', fontsize=8, color=TINTA)
    ax.set_title(titulo, fontsize=9, color=TINTA, loc='left', pad=10)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.18)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xlabel('Valor normalizado')
    ax.grid(axis='y', color=GRADE, lw=0.6)
    ax.xaxis.set_major_formatter(VIRGULA)
    ax.yaxis.set_major_formatter(VIRGULA)


def main():
    with open(CFG, encoding='utf-8') as f:
        cfg = json.load(f)
    fig, axs = plt.subplots(1, 2, figsize=(16 * CM, 6.5 * CM), sharey=True)
    primeira = cfg['subsistemas'][0]
    final = next(s for s in cfg['subsistemas'] if s['saida']['nome'] == cfg['saida_final'])
    painel(axs[0], next(iter(primeira['entradas'].values())), 'a) Entradas e subíndices (1ª etapa)')
    painel(axs[1], final['saida'], 'b) AESI (saída da 2ª etapa)')
    axs[0].set_ylabel('Pertinência')
    fig.tight_layout()
    os.makedirs(SAI, exist_ok=True)
    fig.savefig(os.path.join(SAI, 'fig_funcoes_pertinencia.png'), dpi=300)
    plt.close(fig)
    print('figura em', SAI)


if __name__ == '__main__':
    main()
