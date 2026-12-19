"""Fator de restricao hidrica com queda variavel (sensibilidade do fator f, dez/2026).

O fator principal (02_fator_restricao_hidrica.py) supoe queda e rendimento
constantes, que se cancelam na razao:  E ~ min(Q, Q_turb).
Os dados horarios da usina (produtibilidade medida, nov/2026) mostram
que a queda bruta varia (15,9 a 21,0 m) com o enchimento do reservatorio. Este
script testa se isso muda o fator:

    E ~ min(Q, Q_turb) x H
    H = H_clim(mes) x (1 + b_estacao x dQ_mes)

  H_clim(mes)  queda media mensal observada pelo ONS, 2000-2025
  dQ_mes       anomalia da vazao do mes contra a climatologia do mesmo mes
               (observada, para ajustar b; da linha de base simulada, nos cenarios)
  b_estacao    inclinacao dH/dQ ajustada nos meses observados, separada em
               estiagem (jul-dez) e cheia (jan-jun), porque o sinal se inverte:
               na estiagem menos agua baixa o reservatorio; na cheia baixa o
               nivel de jusante e a queda aumenta

Tres variantes, todas contra a MESMA linha de base (modelo calibrado + POWER, 1983-2003):
  f_const   queda constante (deve reproduzir o fator principal)
  f_Hclim   so o ciclo sazonal da queda (pondera os meses pela queda tipica)
  f_Hanom   ciclo sazonal + resposta da queda a anomalia de vazao

Entradas (so leitura):
  05_hidrologia_curua_una/saidas/ons_curua_una_diario.csv   (ONS, 2000-2025)
  $AESI_HIDRO/mgb/linha_base_power/SIM_MC_1829.TXT
  $AESI_HIDRO/mgb/cmip6/<cenario>/series_reduzidas.npz
  $AESI_HIDRO/energia/resumo_produtibilidade.csv
      (so para registrar a produtibilidade e o engolimento medidos)
Saidas em 05_hidrologia_curua_una/saidas:
  fator_queda_variavel.csv, fator_queda_variavel_resumo.csv, fator_queda_variavel_meta.json
"""
import csv
import hashlib
import json
import os
from datetime import date, timedelta

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, os.pardir, os.pardir))
# Entradas externas (nao distribuidas aqui): pasta indicada na variavel de ambiente AESI_HIDRO
# (padrao: dados_externos/hidrologia na raiz do repositorio). Estrutura esperada no README.
HIDRO = os.environ.get('AESI_HIDRO', os.path.join(RAIZ, 'dados_externos', 'hidrologia'))
SAIDA_MGB = os.path.join(HIDRO, 'mgb')
BASE_ARQ = os.path.join(SAIDA_MGB, 'linha_base_power', 'SIM_MC_1829.TXT')
CEN = os.path.join(SAIDA_MGB, 'cmip6')
PROD = os.path.join(HIDRO, 'energia', 'resumo_produtibilidade.csv')
SAI = os.path.join(RAIZ, '05_hidrologia_curua_una', 'saidas')
ONS_DIA = os.path.join(SAI, 'ons_curua_una_diario.csv')
META_F = os.path.join(SAI, 'fator_restricao_hidrica_meta.json')

MODELOS = ['ACCESS-CM2', 'MPI-ESM1-2-HR', 'MRI-ESM2-0']
SSPS = ['ssp245', 'ssp585']
JANELAS = ['proximo_2021_2040', 'medio_2041_2060', 'distante_2081_2100']
ANOS_AQUECIMENTO = 2
BASE = (1983, 2003)
ESTIAGEM = {7, 8, 9, 10, 11, 12}
H_VALIDA = (10.0, 25.0)     # fora disso e falha de nivel (ha -14 m em 2006)


def sha(p):
    m = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            m.update(b)
    return m.hexdigest()


def le_sim_mc(p):
    d, q = [], []
    for l in open(p, encoding='latin-1'):
        c = l.split()
        if len(c) >= 4:
            d.append(date(int(c[2]), int(c[1]), int(c[0])))
            q.append(float(c[3]))
    return np.array(d), np.array(q)


def le_csv(p):
    with open(p, encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter=';'))


def medias_mensais(datas, q):
    """{(ano, mes): media}"""
    acc = {}
    for d, v in zip(datas, q):
        acc.setdefault((d.year, d.month), []).append(v)
    return {k: float(np.mean(v)) for k, v in acc.items()}


# ------------------------------------------------------------ queda observada (ONS)
ons = le_csv(ONS_DIA)
obs_d, obs_q, obs_h = [], [], []
for r in ons:
    if r['queda_bruta'] and r['Q_afl']:
        h = float(r['queda_bruta'])
        if H_VALIDA[0] < h < H_VALIDA[1]:
            obs_d.append(date.fromisoformat(r['data']))
            obs_q.append(float(r['Q_afl']))
            obs_h.append(h)
qm, hm = medias_mensais(obs_d, obs_q), medias_mensais(obs_d, obs_h)
cont = {}
for d in obs_d:
    cont[(d.year, d.month)] = cont.get((d.year, d.month), 0) + 1
meses_ok = [k for k in qm if cont[k] >= 20]
H_CLIM = {m: float(np.mean([hm[k] for k in meses_ok if k[1] == m])) for m in range(1, 13)}
Q_CLIM_OBS = {m: float(np.mean([qm[k] for k in meses_ok if k[1] == m])) for m in range(1, 13)}

