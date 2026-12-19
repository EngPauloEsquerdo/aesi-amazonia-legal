"""Figuras complementares (16 cm, Times New Roman).

Saidas em 10_figuras_tabelas/graficos/guia/:
  g1_fluxo_trabalho.png        - fluxograma: dados -> fuzzy -> indice; hidrologia -> fator f -> cenarios
  g2_reproducao_2018.png       - AESI publicado x reproduzido (12 unidades)
  g3_indicadores_2018.png      - mapa de calor dos 10 indicadores normalizados em 2018
  g4_ons_curua_una.png         - vazao afluente e turbinada anuais da UHE Curua-Una (ONS)
  g5_fator_hidrico.png         - fator de energia geravel por GCM, SSP e janela
  g6_ranking_2024_2035.png     - AESI 2024 x 2035 (E0) por estado
  g7_sensibilidade_2035.png    - AESI 2035 (E0) nas variantes de metodo (sem MOM)
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SAI = os.path.join(RAIZ, '10_figuras_tabelas', 'graficos', 'guia')
REP = os.path.join(RAIZ, '07_reproducao_historica', 'saidas')
HIST = os.path.join(REP, 'indice_historico_2012_2024.csv')
CEN = os.path.join(RAIZ, '08_cenarios_projecao', '03_indice_projetado', 'aesi_2035_cenarios.csv')
SENS = os.path.join(RAIZ, '09_sensibilidade_incertezas', 'saidas', 'sensibilidade_aesi_2035.csv')
HID = os.path.join(RAIZ, '05_hidrologia_curua_una', 'saidas')

CM = 1 / 2.54
VIRG = FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ','))
TINTA, TINTA_2, GRADE, SUPERF = '#2b2b2b', '#6b6b6b', '#e4e4e0', '#fcfcfb'
# Paleta categorica de referencia (dataviz), slots em ordem fixa.
AZUL, LARANJA, VERDE_AQUA, AMARELO = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'
UFS = ['RO', 'AC', 'AM', 'RR', 'PA', 'AP', 'TO', 'MA', 'MT']
NOMES = {'RO': 'Rondônia', 'AC': 'Acre', 'AM': 'Amazonas', 'RR': 'Roraima', 'PA': 'Pará',
         'AP': 'Amapá', 'TO': 'Tocantins', 'MA': 'Maranhão', 'MT': 'Mato Grosso'}

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'axes.edgecolor': TINTA_2,
                     'axes.labelcolor': TINTA, 'xtick.color': TINTA_2, 'ytick.color': TINTA_2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 300})


def br(v, casas=2):
    return f'{v:.{casas}f}'.replace('.', ',')


def salva(fig, nome):
    fig.savefig(os.path.join(SAI, nome), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('figura:', nome)


def caixa(ax, x, y, w, h, texto, cor, negrito=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.01,rounding_size=0.015',
                                fc=cor, ec=TINTA_2, lw=0.8))
    ax.text(x + w / 2, y + h / 2, texto, ha='center', va='center', fontsize=7.3, color=TINTA,
            fontweight='bold' if negrito else 'normal')


def seta(ax, a, b):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=9, lw=0.9, color=TINTA_2))


def g1_fluxo():
    # caixas e setas por coordenadas calculadas: as setas comecam e terminam na borda da caixa,
    # sem passar por cima do texto (corrigido em 05/12/2026)
    fig, ax = plt.subplots(figsize=(16 * CM, 9.0 * CM))
    ax.set_xlim(-0.012, 1.012), ax.set_ylim(0, 1), ax.axis('off')
    claro_r, claro_a, claro_c = '#dbe8f8', '#fde3d7', '#d5f2e7'
    w, h, gap = 0.225, 0.19, 0.0333
    xs = [i * (w + gap) for i in range(4)]
    y1, y2, y3 = 0.76, 0.47, 0.15
    caixas = {
        'dados': (xs[0], y1, 'Dados oficiais\nEPE, IBGE, Ipeadata,\nSEEG, ANEEL, ANA', claro_a),
        'ind': (xs[1], y1, '10 indicadores\npor estado\n2012–2024', claro_a),
        'norm': (xs[2], y1, 'Normalização\nmín.–máx.\n(limites de 2018)', claro_a),
        'fz1': (xs[3], y1, '1ª etapa fuzzy\n5 dimensões\n(TEC, ECO, SOC,\nENV, INS)', claro_r),
        'fz2': (xs[3], y2, '2ª etapa fuzzy\n(pesos calibrados)', claro_r),
        'aesi': (xs[2], y2, 'AESI\n0 a 1', '#ffffff'),
        'cen': (xs[1], y2, 'Cenários 2035\nPDE 2035 + IBGE\n(E0 e variantes)', claro_c),
        'sens': (xs[0], y2, 'Sensibilidade\nmétodo e cenário', claro_c),
        'mgb': (xs[0], y3, 'MGB-IPH Curuá-Una\n(calibrado com\nchuva CHIRPS)', claro_c),
        'cmip': (xs[1], y3, '18 rodadas CMIP6\n3 GCM × 2 SSP\n× 3 janelas', claro_c),
        'fat': (xs[2], y3, 'Fator f de energia\ngerável da UHE\n(2021–2040)', claro_c),
    }
    for k, (x, y, txt, cor) in caixas.items():
        caixa(ax, x, y, w, h, txt, cor, negrito=(k == 'aesi'))
    e = 0.008

    def lado(k, onde):
        x, y = caixas[k][:2]
        return {'d': (x + w + e, y + h / 2), 'e': (x - e, y + h / 2),
                'b': (x + w / 2, y - e), 'c': (x + w / 2, y + h + e)}[onde]
    for a, b in [(('dados', 'd'), ('ind', 'e')), (('ind', 'd'), ('norm', 'e')), (('norm', 'd'), ('fz1', 'e')),
                 (('fz1', 'b'), ('fz2', 'c')), (('fz2', 'e'), ('aesi', 'd')), (('aesi', 'e'), ('cen', 'd')),
                 (('cen', 'e'), ('sens', 'd')), (('mgb', 'd'), ('cmip', 'e')), (('cmip', 'd'), ('fat', 'e'))]:
        seta(ax, lado(*a), lado(*b))
    # fator f -> cenarios: sai do topo do fator e entra na base dos cenarios
    xf, yf = caixas['fat'][:2]
    xc, yc = caixas['cen'][:2]
    seta(ax, (xf + 0.25 * w, yf + h + e), (xc + 0.75 * w, yc - e))
    for x, cor, rot in [(0.0, claro_r, 'Reprodução de Muniz et al. (2024)'),
                        (0.40, claro_a, 'Adaptação'), (0.60, claro_c, 'Contribuição deste trabalho')]:
        ax.add_patch(FancyBboxPatch((x, 0.015), 0.025, 0.04, boxstyle='round,pad=0.003', fc=cor, ec=TINTA_2,
                                    lw=0.6))
        ax.text(x + 0.035, 0.035, rot, va='center', fontsize=8, color=TINTA)
    salva(fig, 'g1_fluxo_trabalho.png')


def g2_reproducao():
    t = pd.read_csv(os.path.join(REP, 'comparacao_tabela7.csv'), sep=';')
    t['dif'] = t.AESI_rep - t.AESI_pub
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16 * CM, 7 * CM), gridspec_kw={'width_ratios': [1.1, 1]})
    a1.plot([0.3, 0.75], [0.3, 0.75], color=GRADE, lw=1.5, zorder=1)
    a1.scatter(t.AESI_pub, t.AESI_rep, s=28, color=AZUL, edgecolor='white', lw=1, zorder=3)
    desloc = {'RR': (-14, 4), 'BR': (5, -7), 'NORTE': (5, -12), 'AML': (-22, 4), 'RO': (5, -2), 'PA': (5, -7)}
    for _, r in t.iterrows():
        a1.annotate(r.sigla, (r.AESI_pub, r.AESI_rep), xytext=desloc.get(r.sigla, (5, -3)),
                    textcoords='offset points', fontsize=7, color=TINTA_2)
    a1.set(xlabel='AESI publicado (Tabela 7 do artigo)', ylabel='AESI reproduzido', xlim=(0.3, 0.75), ylim=(0.3, 0.75))
    a1.xaxis.set_major_formatter(VIRG), a1.yaxis.set_major_formatter(VIRG)
    a1.set_title('a) Publicado × reproduzido', fontsize=9, loc='left', color=TINTA)
    o = t.sort_values('dif')
    a2.barh(o.sigla, o.dif * 1e4, color=AZUL, height=0.6)
    a2.axvline(0, color=TINTA_2, lw=0.8)
    a2.set(xlabel='Diferença (× 10⁻⁴)', xlim=(-6, 6))
    a2.axvspan(-5, 5, color=GRADE, alpha=0.5, zorder=0)
    a2.text(-5.8, -1.2, 'faixa cinza: tolerância R1 (±5 × 10⁻⁴)', fontsize=7, color=TINTA_2)
    a2.set_title('b) Diferença por unidade', fontsize=9, loc='left', color=TINTA)
    fig.tight_layout()
    salva(fig, 'g2_reproducao_2018.png')


def g3_indicadores():
    n = pd.read_csv(os.path.join(REP, 'indicadores_normalizados_2018.csv'), sep=';').set_index('sigla').loc[UFS]
    fig, ax = plt.subplots(figsize=(16 * CM, 7.5 * CM))
    im = ax.imshow(n.values, cmap='Blues', vmin=0, vmax=1, aspect='auto')
    ax.set_xticks(range(n.shape[1]), n.columns), ax.set_yticks(range(len(UFS)), [NOMES[u] for u in UFS])
    for i in range(n.shape[0]):
        for j in range(n.shape[1]):
            v = n.values[i, j]
            ax.text(j, i, br(v), ha='center', va='center', fontsize=7, color='white' if v > 0.6 else TINTA)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.ax.yaxis.set_major_formatter(VIRG), cb.outline.set_visible(False)
    cb.set_label('valor normalizado (1 = melhor)', fontsize=8)
    salva(fig, 'g3_indicadores_2018.png')


def g4_ons():
    a = pd.read_csv(os.path.join(HID, 'ons_curua_una_anual.csv'), sep=';')
    a = a[a.dias >= 300]
    fig, ax = plt.subplots(figsize=(16 * CM, 6.5 * CM))
    ax.plot(a.ano, a.Q_afl_media, color=AZUL, lw=2, marker='o', ms=3.5, label='vazão afluente média')
    ax.plot(a.ano, a.Q_turb_media, color=LARANJA, lw=2, marker='s', ms=3.5, label='vazão turbinada média')
    ax.step([1999.5, 2021.5, 2025.5], [184.1, 262.5, 262.5], where='post', color=TINTA_2, lw=1, ls='--')
    ax.text(2009.3, 188, 'capacidade: 184 m³/s (3 unidades)', fontsize=7, color=TINTA_2)
    ax.text(2021.9, 207, '262 m³/s (4 unidades)', fontsize=7, color=TINTA_2)
    ax.set(ylabel='m³/s', xlim=(1999.5, 2025.5), ylim=(0, None))
    ax.grid(axis='y', color=GRADE, lw=0.6), ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc='lower left', ncol=2)
    salva(fig, 'g4_ons_curua_una.png')


def g5_fator():
    f = pd.read_csv(os.path.join(HID, 'fator_restricao_hidrica.csv'), sep=';')
    janelas = [('proximo_2021_2040', '2021–2040'), ('medio_2041_2060', '2041–2060'), ('distante_2081_2100', '2081–2100')]
    modelos = [('ACCESS-CM2', AZUL, 'o'), ('MPI-ESM1-2-HR', LARANJA, 's'), ('MRI-ESM2-0', VERDE_AQUA, '^')]
    fig, axs = plt.subplots(1, 2, figsize=(16 * CM, 7.0 * CM), sharey=True)
    for ax, (ssp, rot) in zip(axs, [('ssp245', 'SSP2-4.5'), ('ssp585', 'SSP5-8.5')]):
        for k, (mod, cor, mk) in enumerate(modelos):
            s = f[(f.ssp == ssp) & (f.modelo == mod)].set_index('janela')
            x = np.arange(3) + (k - 1) * 0.18
            ax.scatter(x, [s.loc[j, 'f_energia_4_unidades_43MW'] for j, _ in janelas], s=30, color=cor,
                       marker=mk, edgecolor='white', lw=1, zorder=3, label=mod)
        med = [f[(f.ssp == ssp) & (f.janela == j)].f_energia_4_unidades_43MW.mean() for j, _ in janelas]
        # media como traco curto, sem linha ligando as janelas, e valor a direita dos marcadores:
        # a linha e o rotulo cruzavam os pontos dos modelos (corrigido em 05/12/2026)
        ax.hlines(med, np.arange(3) - 0.27, np.arange(3) + 0.27, color=TINTA, lw=1.4, zorder=2,
                  label='média dos 3 GCM')
        for i, m in enumerate(med):
            ax.text(i + 0.31, m, br(m), fontsize=7.5, va='center', ha='left', color=TINTA)
        ax.axhline(1, color=TINTA_2, lw=0.8, ls='--')
        ax.set_xticks(range(3), [r for _, r in janelas]), ax.set_title(rot, fontsize=9, color=TINTA)
        ax.yaxis.set_major_formatter(VIRG), ax.grid(axis='y', color=GRADE, lw=0.6), ax.set_axisbelow(True)
        ax.set_xlim(-0.45, 2.75)
    axs[0].set_ylabel('f = energia futura / linha de base')
    axs[0].set_ylim(0.2, 1.08)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    hs, ls = axs[1].get_legend_handles_labels()
    fig.legend(hs, ls, frameon=False, fontsize=7.5, loc='lower center', ncol=4, bbox_to_anchor=(0.5, 0.0))
    salva(fig, 'g5_fator_hidrico.png')


def g6_ranking():
    h = pd.read_csv(HIST, sep=';')
    c = pd.read_csv(CEN, sep=';')
    v24 = h[h.ano == 2024].set_index('uf').AESI_fixa
    v35 = c[c.cenario == 'E0'].set_index('uf').AESI
    v35b = c[c.cenario == 'E0-H585-b'].set_index('uf').AESI
    ordem = v35.sort_values().index
    fig, ax = plt.subplots(figsize=(16 * CM, 7.5 * CM))
    y = np.arange(len(ordem))
    for i, u in enumerate(ordem):
        ax.plot([v24[u], v35[u]], [i, i], color=GRADE, lw=3, zorder=1, solid_capstyle='round')
    ax.scatter(v24[ordem], y, s=34, color=AZUL, edgecolor='white', lw=1, zorder=3, label='2024 (histórico)')
    ax.scatter(v35[ordem], y, s=34, color=LARANJA, marker='s', edgecolor='white', lw=1, zorder=3,
               label='2035, cenário E0 (PDE 2035)')
    ax.scatter([v35b['PA']], [list(ordem).index('PA')], s=40, color=VERDE_AQUA, marker='^', edgecolor='white',
               lw=1, zorder=4, label='2035, PA com SSP5-8.5 e reposição térmica')
    ax.set_yticks(y, [NOMES[u] for u in ordem])
    ax.set(xlabel='AESI', xlim=(0.45, 0.72))
    ax.xaxis.set_major_formatter(VIRG), ax.grid(axis='x', color=GRADE, lw=0.6), ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5, loc='lower right')
    salva(fig, 'g6_ranking_2024_2035.png')


def g7_sensibilidade():
    s = pd.read_csv(SENS, sep=';')
    s = s[s.cenario == 'E0']
    princ = s[s.variante == 'principal'].set_index('uf').AESI
    ordem = princ.sort_values().index
    variantes = [('pesos_iguais', 'pesos iguais na 2ª etapa', AZUL, 'o'),
                 ('pesos_alternativos', '2º melhor ajuste de pesos', LARANJA, 's'),
                 ('bissetriz', 'defuzzificação pela bissetriz', VERDE_AQUA, '^'),
                 ('limites_painel', 'limites do painel 2012–2024', AMARELO, 'D')]
    fig, ax = plt.subplots(figsize=(16 * CM, 8 * CM))
    y = np.arange(len(ordem))
    todos = s[s.variante.isin([v for v, *_ in variantes] + ['principal'])]
    for i, u in enumerate(ordem):
        v = todos[todos.uf == u].AESI
        ax.plot([v.min(), v.max()], [i, i], color=GRADE, lw=4, zorder=1, solid_capstyle='round')
    for k, (var, rot, cor, mk) in enumerate(variantes):
        v = s[s.variante == var].set_index('uf').AESI
        ax.scatter(v[ordem], y + (k - 1.5) * 0.15, s=20, color=cor, marker=mk, edgecolor='white', lw=0.8,
                   zorder=3, label=rot)
    # configuracao principal atras dos marcadores: quando uma variante da o mesmo valor (2o ajuste de pesos
    # em AC, MA e RR), o marcador dela continua visivel sobre o traco (corrigido em 05/12/2026)
    ax.scatter(princ[ordem], y, s=150, color=TINTA, marker='|', lw=1.6, zorder=2, label='configuração principal')
    ax.set_yticks(y, [NOMES[u] for u in ordem])
    ax.set(xlabel='AESI em 2035 (cenário E0)')
    ax.xaxis.set_major_formatter(VIRG), ax.grid(axis='x', color=GRADE, lw=0.6), ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.3, loc='upper center', bbox_to_anchor=(0.45, -0.16), ncol=3)
    salva(fig, 'g7_sensibilidade_2035.png')


if __name__ == '__main__':
    os.makedirs(SAI, exist_ok=True)
    g1_fluxo()
    g2_reproducao()
    g3_indicadores()
    g4_ons()
    g5_fator()
    g6_ranking()
    g7_sensibilidade()
