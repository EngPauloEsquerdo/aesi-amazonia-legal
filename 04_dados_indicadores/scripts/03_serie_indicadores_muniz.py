"""Serie anual por UF das 10 variaveis e dos 10 indicadores de Muniz et al. (2024).

Segue as convencoes que reproduzem a Tabela 1 e 2 do artigo em 2018
(ver 07_reproducao_historica/NOTA_REPRODUCAO_MUNIZ_2024.md):

  TPES, TNR, TRE  EPE BEN cap. 8, tab. 8.1.3 (geracao por fonte), ano t
  TFC             Ipeadata CONSUMOTOT, ano t
  REC             EPE Anuario, tab. 3.15 (consumo residencial), ano t
  GDP             PIB do ano t-1 (o artigo usa 2017 em 2018), a precos de 2017: nivel
                  IBGE/SIDRA 5938 de 2017 movido pela variacao real do Ipeadata PIBPCE x pop.
  Pop             media das estimativas de populacao de t e t+1 (o artigo usa (2018+2019)/2)
  GNI             IBGE/SIDRA 7435 (Gini do rendimento domiciliar per capita), ano t
  TCO2            encadeado no valor de 2018 do artigo pela variacao do SEEG (energia sem
                  transportes e sem geracao eletrica): o recorte exato do artigo nao foi
                  identificado, mas esse acompanha os estados com correlacao de 0,99
  ARH             ARH de 2018 do artigo, somando ou retirando as UHE que entraram em
                  operacao depois de 2011 (01_brutos/reservatorios)

Saidas em 04_dados_indicadores/03_consolidados/:
  serie_variaveis_muniz_UF.csv, serie_indicadores_muniz_UF.csv (uf;ano;...)
  serie_conferencia_2018.csv (serie x artigo em 2018), serie_meta.json
"""
import csv
import hashlib
import json
import os

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(AQUI)
PAINEL = os.path.join(BASE, '02_processados', 'painel_bruto_longo.csv')
TAB = os.path.join(BASE, '01_brutos', 'muniz_2024_tabelas')
UHE = os.path.join(BASE, '01_brutos', 'reservatorios',
                   'uhe_amazonia_legal_2011_2025_area_reservatorio_v2_2026-10-28.csv')  # areas conferidas na ANA
SAI = os.path.join(BASE, '03_consolidados')
ESTADOS = ['RO', 'AC', 'AM', 'RR', 'PA', 'AP', 'TO', 'MA', 'MT']
ANOS = range(2011, 2026)
RENOVAVEIS = ['hidro', 'eolica', 'solar', 'bagaco_de_cana', 'lenha', 'licor_preto', 'out_fontes_renovaveis']
NAO_RENOVAVEIS = ['gas_natural', 'carvao_vapor', 'oleo_combustivel', 'oleo_diesel', 'nuclear',
                  'gas_de_coqueria', 'out_fontes_nao_renovaveis']


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def serie(p, indicador, fonte_contem=None):
    q = p[p.indicador == indicador]
    if fonte_contem:
        q = q[q.fonte.str.contains(fonte_contem, regex=False)]
    s = q.groupby(['uf', 'ano']).valor.mean()
    return s.unstack('ano').reindex(ESTADOS)


