"""Figuras do AESI: serie historica 2012-2024 e cenarios 2035 (16 cm, Times New Roman).

Saidas em 10_figuras_tabelas/graficos/:
  fig_aesi_historico_cenarios_2035.png  - um painel por UF: linha historica + pontos 2035
  fig_aesi_PA_2035_cenarios.png         - Para: AESI 2035 por cenario, com a faixa dos 3 GCM
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import pandas as pd  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SAI = os.path.join(RAIZ, '10_figuras_tabelas', 'graficos')
HIST = os.path.join(RAIZ, '07_reproducao_historica', 'saidas', 'indice_historico_2012_2024.csv')
CEN = os.path.join(RAIZ, '08_cenarios_projecao', '03_indice_projetado', 'aesi_2035_cenarios.csv')
SENS = os.path.join(RAIZ, '09_sensibilidade_incertezas', 'saidas', 'sensibilidade_aesi_2035.csv')

CM = 1 / 2.54
VIRGULA = FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ','))
TINTA, TINTA_2, GRADE = '#2b2b2b', '#6b6b6b', '#e4e4e0'
# Paleta categorica de referencia, slots 1-4 em ordem fixa; formas como segunda codificacao.
CENARIOS = [('E0', 'E0 (sem restrição)', '#2a78d6', 'o'),
            ('E0-H245-a', 'SSP2-4.5, sem reposição', '#eb6834', 's'),
            ('E0-H245-b', 'SSP2-4.5, reposição térmica', '#1baf7a', '^'),
            ('E0-H585-b', 'SSP5-8.5, reposição térmica', '#eda100', 'D')]
NOMES = {'RO': 'Rondônia', 'AC': 'Acre', 'AM': 'Amazonas', 'RR': 'Roraima', 'PA': 'Pará',
         'AP': 'Amapá', 'TO': 'Tocantins', 'MA': 'Maranhão', 'MT': 'Mato Grosso'}

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'axes.edgecolor': TINTA_2,
                     'axes.labelcolor': TINTA, 'xtick.color': TINTA_2, 'ytick.color': TINTA_2,
                     'axes.spines.top': False, 'axes.spines.right': False})


def fig_paineis(h, c):
    ordem = c[c.cenario == 'E0'].sort_values('AESI', ascending=False).uf.tolist()
    fig, axs = plt.subplots(3, 3, figsize=(16 * CM, 14 * CM), sharex=True, sharey=True)
    for ax, u in zip(axs.flat, ordem):
        s = h[h.uf == u].sort_values('ano')
        ax.plot(s.ano, s.AESI_fixa, color=TINTA, lw=1.4)
        ax.plot([2024, 2035], [s.AESI_fixa.iloc[-1], c[(c.uf == u) & (c.cenario == 'E0')].AESI.iloc[0]],
                color=TINTA_2, lw=0.8, ls=(0, (2, 2)))
        for k, (cod, _, cor, m) in enumerate(CENARIOS):
            y = c[(c.uf == u) & (c.cenario == cod)].AESI.iloc[0]
            ax.plot(2035 + (k - 1.5) * 0.9, y, m, color=cor, ms=5, mec='white', mew=0.6)
        ax.set_title(NOMES[u], fontsize=9, color=TINTA, pad=3)
        ax.grid(axis='y', color=GRADE, lw=0.6)
        ax.set_ylim(0.3, 0.75)
        ax.set_xticks([2012, 2018, 2024, 2035])
        ax.yaxis.set_major_formatter(VIRGULA)
    for ax in axs[:, 0]:
        ax.set_ylabel('AESI')
    alcas = [plt.Line2D([], [], color=TINTA, lw=1.4, label='Histórico (limites de 2018)')]
    alcas += [plt.Line2D([], [], ls='', marker=m, color=cor, ms=5, label=r) for _, r, cor, m in CENARIOS]
    fig.legend(handles=alcas, loc='upper center', ncol=3, frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(os.path.join(SAI, 'fig_aesi_historico_cenarios_2035.png'), dpi=300)
    plt.close(fig)


def fig_para(c, sens):
    pa = sens[(sens.uf == 'PA') & sens.variante.isin(['principal', 'f_min', 'f_max'])]
    fig, ax = plt.subplots(figsize=(16 * CM, 6 * CM))
    cods = ['E0', 'E0-H245-a', 'E0-H245-b', 'E0-H585-a', 'E0-H585-b']
    rot = {'E0': 'E0 (sem restrição)', 'E0-H245-a': 'SSP2-4.5, sem reposição',
           'E0-H245-b': 'SSP2-4.5, reposição térmica', 'E0-H585-a': 'SSP5-8.5, sem reposição',
           'E0-H585-b': 'SSP5-8.5, reposição térmica'}
    for i, cod in enumerate(cods):
        g = pa[pa.cenario == cod]
        y0 = g[g.variante == 'principal'].AESI.iloc[0]
        lo, hi = g.AESI.min(), g.AESI.max()
        ax.plot([lo, hi], [i, i], color=TINTA_2, lw=2, solid_capstyle='round')
        ax.plot(y0, i, 'o', color='#2a78d6', ms=7, mec='white', mew=0.8)
        ax.text(hi + 0.004, i, f'{y0:.3f}'.replace('.', ','), va='center', fontsize=8, color=TINTA)
    ax.set_yticks(range(len(cods)), [rot[k] for k in cods])
    ax.invert_yaxis()
    ax.set_xlabel('AESI 2035 do Pará (ponto: média dos 3 GCM; traço: faixa entre GCM)')
    ax.grid(axis='x', color=GRADE, lw=0.6)
    ax.set_xlim(0.5, 0.7)
    ax.xaxis.set_major_formatter(VIRGULA)
    fig.tight_layout()
    fig.savefig(os.path.join(SAI, 'fig_aesi_PA_2035_cenarios.png'), dpi=300)
    plt.close(fig)


def main():
    os.makedirs(SAI, exist_ok=True)
    h, c, s = (pd.read_csv(p, sep=';') for p in (HIST, CEN, SENS))
    fig_paineis(h, c)
    fig_para(c, s)
    print('figuras em', SAI)


if __name__ == '__main__':
    main()
