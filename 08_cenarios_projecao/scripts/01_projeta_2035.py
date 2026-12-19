"""Projecao do AESI para 2035 por UF, sob o PDE 2035 e a restricao hidrica do Curua-Una.

Premissas (detalhe e fontes em 08_cenarios_projecao/01_premissas/00_PREMISSAS_CENARIOS.md).
Ano-base: 2024, ultimo com todas as variaveis; 11 anos ate 2035.

  Pop   serie 2024 x crescimento da projecao IBGE (revisao 2024), media de 2035 e 2036
  GDP   PIB real de 2023 (convencao t-1) x (1+g)^11; g do PDE 2035: 2,8% (ref.), 1,9%, 3,9%
  TFC   consumo 2024 x (1+r)^11; r = carga do subsistema no PDE (Norte 3,3%; SE/CO 3,1%)
  REC   consumo residencial 2024 x 1,030^11 (PDE: residencial 3,0% a.a., Brasil)
  GNI   persistencia do valor de 2024
  TCO2  2024 x 1,019^11 (PDE: consumo final de energia 1,9% a.a.)
  ARH   area de 2025. O PDE 2035 so preve uma UHE nova na Amazonia Legal: Bem Querer (RR,
        650 MW), em 2035, o ultimo ano do horizonte. Ela fica fora do E0 e entra na variante
        E0-BQ: +553 km2 de reservatorio e +389 MWmed de energia firme em RR
        (EVTE da EPE, 2015, citado na NT EPE-DEE-NT-032/2017)
  Geracao  media 2022-2024 por fonte x (1+r)^11 (mix constante, acompanha a carga);
           hidro x f nos cenarios de estresse
  Estresse hidrico: f = fator de energia da UHE Curua-Una com 4 unidades
           (262 m3/s), janela 2021-2040. Principal: aplicado so ao PA. Variante: a todos.
     H-a  sem reposicao (a geracao cai)
     H-b  reposicao termica a gas: TNR sobe e TCO2 sobe 404 t CO2/GWh (IPCC, gas natural,
          56,1 t CO2/TJ e eficiencia de 50%)

Uso: python 01_projeta_2035.py  -> 02_indicadores_projetados/, 03_indice_projetado/
"""
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, '06_sistema_fuzzy', 'scripts'))
import fuzzy_mamdani as fm  # noqa: E402

CFG = fm.carrega(os.path.join(RAIZ, '06_sistema_fuzzy', 'regras', 'muniz_2024.json'))
POL = CFG['normalizacao']['polaridade']
VAR = os.path.join(RAIZ, '04_dados_indicadores', '03_consolidados', 'serie_variaveis_muniz_UF.csv')
PAINEL = os.path.join(RAIZ, '04_dados_indicadores', '02_processados', 'painel_bruto_longo.csv')
PROJ = os.path.join(RAIZ, '04_dados_indicadores', '01_brutos', 'ibge_sidra',
                    'ibge_projecoes_2024_tab4_indicadores_2026-10-27.xlsx')
FATOR = os.path.join(RAIZ, '05_hidrologia_curua_una', 'saidas', 'fator_restricao_hidrica_resumo.csv')
LIM = os.path.join(RAIZ, '07_reproducao_historica', 'saidas', 'limites_normalizacao_2018.csv')
SAI_IND = os.path.join(RAIZ, '08_cenarios_projecao', '02_indicadores_projetados')
SAI_IDX = os.path.join(RAIZ, '08_cenarios_projecao', '03_indice_projetado')

ESTADOS = ['RO', 'AC', 'AM', 'RR', 'PA', 'AP', 'TO', 'MA', 'MT']
N = 11                                                 # 2024 -> 2035
SUBSISTEMA = {'RO': 'SECO', 'AC': 'SECO', 'MT': 'SECO',
              'PA': 'N', 'AP': 'N', 'AM': 'N', 'RR': 'N', 'TO': 'N', 'MA': 'N'}
CARGA = {'ref': {'N': 0.033, 'SECO': 0.031}, 'inf': {'N': 0.029, 'SECO': 0.026},
         'sup': {'N': 0.041, 'SECO': 0.048}}          # PDE 2035, Caderno de Demanda, p. 25
PIB = {'ref': 0.028, 'inf': 0.019, 'sup': 0.039}      # PDE 2035, premissas macroeconomicas
RESID, ENERGIA_FINAL = 0.030, 0.019                    # PDE 2035 (Brasil)
EF_GAS = 404.0                                         # t CO2 / GWh
BQ_AREA, BQ_GWH = 553.0, 389.0 * 8.76                  # UHE Bem Querer (RR): km2; GWh/ano
RENOV = ['eolica', 'solar', 'bagaco_de_cana', 'lenha', 'licor_preto', 'out_fontes_renovaveis']
NAO_RENOV = ['gas_natural', 'carvao_vapor', 'oleo_combustivel', 'oleo_diesel', 'nuclear',
             'gas_de_coqueria', 'out_fontes_nao_renovaveis']


def fatores():
    f = pd.read_csv(FATOR, sep=';')
    f = f[f.janela == 'proximo_2021_2040'].set_index('ssp')
    c = 'f_energia_4_unidades_43MW'
    return {s: {'media': f.loc[s, f'{c}_media'], 'min': f.loc[s, f'{c}_min'], 'max': f.loc[s, f'{c}_max']}
            for s in f.index}