def main():
    p = pd.read_csv(PAINEL, sep=';')
    art = (pd.read_csv(os.path.join(TAB, 'tabela1_energia_2018_GWh.csv'), sep=';').set_index('sigla')
           .join(pd.read_csv(os.path.join(TAB, 'tabela2_social_ambiental_2018.csv'), sep=';')
                 .set_index('sigla').drop(columns='unidade')))

    ger = {f: serie(p, f'geracao_eletrica_{f}', '8.1.3') for f in RENOVAVEIS + NAO_RENOVAVEIS}
    TRE = sum(ger[f].fillna(0) for f in RENOVAVEIS)
    TNR = sum(ger[f].fillna(0) for f in NAO_RENOVAVEIS)
    TPES = TRE + TNR
    TFC = serie(p, 'consumo_eletricidade', 'CONSUMOTOT') / 1000.0          # MWh -> GWh
    REC = serie(p, 'consumo_eletricidade_residencial', '3.15')
    pop = serie(p, 'populacao') / 1000.0                                  # mil hab.
    pop = pop.reindex(columns=range(2000, 2027)).T.interpolate(limit_area='inside').T
    pib = serie(p, 'pib_precos_correntes', 'SIDRA') / 1000.0              # mil R$ -> R$ milhoes
    # PIB real a precos de 2017: nivel nominal de 2017 (o que o artigo usa) movido pela
    # variacao real do Ipeadata PIBPCE (R$ de 2010 por hab.) x populacao
    real = serie(p, 'pib_per_capita_precos_2010').reindex(columns=pop.columns) * pop
    pib_real = real.div(real[2017], axis=0).mul(pib[2017], axis=0)
    GDP = pib_real.shift(1, axis=1)                                       # ano t usa PIB de t-1
    Pop = (pop + pop.shift(-1, axis=1)) / 2.0
    GNI = serie(p, 'gini_rendimento_domiciliar_per_capita')
    co2 = (serie(p, 'emissoes_co2_energia', 'por_estado')
           - serie(p, 'emissoes_co2_energia_transportes')
           - serie(p, 'emissoes_co2_energia_geracao_de_eletricidade_servico_publico').fillna(0))
    TCO2 = co2.div(co2[2018], axis=0).mul(art.TCO2_tCO2eq.reindex(ESTADOS), axis=0)

    uhe = pd.read_csv(UHE, sep=';')
    ARH = pd.DataFrame(index=ESTADOS, columns=list(ANOS), dtype=float)
    for u in ESTADOS:
        for a in ANOS:
            v = art.loc[u, 'ARH_km2']
            for _, r in uhe[uhe.uf_atribuida == u].iterrows():
                e = r.ano_entrada_operacao
                if a < e <= 2018:
                    v -= r.area_km2          # ainda nao existia no ano a
                elif 2018 < e <= a:
                    v += r.area_km2          # entrou depois de 2018
            ARH.loc[u, a] = v

    var = {'TPES': TPES, 'TFC': TFC, 'TNR': TNR, 'TRE': TRE, 'REC': REC, 'TCO2': TCO2,
           'ARH': ARH, 'GDP': GDP, 'Pop': Pop, 'GNI': GNI}
    longo = pd.concat({k: v.reindex(columns=list(ANOS)).stack(future_stack=True) for k, v in var.items()},
                      axis=1)
    longo.index.names = ['uf', 'ano']
    V = longo
    ind = pd.DataFrame({
        'TEC1': V.TNR / V.TFC, 'TEC2': V.TRE / V.TPES, 'ECO1': V.TPES / V.GDP, 'ECO2': V.GDP / V.Pop,
        'SOC1': V.REC / V.Pop, 'SOC2': V.GNI, 'ENV1': V.ARH / V.TFC, 'ENV2': V.TCO2 / V.TPES,
        'INS1': V.TPES / V.TFC, 'INS2': V.GDP / V.TFC})

    os.makedirs(SAI, exist_ok=True)
    longo.round(4).to_csv(os.path.join(SAI, 'serie_variaveis_muniz_UF.csv'), sep=';')
    ind.round(6).to_csv(os.path.join(SAI, 'serie_indicadores_muniz_UF.csv'), sep=';')

    # Conferencia: serie em 2018 contra as Tabelas 1 e 2 do artigo
    mapa = {'TPES': 'TPES', 'TFC': 'TFC', 'TNR': 'TNR', 'TRE': 'TRE', 'REC': 'REC',
            'TCO2': 'TCO2_tCO2eq', 'ARH': 'ARH_km2', 'GDP': 'GDP_milhoes_R', 'Pop': 'Pop_mil_hab',
            'GNI': 'GNI_gini'}
    conf = []
    for k, c in mapa.items():
        for u in ESTADOS:
            s, a = V.loc[(u, 2018), k], art.loc[u, c]
            conf.append({'variavel': k, 'uf': u, 'serie': round(s, 3), 'artigo': a,
                         'dif_rel_pct': round(100 * (s - a) / a, 2) if a else None})
    pd.DataFrame(conf).to_csv(os.path.join(SAI, 'serie_conferencia_2018.csv'), sep=';', index=False)
    dif = pd.DataFrame(conf).groupby('variavel').dif_rel_pct.apply(lambda x: x.abs().max())
    cobertura = {k: [int(a) for a in ANOS if V[k].xs(a, level='ano').notna().all()] for k in var}
    anos_completos = [a for a in ANOS if all(a in cobertura[k] for k in var)]
    meta = {'painel_sha256': sha(PAINEL), 'uhe_sha256': sha(UHE),
            'dif_rel_max_pct_2018': dif.round(2).to_dict(),
            'anos_com_todas_variaveis': anos_completos,
            'cobertura_por_variavel': {k: f'{v[0]}-{v[-1]}' if v else '-' for k, v in cobertura.items()}}
    with open(os.path.join(SAI, 'serie_meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('diferenca relativa maxima em 2018 (%):', meta['dif_rel_max_pct_2018'])
    print('anos com todas as variaveis:', anos_completos)


if __name__ == '__main__':
    main()