B = {}
for nome, sel in [('estiagem', lambda m: m in ESTIAGEM), ('cheia', lambda m: m not in ESTIAGEM)]:
    ks = [k for k in meses_ok if sel(k[1])]
    dq = np.array([qm[k] / Q_CLIM_OBS[k[1]] - 1 for k in ks])
    dh = np.array([hm[k] / H_CLIM[k[1]] - 1 for k in ks])
    b, a = np.polyfit(dq, dh, 1)
    B[nome] = {'b': round(float(b), 4), 'r': round(float(np.corrcoef(dq, dh)[0, 1]), 3), 'meses': len(ks)}
anual_corr = None
anos = sorted({k[0] for k in meses_ok})
qa = [np.mean([qm[k] for k in meses_ok if k[0] == a]) for a in anos]
ha = [np.mean([hm[k] for k in meses_ok if k[0] == a]) for a in anos]
anual_corr = round(float(np.corrcoef(qa, ha)[0, 1]), 3)

QT = json.load(open(META_F, encoding='utf-8'))['Q_turb_m3s']['4_unidades_43MW']


def energias(datas, q, q_clim_base):
    """Energia media (unidade arbitraria) nas tres variantes."""
    qt = np.minimum(q, QT)
    meses = np.array([d.month for d in datas])
    qmes = medias_mensais(datas, q)
    dq = np.array([qmes[(d.year, d.month)] / q_clim_base[d.month] - 1 for d in datas])
    hclim = np.array([H_CLIM[m] for m in meses])
    b = np.where(np.isin(meses, list(ESTIAGEM)), B['estiagem']['b'], B['cheia']['b'])
    return {'const': float(qt.mean()), 'Hclim': float((qt * hclim).mean()),
            'Hanom': float((qt * hclim * (1 + b * dq)).mean())}


# ------------------------------------------------------------ linha de base
db, qb = le_sim_mc(BASE_ARQ)
sel = np.array([BASE[0] <= d.year <= BASE[1] for d in db])
db, qb = db[sel], qb[sel]
qmb = medias_mensais(db, qb)
Q_CLIM_BASE = {m: float(np.mean([v for k, v in qmb.items() if k[1] == m])) for m in range(1, 13)}
EB = energias(db, qb, Q_CLIM_BASE)

# ------------------------------------------------------------ cenarios
linhas = []
for mo in MODELOS:
    for s in SSPS:
        for j in JANELAS:
            rot = f'{mo}_{s}_{j}'
            z = np.load(os.path.join(CEN, rot, 'series_reduzidas.npz'))
            d0 = date.fromisoformat(str(z['datas_inicio']))
            q = z['Q_exutorio_diario'].astype('f8')
            datas = np.array([d0 + timedelta(days=i) for i in range(len(q))])
            ok = np.array([d.year >= d0.year + ANOS_AQUECIMENTO for d in datas])
            e = energias(datas[ok], q[ok], Q_CLIM_BASE)
            l = {'cenario': rot, 'modelo': mo, 'ssp': s, 'janela': j}
            for k in ('const', 'Hclim', 'Hanom'):
                l[f'f_{k}'] = round(e[k] / EB[k], 4)
            l['dif_Hanom_menos_const'] = round(l['f_Hanom'] - l['f_const'], 4)
            linhas.append(l)

os.makedirs(SAI, exist_ok=True)
with open(os.path.join(SAI, 'fator_queda_variavel.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=';')
    w.writeheader()
    w.writerows(linhas)

resumo = []
for s in SSPS:
    for j in JANELAS:
        g = [l for l in linhas if l['ssp'] == s and l['janela'] == j]
        r = {'ssp': s, 'janela': j}
        for k in ('f_const', 'f_Hclim', 'f_Hanom'):
            v = [l[k] for l in g]
            r[f'{k}_media'], r[f'{k}_min'], r[f'{k}_max'] = (round(float(np.mean(v)), 4),
                                                             round(float(min(v)), 4), round(float(max(v)), 4))
        resumo.append(r)
with open(os.path.join(SAI, 'fator_queda_variavel_resumo.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(resumo[0]), delimiter=';')
    w.writeheader()
    w.writerows(resumo)

prod = {r['recorte']: r for r in csv.DictReader(open(PROD, encoding='utf-8'))}
meta = {
    'gerado_por': os.path.basename(__file__),
    'Q_turb_m3s': QT,
    'queda_climatologica_m': {m: round(v, 2) for m, v in H_CLIM.items()},
    'resposta_queda_anomalia_vazao': B,
    'correlacao_anual_queda_x_vazao_2000_2025': anual_corr,
    'produtibilidade_medida': {
        'mediana_MW_por_m3s': float(prod['TODO O PERIODO']['produtibilidade_mediana']),
        'queda_mediana_m': float(prod['TODO O PERIODO']['queda_mediana_m']),
        'rendimento_mediano': float(prod['TODO O PERIODO']['rendimento_mediano']),
        'vazao_turbinada_p95_pos_UG4_m3s': float(prod['depois da UG4 (2022-09-30 em diante)']['vazao_p95_m3s'])},
    'entradas': {os.path.relpath(p, RAIZ if p.startswith(RAIZ) else HIDRO).replace(os.sep, '/'): sha(p)
                 for p in (ONS_DIA, BASE_ARQ, PROD)},
}
json.dump(meta, open(os.path.join(SAI, 'fator_queda_variavel_meta.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('b (dH/dQ):', B, '| corr anual:', anual_corr)
for r in resumo:
    print(r['ssp'], r['janela'], 'const', r['f_const_media'], 'Hclim', r['f_Hclim_media'],
          'Hanom', r['f_Hanom_media'], f"({r['f_Hanom_min']}-{r['f_Hanom_max']})")
