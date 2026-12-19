"""Mapas (16 cm, Times New Roman). Requer geopandas.

Saidas em 10_figuras_tabelas/mapas/:
  m1_aesi_2018_2024_2035.png  - AESI por estado em 2018, 2024 e 2035 (cenario E0), mesma escala de cor
  m1_aesi_2018_2024_2035_siglas.png - o mesmo, so com as siglas (versao do artigo)
  m2_localizacao_curua_una.png - Amazonia Legal, Para e bacia do Curua-Una com a UHE
  m3_para_2035_cenarios.png   - posicao do Para em 2035: E0 x reposicao termica (SSP5-8.5)

Fontes de geometria (nao distribuidas aqui; pasta na variavel de ambiente AESI_GEO,
padrao dados_externos/geo na raiz do repositorio):
  BR_UF_2023/BR_UF_2023.shp                (IBGE, malha estadual 2023) - mapas m1 e m3
  bacia_delimitada_poligono.shp            (bacia do Curua-Una ate a UHE, do pre-processamento do MGB-IPH) - m2
  rio_curua_una.shp                        (BHO/ANA) - m2
  hidreeletrica_curua_una.shp              (localizacao da UHE) - m2
"""
import os

import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import pandas as pd  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
GEO = os.environ.get('AESI_GEO', os.path.join(RAIZ, 'dados_externos', 'geo'))
SAI = os.path.join(RAIZ, '10_figuras_tabelas', 'mapas')
UF_SHP = os.path.join(GEO, 'BR_UF_2023', 'BR_UF_2023.shp')
BACIA = os.path.join(GEO, 'bacia_delimitada_poligono.shp')
RIO = os.path.join(GEO, 'rio_curua_una.shp')
UHE = os.path.join(GEO, 'hidreeletrica_curua_una.shp')
HIST = os.path.join(RAIZ, '07_reproducao_historica', 'saidas', 'indice_historico_2012_2024.csv')
CEN = os.path.join(RAIZ, '08_cenarios_projecao', '03_indice_projetado', 'aesi_2035_cenarios.csv')

CM = 1 / 2.54
TINTA, TINTA_2, FORA, DENTRO = '#2b2b2b', '#6b6b6b', '#ecebe7', '#f6f5f2'
AML = ['RO', 'AC', 'AM', 'RR', 'PA', 'AP', 'TO', 'MA', 'MT']
CRS = 'EPSG:4674'
# deslocamento do rotulo (graus) para estados pequenos ou de forma irregular
DESLOC = {'AP': (1.6, 0.6), 'TO': (0.3, -0.8), 'MA': (0.4, -0.9), 'RO': (0.0, -0.3), 'AC': (0.3, 0.0)}
HALO = [pe.withStroke(linewidth=2.2, foreground='white')]
# escala continua de um so matiz (sequencial), de 0,30 a 0,70
CMAP = LinearSegmentedColormap.from_list('azul', plt.get_cmap('Blues')([i / 10 for i in range(2, 11)]))
NORM = Normalize(0.30, 0.70)
TICKS = [0.30, 0.40, 0.50, 0.60, 0.70]

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'savefig.dpi': 300})


def br(v, casas=2):
    return f'{v:.{casas}f}'.replace('.', ',')


def salva(fig, nome):
    fig.savefig(os.path.join(SAI, nome), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('mapa:', nome)


def base(ax, uf, ext=(-74.5, -41.3, -18.6, 5.6)):
    uf.plot(ax=ax, color=FORA, edgecolor='white', lw=0.4)
    ax.set_xlim(ext[0], ext[1]), ax.set_ylim(ext[2], ext[3])
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_edgecolor('#c9c8c2'), s.set_linewidth(0.6)


def rotulos(ax, g, col=None):
    # caixa branca semitransparente em vez de halo: com halo, a cor do estado aparecia entre as duas
    # linhas do rotulo como um tracinho escuro (corrigido em 05/12/2026)
    for _, r in g.iterrows():
        p = r.geometry.representative_point()
        dx, dy = DESLOC.get(r.SIGLA_UF, (0, 0))
        txt = r.SIGLA_UF if col is None else f'{r.SIGLA_UF}\n{br(r[col])}'
        ax.text(p.x + dx, p.y + dy, txt, ha='center', va='center', fontsize=6.6, color=TINTA, linespacing=0.95,
                bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='none', alpha=0.82))


