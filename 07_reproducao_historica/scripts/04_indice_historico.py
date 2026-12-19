"""AESI anual por UF, 2012-2024, com a configuracao de Muniz et al. (2024).

Duas normalizacoes:
  fixa (principal): limites = minimo e maximo de cada indicador entre as
        12 unidades de 2018 do artigo; valores fora saturam em 0 ou 1. O indice fica
        comparavel entre anos e com os cenarios.
  painel (sensibilidade): limites = minimo e maximo de cada indicador em todo o painel
        2012-2024 (9 estados); satura menos que a fixa, mas 2018 deixa de bater com o artigo.
  anual (como no artigo): min-max entre os 9 estados de cada ano. Indice relativo;
        serve so para mostrar a diferenca.

Entradas: 04_dados_indicadores/03_consolidados/serie_indicadores_muniz_UF.csv
          07_reproducao_historica/saidas/indicadores_base_2018.csv (limites de 2018)
Saidas:   07_reproducao_historica/saidas/indice_historico_2012_2024.csv,
          limites_normalizacao_2018.csv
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
SERIE = os.path.join(RAIZ, '04_dados_indicadores', '03_consolidados', 'serie_indicadores_muniz_UF.csv')
BASE18 = os.path.join(RAIZ, '07_reproducao_historica', 'saidas', 'indicadores_base_2018.csv')
SAI = os.path.join(RAIZ, '07_reproducao_historica', 'saidas')
ANOS = range(2012, 2025)
DIMS = ['TEC', 'ECO', 'SOC', 'ENV', 'INS']


def limites_2018():
    b = pd.read_csv(BASE18, sep=';').set_index('sigla')
    return pd.DataFrame({'min': b[list(POL)].min(), 'max': b[list(POL)].max()})


def normaliza(df, lim):
    return pd.DataFrame({k: fm.normaliza(df[k].values, lim.loc[k, 'min'], lim.loc[k, 'max'], POL[k])
                         for k in POL}, index=df.index)


def avalia(norm):
    linhas = []
    for idx, r in norm.iterrows():
        linhas.append({**dict(zip(norm.index.names, idx)), **fm.avalia(CFG, r.to_dict())})
    return pd.DataFrame(linhas).set_index(norm.index.names)


def main():
    s = pd.read_csv(SERIE, sep=';').set_index(['uf', 'ano'])
    s = s[s.index.get_level_values('ano').isin(ANOS)].dropna()
    lim = limites_2018()
    fixa = avalia(normaliza(s, lim))
    anual = []
    for a, g in s.groupby(level='ano'):
        la = pd.DataFrame({'min': g.min(), 'max': g.max()})
        anual.append(avalia(normaliza(g, la)))
    anual = pd.concat(anual)
    painel = avalia(normaliza(s, pd.DataFrame({'min': s.min(), 'max': s.max()})))
    out = (fixa.add_suffix('_fixa').join(painel[['AESI']].add_suffix('_painel'))
           .join(anual[['AESI']].add_suffix('_anual')))
    out['posto_fixa'] = out.groupby(level='ano').AESI_fixa.rank(ascending=False).astype(int)
    out['posto_painel'] = out.groupby(level='ano').AESI_painel.rank(ascending=False).astype(int)
    out['posto_anual'] = out.groupby(level='ano').AESI_anual.rank(ascending=False).astype(int)
    out.round(4).to_csv(os.path.join(SAI, 'indice_historico_2012_2024.csv'), sep=';')
    lim.to_csv(os.path.join(SAI, 'limites_normalizacao_2018.csv'), sep=';')
    tab = out.AESI_fixa.unstack('ano').round(3)
    print(tab.to_string())
    rho = out.groupby(level='ano').apply(lambda g: g.AESI_fixa.corr(g.AESI_painel, method='spearman'))
    print('\nSpearman fixa x painel por ano:', rho.round(2).to_dict())
    print('\nfora dos limites de 2018 (saturados):')
    for k in POL:
        fora = s[(s[k] < lim.loc[k, 'min']) | (s[k] > lim.loc[k, 'max'])]
        if len(fora):
            print(f'  {k}: {len(fora)} casos', sorted({u for u, _ in fora.index}))


if __name__ == '__main__':
    main()
