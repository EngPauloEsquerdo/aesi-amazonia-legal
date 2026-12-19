"""Analise de sensibilidade do AESI 2035 (atividade 09).

Duas familias de variacao, cada uma contra a configuracao principal:

  Metodo (incerteza da reconstrucao de Muniz et al. e da adaptacao):
    pesos_iguais       2a etapa com pesos 0,2 e cortes 0,25/0,4375/0,625/0,8125
    pesos_alternativos 2o melhor ajuste da calibracao (TEC .3 ECO .2 SOC .3 ENV .1 INS .1;
                       cortes .1875/.4375/.625/.875)
    bissetriz, mom     defuzzificacao diferente do centroide
    limites_painel     normalizacao pelos min/max do painel 2012-2024 em vez de 2018
  Cenario (incerteza das premissas):
    pib_inferior / pib_superior    PDE 2035 (PIB 1,9% / 3,9%; carga do cenario correspondente)
    f_min / f_max                  faixa dos 3 GCM
    estresse_todos                 fator hidrico aplicado a todos os estados

Saidas em 09_sensibilidade_incertezas/saidas/: sensibilidade_aesi_2035.csv (longo) e
resumo_sensibilidade.csv (faixa por UF e cenario, Spearman do ranking contra o principal).
"""
import copy
import importlib.util
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
SAI = os.path.join(RAIZ, '09_sensibilidade_incertezas', 'saidas')


def importa(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sys.path.insert(0, os.path.join(RAIZ, '06_sistema_fuzzy', 'scripts'))
proj = importa('proj', os.path.join(RAIZ, '08_cenarios_projecao', 'scripts', '01_projeta_2035.py'))
gera = importa('gera', os.path.join(RAIZ, '06_sistema_fuzzy', 'scripts', 'gera_config_muniz_2024.py'))
SERIE = os.path.join(RAIZ, '04_dados_indicadores', '03_consolidados', 'serie_indicadores_muniz_UF.csv')


def config(pesos=None, cortes=None, defuzz=None):
    gera.PESOS_10 = pesos or {'TEC': 3, 'ECO': 2, 'SOC': 2, 'ENV': 2, 'INS': 1}
    gera.CORTES_16 = cortes or [4, 7, 10, 13]
    cfg = gera.gera()
    if defuzz:
        cfg = copy.deepcopy(cfg)
        cfg['operadores']['defuzzificacao'] = defuzz
    return cfg


METODOS = {
    'principal': dict(),
    'pesos_iguais': dict(pesos={'TEC': 2, 'ECO': 2, 'SOC': 2, 'ENV': 2, 'INS': 2}),
    'pesos_alternativos': dict(pesos={'TEC': 3, 'ECO': 2, 'SOC': 3, 'ENV': 1, 'INS': 1}, cortes=[3, 7, 10, 14]),
    'bissetriz': dict(defuzz='bissetriz'),
    'mom': dict(defuzz='mom'),
}


def main():
    v = pd.read_csv(proj.VAR, sep=';').set_index(['uf', 'ano'])
    ger, fat = proj.base_geracao(), proj.fatores()
    lim18 = pd.read_csv(proj.LIM, sep=';', index_col=0)
    s = pd.read_csv(SERIE, sep=';').set_index(['uf', 'ano'])
    s = s[s.index.get_level_values('ano').isin(range(2012, 2025))].dropna()
    lim_painel = pd.DataFrame({'min': s.min(), 'max': s.max()})
    cfgs = {k: config(**m) for k, m in METODOS.items()}

    linhas = []

    def registra(cen, variante, familia, idx):
        for u, a in idx.AESI.items():
            linhas.append({'cenario': cen, 'variante': variante, 'familia': familia, 'uf': u, 'AESI': a})

    for cen in proj.cenarios():
        nome, ssp, est, rep, alcance, macro = cen
        V, ind, _, _ = proj.roda(cen, v, ger, fat, lim18)
        for k, cfg in cfgs.items():
            registra(nome, k, 'metodo' if k != 'principal' else 'principal', proj.indice(ind, lim18, cfg))
        registra(nome, 'limites_painel', 'metodo', proj.indice(ind, lim_painel, cfgs['principal']))
        variantes = {'pib_inferior': (nome, ssp, est, rep, alcance, 'inf'),
                     'pib_superior': (nome, ssp, est, rep, alcance, 'sup')}
        if ssp:
            variantes.update({'f_min': (nome, ssp, 'min', rep, alcance, macro),
                              'f_max': (nome, ssp, 'max', rep, alcance, macro),
                              'estresse_todos': (nome, ssp, est, rep, 'todos', macro)})
        for k, c in variantes.items():
            registra(nome, k, 'cenario', proj.roda(c, v, ger, fat, lim18)[2])
        registra(nome, 'bem_querer', 'cenario', proj.roda(cen, v, ger, fat, lim18, bem_querer=True)[2])

    d = pd.DataFrame(linhas)
    os.makedirs(SAI, exist_ok=True)
    d.round(4).to_csv(os.path.join(SAI, 'sensibilidade_aesi_2035.csv'), sep=';', index=False)

    base = d[d.variante == 'principal'].set_index(['cenario', 'uf']).AESI
    res = []
    for (cen, var), g in d.groupby(['cenario', 'variante']):
        g = g.set_index('uf').AESI
        b = base.xs(cen, level='cenario').reindex(g.index)
        res.append({'cenario': cen, 'variante': var, 'dif_max_abs': round((g - b).abs().max(), 3),
                    'uf_dif_max': (g - b).abs().idxmax(),
                    'spearman_ranking': round(g.corr(b, method='spearman'), 3),
                    'posto_PA': int(g.rank(ascending=False)['PA'])})
    r = pd.DataFrame(res)
    r.to_csv(os.path.join(SAI, 'resumo_sensibilidade.csv'), sep=';', index=False)
    pd.set_option('display.width', 200)
    print(r.to_string(index=False))
    faixa = d.groupby(['cenario', 'uf']).AESI.agg(['min', 'max']).round(3)
    faixa.to_csv(os.path.join(SAI, 'faixa_aesi_2035_por_uf.csv'), sep=';')


if __name__ == '__main__':
    main()