def m1_aesi(uf, valores=True):
    h = pd.read_csv(HIST, sep=';')
    c = pd.read_csv(CEN, sep=';')
    v = pd.DataFrame({
        '2018': h[h.ano == 2018].set_index('uf').AESI_fixa,
        '2024': h[h.ano == 2024].set_index('uf').AESI_fixa,
        '2035': c[c.cenario == 'E0'].set_index('uf').AESI,
    })
    g = uf[uf.SIGLA_UF.isin(AML)].merge(v, left_on='SIGLA_UF', right_index=True)
    cmap, norm, limites = CMAP, NORM, TICKS
    fig, axs = plt.subplots(1, 3, figsize=(16 * CM, 6.3 * CM))
    for ax, ano, tit in zip(axs, ['2018', '2024', '2035'],
                            ['a) 2018 (reprodução)', 'b) 2024 (série histórica)', 'c) 2035 (cenário E0, PDE 2035)']):
        base(ax, uf)
        g.plot(ax=ax, column=ano, cmap=cmap, norm=norm, edgecolor='white', lw=0.6)
        rotulos(ax, g, ano if valores else None)
        ax.set_title(tit, fontsize=8.5, color=TINTA, loc='left')
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cb = fig.colorbar(sm, ax=axs, orientation='horizontal', fraction=0.05, pad=0.04, aspect=45,
                      ticks=limites)
    cb.ax.set_xticklabels([br(x) for x in limites], fontsize=7.5)
    cb.set_label('AESI (0 a 1; maior = mais sustentável)', fontsize=8)
    cb.outline.set_visible(False)
    # sem valores: versao do artigo, porque os numeros ja estao na tabela do AESI por estado
    salva(fig, 'm1_aesi_2018_2024_2035.png' if valores else 'm1_aesi_2018_2024_2035_siglas.png')


def m2_localizacao(uf):
    bacia = gpd.read_file(BACIA).to_crs(CRS)
    rio = gpd.read_file(RIO).to_crs(CRS)
    uhe = gpd.read_file(UHE).to_crs(CRS)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16 * CM, 7.6 * CM), gridspec_kw={'width_ratios': [1.35, 1]})
    base(a1, uf)
    uf[uf.SIGLA_UF.isin(AML)].plot(ax=a1, color=DENTRO, edgecolor='#a9a8a2', lw=0.5)
    uf[uf.SIGLA_UF == 'PA'].plot(ax=a1, color='#dbe8f8', edgecolor='#2a78d6', lw=0.9)
    bacia.plot(ax=a1, color='#eb6834', edgecolor='#b8481c', lw=0.5)
    for _, r in uf[uf.SIGLA_UF.isin(AML)].iterrows():
        p = r.geometry.representative_point()
        dx, dy = DESLOC.get(r.SIGLA_UF, (0, 0))
        a1.text(p.x + dx, p.y + dy, r.SIGLA_UF, ha='center', va='center', fontsize=7, color=TINTA_2)
    x0, y0, x1, y1 = bacia.total_bounds
    a1.add_patch(plt.Rectangle((x0 - 0.35, y0 - 0.35), x1 - x0 + 0.7, y1 - y0 + 0.7, fill=False,
                               ec=TINTA, lw=0.8))
    a1.set_title('a) Amazônia Legal (estados) e bacia do Curuá-Una', fontsize=8.5, color=TINTA, loc='left')
    a1.legend(handles=[Patch(fc=DENTRO, ec='#a9a8a2', label='estados da Amazônia Legal'),
                       Patch(fc='#dbe8f8', ec='#2a78d6', label='Pará'),
                       Patch(fc='#eb6834', ec='#b8481c', label='bacia do Curuá-Una')],
              loc='lower left', fontsize=6.8, frameon=True, framealpha=0.9, edgecolor='none')
    # painel b: a bacia
    uf[uf.SIGLA_UF == 'PA'].plot(ax=a2, color='#f3f2ee', edgecolor='#a9a8a2', lw=0.5)
    bacia.plot(ax=a2, color='#fbe1d6', edgecolor='#b8481c', lw=0.9)
    rio.plot(ax=a2, color='#2a78d6', lw=1.1)
    uhe.plot(ax=a2, color=TINTA, marker='^', markersize=40, zorder=5)
    ux, uy = uhe.geometry.iloc[0].x, uhe.geometry.iloc[0].y
    a2.annotate('UHE Curuá-Una', (ux, uy), xytext=(8, 4), textcoords='offset points', fontsize=7.5, color=TINTA)
    a2.set_xlim(x0 - 0.35, x1 + 0.35), a2.set_ylim(y0 - 0.35, y1 + 0.35)
    a2.tick_params(labelsize=6.5, colors=TINTA_2)
    a2.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{abs(v):.1f}°O'.replace('.', ',')))
    a2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{abs(v):.1f}°S'.replace('.', ',')))
    for s in a2.spines.values():
        s.set_edgecolor(TINTA), s.set_linewidth(0.8)
    a2.set_title('b) Bacia até a UHE (modelo MGB-IPH)', fontsize=8.5, color=TINTA, loc='left')
    a2.legend(handles=[Patch(fc='#fbe1d6', ec='#b8481c', label='bacia'),
                       Line2D([], [], color='#2a78d6', lw=1.1, label='rio Curuá-Una'),
                       Line2D([], [], color=TINTA, marker='^', lw=0, label='UHE Curuá-Una')],
              loc='lower left', fontsize=6.8, frameon=True, framealpha=0.9, edgecolor='none')
    a2.set_aspect('equal')
    salva(fig, 'm2_localizacao_curua_una.png')


