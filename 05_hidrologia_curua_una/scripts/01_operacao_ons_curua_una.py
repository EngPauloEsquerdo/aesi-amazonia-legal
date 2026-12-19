"""Operacao observada da UHE Curua-Una (ONS, 2000-2025): vazao turbinada,
vertida, niveis e queda bruta.

Serve para medir a capacidade turbinavel (Q_turb) a partir do que a usina de
fato turbinou, em vez de supor um valor. Antes e depois da 4a unidade (12,5 MW,
de 30,3 para 42,8 MW) os limites sao diferentes, por isso a saida e por ano.

Le os CSV de dados hidrologicos de reservatorios do ONS (so leitura) e grava em
05_hidrologia_curua_una/saidas:
    ons_curua_una_diario.csv   serie diaria
    ons_curua_una_anual.csv    estatisticas por ano
    ons_curua_una_meta.json    origem e SHA-256 de cada arquivo-fonte
"""
import csv
import glob
import hashlib
import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, os.pardir, os.pardir))
# Entradas externas (nao distribuidas aqui): pasta indicada na variavel de ambiente AESI_HIDRO
# (padrao: dados_externos/hidrologia na raiz do repositorio). Estrutura esperada no README.
HIDRO = os.environ.get('AESI_HIDRO', os.path.join(RAIZ, 'dados_externos', 'hidrologia'))
FONTE = os.path.join(HIDRO, 'ons_bruto')
SAI = os.path.join(RAIZ, '05_hidrologia_curua_una', 'saidas')

CAMPOS = {'val_vazaoafluente': 'Q_afl', 'val_vazaoturbinada': 'Q_turb',
          'val_vazaovertida': 'Q_vert', 'val_vazaodefluente': 'Q_defl',
          'val_vazaonatural': 'Q_nat', 'val_nivelmontante': 'NA_mont',
          'val_niveljusante': 'NA_jus'}


def sha(p):
    m = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            m.update(b)
    return m.hexdigest()


def num(x):
    try:
        return float(x)
    except ValueError:
        return np.nan


linhas, meta = [], {'fonte': 'ONS, dados hidrologicos de reservatorios (DADOS_HIDROLOGICOS_RES_*.csv)', 'arquivos': {}}
for p in sorted(glob.glob(os.path.join(FONTE, 'DADOS_HIDROLOGICOS_RES_*.csv'))):
    meta['arquivos'][os.path.basename(p)] = sha(p)
    with open(p, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f, delimiter=';'):
            if r['nom_reservatorio'].strip().upper() != 'CURUA-UNA':
                continue
            d = {'data': r['din_instante'][:10]}
            d.update({v: num(r[k]) for k, v in CAMPOS.items()})
            d['queda_bruta'] = d['NA_mont'] - d['NA_jus']
            linhas.append(d)

linhas.sort(key=lambda d: d['data'])
os.makedirs(SAI, exist_ok=True)
cols = ['data'] + list(CAMPOS.values()) + ['queda_bruta']
with open(os.path.join(SAI, 'ons_curua_una_diario.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(cols)
    for d in linhas:
        w.writerow([d['data']] + [('' if np.isnan(d[c]) else round(d[c], 3)) for c in cols[1:]])

anos = sorted({d['data'][:4] for d in linhas})
res = []
for a in anos:
    s = [d for d in linhas if d['data'][:4] == a]
    t = np.array([d['Q_turb'] for d in s])
    v = np.array([d['Q_vert'] for d in s])
    af = np.array([d['Q_afl'] for d in s])
    h = np.array([d['queda_bruta'] for d in s])
    ok = np.isfinite(t)
    res.append({'ano': int(a), 'dias': len(s), 'dias_com_turbinada': int(ok.sum()),
                'Q_turb_media': round(float(np.nanmean(t)), 1) if ok.any() else None,
                'Q_turb_max': round(float(np.nanmax(t)), 1) if ok.any() else None,
                'Q_turb_p99': round(float(np.nanpercentile(t, 99)), 1) if ok.any() else None,
                'Q_afl_media': round(float(np.nanmean(af)), 1) if np.isfinite(af).any() else None,
                'dias_com_vertimento': int(np.nansum(v > 0)),
                'fracao_vertida_do_defluente': round(float(np.nansum(v) / np.nansum(t + v)), 3)
                if np.nansum(t + v) > 0 else None,
                'queda_bruta_media': round(float(np.nanmean(h)), 2) if np.isfinite(h).any() else None})

with open(os.path.join(SAI, 'ons_curua_una_anual.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(res[0]), delimiter=';')
    w.writeheader()
    w.writerows(res)
meta['dias'] = len(linhas)
with open(os.path.join(SAI, 'ons_curua_una_meta.json'), 'w', encoding='utf-8') as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)

print(f'{len(linhas)} dias, {anos[0]}-{anos[-1]}')
for r in res:
    print(r)