def base_geracao():
    p = pd.read_csv(PAINEL, sep=';')
    p = p[p.fonte.str.contains('8.1.3', regex=False) & p.ano.isin([2022, 2023, 2024])]
    g = p.groupby(['uf', 'indicador']).valor.mean().unstack().reindex(ESTADOS).fillna(0)
    col = lambda fs: g[[f'geracao_eletrica_{x}' for x in fs if f'geracao_eletrica_{x}' in g]].sum(1)
    return pd.DataFrame({'hidro': g['geracao_eletrica_hidro'], 'renov_outras': col(RENOV),
                         'nao_renov': col(NAO_RENOV)})


def pop_2035(v):
    d = pd.read_excel(PROJ, header=6)
    d = d[d.SIGLA.isin(ESTADOS)].pivot(index='SIGLA', columns='ANO', values='POP_T')
    cresc = ((d[2035] + d[2036]) / 2) / ((d[2024] + d[2025]) / 2)
    return v.Pop.xs(2024, level='ano') * cresc


def projeta(v, ger, f_uf, macro='ref', reposicao='a', bem_querer=False):
    """v: variaveis observadas (uf, ano). f_uf: fator hidrico por UF. Devolve variaveis 2035."""
    b24 = v.xs(2024, level='ano')
    r = pd.Series({u: CARGA[macro][SUBSISTEMA[u]] for u in ESTADOS})
    k = (1 + r) ** N
    bq = pd.Series({u: (1.0 if (bem_querer and u == 'RR') else 0.0) for u in ESTADOS})
    hidro0 = ger.hidro * k + bq * BQ_GWH
    hidro = hidro0 * f_uf
    perda = hidro0 - hidro
    nao_renov = ger.nao_renov * k + (perda if reposicao == 'b' else 0)
    tre = hidro + ger.renov_outras * k
    out = pd.DataFrame({
        'TPES': tre + nao_renov, 'TRE': tre, 'TNR': nao_renov,
        'TFC': b24.TFC * k,
        'REC': b24.REC * (1 + RESID) ** N,
        'TCO2': b24.TCO2 * (1 + ENERGIA_FINAL) ** N + (perda * EF_GAS if reposicao == 'b' else 0),
        'ARH': v.ARH.xs(2025, level='ano') + bq * BQ_AREA,
        'GDP': b24.GDP * (1 + PIB[macro]) ** N,      # serie de 2024 ja e o PIB de 2023 (t-1)
        'Pop': pop_2035(v),
        'GNI': b24.GNI})
    return out


def indicadores(V):
    return pd.DataFrame({
        'TEC1': V.TNR / V.TFC, 'TEC2': V.TRE / V.TPES, 'ECO1': V.TPES / V.GDP, 'ECO2': V.GDP / V.Pop,
        'SOC1': V.REC / V.Pop, 'SOC2': V.GNI, 'ENV1': V.ARH / V.TFC, 'ENV2': V.TCO2 / V.TPES,
        'INS1': V.TPES / V.TFC, 'INS2': V.GDP / V.TFC})


def indice(ind, lim, cfg=CFG):
    linhas = {}
    for u, r in ind.iterrows():
        n = {k: float(fm.normaliza(r[k], lim.loc[k, 'min'], lim.loc[k, 'max'], POL[k])) for k in POL}
        linhas[u] = fm.avalia(cfg, n)
    return pd.DataFrame(linhas).T


def cenarios():
    """(nome, ssp, estatistica, reposicao, alcance, macro)."""
    cs = [('E0', None, None, 'a', 'PA', 'ref')]
    for ssp, tag in [('ssp245', 'H245'), ('ssp585', 'H585')]:
        for rep in 'ab':
            cs.append((f'E0-{tag}-{rep}', ssp, 'media', rep, 'PA', 'ref'))
    return cs


def roda(cen, v, ger, fat, lim, bem_querer=False):
    nome, ssp, est, rep, alcance, macro = cen
    f = fat[ssp][est] if ssp else 1.0
    f_uf = pd.Series({u: (f if (alcance == 'todos' or u == 'PA') else 1.0) for u in ESTADOS})
    V = projeta(v, ger, f_uf, macro, rep, bem_querer)
    ind = indicadores(V)
    return V, ind, indice(ind, lim), f


def main():
    v = pd.read_csv(VAR, sep=';').set_index(['uf', 'ano'])
    ger, fat = base_geracao(), fatores()
    lim = pd.read_csv(LIM, sep=';', index_col=0)
    os.makedirs(SAI_IND, exist_ok=True)
    os.makedirs(SAI_IDX, exist_ok=True)
    tab_v, tab_i, tab_x = [], [], []
    rodadas = [(c[0], c, False) for c in cenarios()] + [('E0-BQ', cenarios()[0], True)]
    for nome, cen, bq in rodadas:
        V, ind, idx, f = roda(cen, v, ger, fat, lim, bq)
        for d, lst in [(V, tab_v), (ind, tab_i), (idx, tab_x)]:
            d = d.copy()
            d.insert(0, 'cenario', nome)
            d.insert(1, 'f_PA', round(f, 4))
            lst.append(d.rename_axis('uf').reset_index())
    pd.concat(tab_v).round(4).to_csv(os.path.join(SAI_IND, 'variaveis_2035.csv'), sep=';', index=False)
    pd.concat(tab_i).round(6).to_csv(os.path.join(SAI_IND, 'indicadores_2035.csv'), sep=';', index=False)
    x = pd.concat(tab_x)
    x.round(4).to_csv(os.path.join(SAI_IDX, 'aesi_2035_cenarios.csv'), sep=';', index=False)
    print(x.pivot(index='uf', columns='cenario', values='AESI').round(3).to_string())


if __name__ == '__main__':
    main()