def m3_para(uf):
    c = pd.read_csv(CEN, sep=';')
    v = pd.DataFrame({'E0': c[c.cenario == 'E0'].set_index('uf').AESI,
                      'H': c[c.cenario == 'E0-H585-b'].set_index('uf').AESI})
    v['pos_E0'] = v.E0.rank(ascending=False).astype(int)
    v['pos_H'] = v.H.rank(ascending=False).astype(int)
    g = uf[uf.SIGLA_UF.isin(AML)].merge(v, left_on='SIGLA_UF', right_index=True)
    cmap, norm, limites = CMAP, NORM, TICKS
    fig, axs = plt.subplots(1, 2, figsize=(16 * CM, 6.8 * CM))
    for ax, col, pos, tit in zip(axs, ['E0', 'H'], ['pos_E0', 'pos_H'],
                                 ['a) 2035, cenário E0 (sem restrição)', 'b) 2035, Pará com SSP5-8.5 e reposição a gás']):
        base(ax, uf)
        g.plot(ax=ax, column=col, cmap=cmap, norm=norm, edgecolor='white', lw=0.6)
        g[g.SIGLA_UF == 'PA'].plot(ax=ax, facecolor='none', edgecolor='#eb6834', lw=1.6)
        for _, r in g.iterrows():
            p = r.geometry.representative_point()
            dx, dy = DESLOC.get(r.SIGLA_UF, (0, 0))
            ax.text(p.x + dx, p.y + dy, f'{r.SIGLA_UF} {r[pos]}º\n{br(r[col])}', ha='center', va='center',
                    fontsize=6.4, color=TINTA, linespacing=0.9, path_effects=HALO)
        ax.set_title(tit, fontsize=8.5, color=TINTA, loc='left')
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cb = fig.colorbar(sm, ax=axs, orientation='horizontal', fraction=0.05, pad=0.04, aspect=45, ticks=limites)
    cb.ax.set_xticklabels([br(x) for x in limites], fontsize=7.5)
    cb.set_label('AESI; o número após a sigla é a posição no ranking', fontsize=8)
    cb.outline.set_visible(False)
    salva(fig, 'm3_para_2035_cenarios.png')


if __name__ == '__main__':
    os.makedirs(SAI, exist_ok=True)
    uf = gpd.read_file(UF_SHP).to_crs(CRS)
    m1_aesi(uf)
    m1_aesi(uf, valores=False)
    m2_localizacao(uf)
    m3_para(uf)
