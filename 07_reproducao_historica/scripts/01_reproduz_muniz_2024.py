"""Reproducao do AESI de Muniz et al. (2024) para o ano-base 2018.

Entradas (transcritas do artigo, em 04_dados_indicadores/01_brutos/muniz_2024_tabelas):
  tabela1_energia_2018_GWh.csv, tabela2_social_ambiental_2018.csv (dados)
  tabela7_subindices_AESI.csv (resultado publicado, so para comparar)
Configuracao: 06_sistema_fuzzy/regras/muniz_2024.json

Roda duas checagens separadas, para nao misturar os erros das etapas:
  A) completa: dados -> indicadores (eq. 1-10) -> normalizacao -> 1a e 2a etapas
  B) so a 2a etapa: subindices publicados (Tab. 7) -> AESI

Saidas em 07_reproducao_historica/saidas/:
  indicadores_base_2018.csv, indicadores_normalizados_2018.csv,
  comparacao_tabela7.csv, aesi_reproduzido_2018.csv (uf;indice, para o verificador),
  reproducao_meta.json
"""
import csv
import hashlib
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, '06_sistema_fuzzy', 'scripts'))
import fuzzy_mamdani as fm  # noqa: E402

TAB = os.path.join(RAIZ, '04_dados_indicadores', '01_brutos', 'muniz_2024_tabelas')
CFG = os.path.join(RAIZ, '06_sistema_fuzzy', 'regras', 'muniz_2024.json')
PDF = os.path.join(RAIZ, '02_referencias', 'artigos_pdf',
                   'Muniz_et_al_2024_indice_fuzzy_sustentabilidade_energetica_Amazonia.pdf')
SAI = os.path.join(RAIZ, '07_reproducao_historica', 'saidas')
ESTADOS = ['RO', 'AC', 'AM', 'RR', 'PA', 'AP', 'TO', 'MA', 'MT']
DIMS = ['TEC', 'ECO', 'SOC', 'ENV', 'INS']
TOL = 0.0015   # a Tabela 7 tem 3 casas: arredondamento + diferenca de grade


def le(nome):
    with open(os.path.join(TAB, nome), encoding='utf-8') as f:
        return {r['sigla']: r for r in csv.DictReader(f, delimiter=';')}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def indicadores(t1, t2):
    out = {}
    for u in t1:
        e = {k: float(v) for k, v in t1[u].items() if k not in ('unidade', 'sigla')}
        s = {k: float(v) for k, v in t2[u].items() if k not in ('unidade', 'sigla')}
        gdp, pop = s['GDP_milhoes_R'], s['Pop_mil_hab']
        out[u] = {'TEC1': e['TNR'] / e['TFC'], 'TEC2': e['TRE'] / e['TPES'],
                  'ECO1': e['TPES'] / gdp, 'ECO2': gdp / pop,
                  'SOC1': e['REC'] / pop, 'SOC2': s['GNI_gini'],
                  'ENV1': s['ARH_km2'] / e['TFC'], 'ENV2': s['TCO2_tCO2eq'] / e['TPES'],
                  'INS1': e['TPES'] / e['TFC'], 'INS2': gdp / e['TFC']}
    return out


def normaliza_corte(ind, polaridade):
    """Min-max entre as unidades do proprio ano (o que reproduz a Tabela 7)."""
    norm, limites = {u: {} for u in ind}, {}
    for k, pol in polaridade.items():
        v = {u: ind[u][k] for u in ind}
        lo, hi = min(v.values()), max(v.values())
        lo9, hi9 = min(v[u] for u in ESTADOS), max(v[u] for u in ESTADOS)
        limites[k] = {'min': lo, 'max': hi, 'extremos_sao_estados': lo == lo9 and hi == hi9}
        for u in ind:
            norm[u][k] = float(fm.normaliza(v[u], lo, hi, pol))
    return norm, limites


def grava(nome, linhas, campos):
    with open(os.path.join(SAI, nome), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=';')
        w.writeheader()
        w.writerows(linhas)


def main():
    os.makedirs(SAI, exist_ok=True)
    cfg = fm.carrega(CFG)
    t1, t2 = le('tabela1_energia_2018_GWh.csv'), le('tabela2_social_ambiental_2018.csv')
    t7 = {u: {k: float(r[k]) for k in DIMS + ['AESI']} for u, r in le('tabela7_subindices_AESI.csv').items()}
    ind = indicadores(t1, t2)
    norm, limites = normaliza_corte(ind, cfg['normalizacao']['polaridade'])

    # A) cadeia completa
    rep = {u: fm.avalia(cfg, norm[u]) for u in ind}
    # B) so a 2a etapa, com os subindices publicados
    cfg2 = dict(cfg, subsistemas=[s for s in cfg['subsistemas'] if s['nome'] == 'AESI'])
    rep2 = {u: fm.avalia(cfg2, {d: t7[u][d] for d in DIMS})['AESI'] for u in ind}

    codigos = list(cfg['normalizacao']['polaridade'])
    grava('indicadores_base_2018.csv',
          [{'sigla': u, **{k: f'{ind[u][k]:.6g}' for k in codigos}} for u in ind], ['sigla'] + codigos)
    grava('indicadores_normalizados_2018.csv',
          [{'sigla': u, **{k: f'{norm[u][k]:.4f}' for k in codigos}} for u in ind], ['sigla'] + codigos)
    linhas, difs = [], {d: [] for d in DIMS + ['AESI', 'AESI_so_2a']}
    for u in ind:
        lin = {'sigla': u}
        for d in DIMS + ['AESI']:
            lin[f'{d}_pub'], lin[f'{d}_rep'] = t7[u][d], round(rep[u][d], 4)
            difs[d].append(rep[u][d] - t7[u][d])
        lin['AESI_so_2a_rep'] = round(rep2[u], 4)
        difs['AESI_so_2a'].append(rep2[u] - t7[u]['AESI'])
        linhas.append(lin)
    grava('comparacao_tabela7.csv', linhas, list(linhas[0]))
    grava('aesi_reproduzido_2018.csv',
          [{'uf': u, 'indice': round(rep[u]['AESI'], 4)} for u in ESTADOS], ['uf', 'indice'])

    resumo = {d: {'dif_max_abs': round(float(np.abs(v).max()), 4),
                  'n_dentro_tol': int((np.abs(v) <= TOL).sum()), 'n': len(v)} for d, v in difs.items()}
    # o PDF do artigo de referencia nao e distribuido aqui (direitos autorais): sem ele, mantem o
    # SHA-256 registrado na rodada original, que identifica a versao lida
    meta_ant = os.path.join(SAI, 'reproducao_meta.json')
    if os.path.exists(PDF):
        pdf_sha = sha(PDF)
    else:
        with open(meta_ant, encoding='utf-8') as f:
            pdf_sha = json.load(f)['pdf_sha256']
    meta = {'pdf_sha256': pdf_sha,
            'entradas_sha256': {n: sha(os.path.join(TAB, n)) for n in sorted(os.listdir(TAB))},
            'config_sha256': sha(CFG), 'tolerancia': TOL,
            'limites_normalizacao': limites, 'resumo': resumo}
    with open(os.path.join(SAI, 'reproducao_meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    for d, r in resumo.items():
        print(f'{d:11s} dif_max={r["dif_max_abs"]:.4f}  dentro de {TOL}: {r["n_dentro_tol"]}/{r["n"]}')


if __name__ == '__main__':
    main()
