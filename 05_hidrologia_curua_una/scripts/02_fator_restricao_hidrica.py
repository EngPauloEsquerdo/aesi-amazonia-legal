"""Fator de restricao hidrica f da UHE Curua-Una por cenario CMIP6 (secao 4.7
da metodologia).

    E ~ min(Q, Q_turb)            (queda e rendimento constantes: cancelam na razao)
    f = E_media_futura / E_media_linha_de_base(1983-2003)

Q diaria simulada pelo MGB-IPH com os parametros calibrados com chuva CHIRPS:
    futuro: mgb/cmip6/<cenario>/series_reduzidas.npz
    linha de base PRINCIPAL ('power'): mgb/linha_base_power/SIM_MC_1829.TXT
        mesma chuva diaria de referencia do QDM dos cenarios (POWER 1981-2003);
    linha de base alternativa ('chirps'): mgb/simulacao_calibrada_chirps/SIM_MC_1829.TXT
        so para mostrar o efeito da troca de produto (-15% na vazao de 1983-2003,
        com a mesma chuva anual): nao usar para o indice.
Q_turb medida na operacao do ONS (01_operacao_ons_curua_una.py): mediana do
percentil 99 anual da vazao turbinada, antes (3 unidades, 30,3 MW) e depois da
4a unidade (42,8 MW, 2022 em diante).

Verificacoes gravadas junto:
  1. o proxy min(Q_afl, Q_turb) contra a turbinada real do ONS, 2000-2021;
  2. o vies de volume do modelo calibrado, que justifica usar Q_turb sem ajuste.

Saidas em 05_hidrologia_curua_una/saidas:
    fator_restricao_hidrica.csv           uma linha por rodada (18)
    fator_restricao_hidrica_resumo.csv    por SSP e janela: media, minimo, maximo dos 3 GCM
    fator_restricao_hidrica_meta.json     origem, SHA-256 e verificacoes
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
SIM_CAL = os.path.join(SAIDA_MGB, 'simulacao_calibrada_chirps', 'SIM_MC_1829.TXT')
BASES = {'power': os.path.join(SAIDA_MGB, 'linha_base_power', 'SIM_MC_1829.TXT'),
         'chirps': SIM_CAL}
QOBS = os.path.join(SAIDA_MGB, 'QOBS.qob')
CEN = os.path.join(SAIDA_MGB, 'cmip6')
SAI = os.path.join(RAIZ, '05_hidrologia_curua_una', 'saidas')
ONS_DIA = os.path.join(SAI, 'ons_curua_una_diario.csv')
ONS_ANO = os.path.join(SAI, 'ons_curua_una_anual.csv')

MODELOS = ['ACCESS-CM2', 'MPI-ESM1-2-HR', 'MRI-ESM2-0']
SSPS = ['ssp245', 'ssp585']
JANELAS = ['proximo_2021_2040', 'medio_2041_2060', 'distante_2081_2100']
ANOS_AQUECIMENTO = 2
BASE = (1983, 2003)


def sha(p):
    m = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            m.update(b)
    return m.hexdigest()


def le_sim_mc(p):
    """SIM_MC_1829.TXT: dia mes ano vazao."""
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


def energia(q, qt):
    return np.minimum(q, qt)


# ------------------------------------------------------------ Q_turb pelo ONS
anual = le_csv(ONS_ANO)
p99 = {int(r['ano']): float(r['Q_turb_p99']) for r in anual if r['Q_turb_p99']}
QT = {'3_unidades_30MW': float(np.median([v for a, v in p99.items() if a <= 2021])),
      '4_unidades_43MW': float(np.median([v for a, v in p99.items() if a >= 2022]))}

# ------------------------------------------------------------ verificacao 1: proxy x ONS
ons = le_csv(ONS_DIA)
afl = np.array([float(r['Q_afl'] or 'nan') for r in ons])
tur = np.array([float(r['Q_turb'] or 'nan') for r in ons])
anos_ons = np.array([int(r['data'][:4]) for r in ons])
sel = (anos_ons <= 2021) & np.isfinite(afl) & np.isfinite(tur)
proxy = energia(afl[sel], QT['3_unidades_30MW'])
verif_proxy = {'periodo': '2000-2021', 'turbinada_real_media_m3s': round(float(tur[sel].mean()), 1),
               'proxy_min_Qafl_Qturb_media_m3s': round(float(proxy.mean()), 1),
               'diferenca_pct': round(100 * (proxy.mean() / tur[sel].mean() - 1), 1),
               'correlacao_anual': None}
ma = [(tur[sel][anos_ons[sel] == a].mean(), proxy[anos_ons[sel] == a].mean())
      for a in range(2000, 2022)]
verif_proxy['correlacao_anual'] = round(float(np.corrcoef(*zip(*ma))[0, 1]), 3)

# ------------------------------------------------------------ verificacao 2: vies do modelo calibrado
d_sim, q_sim = le_sim_mc(SIM_CAL)
q_obs = []
for l in open(QOBS, encoding='latin-1').read().splitlines()[1:]:
    c = l.split()
    if len(c) >= 4:
        q_obs.append(float(c[3]))
q_obs = np.array(q_obs)
q_obs = np.where(q_obs > 0, q_obs, np.nan)
anos_sim = np.array([d.year for d in d_sim])
cal = (anos_sim >= 2000) & (anos_sim <= 2014) & np.isfinite(q_obs)
vies = {'periodo': '2000-2014', 'Q_sim_media_m3s': round(float(q_sim[cal].mean()), 1),
        'Q_obs_media_m3s': round(float(q_obs[cal].mean()), 1),
        'PBIAS_pct': round(100 * (q_sim[cal].sum() / q_obs[cal].sum() - 1), 2)}

# ------------------------------------------------------------ linhas de base
base = {}
for nb, arq in BASES.items():
    db, qb = le_sim_mc(arq)
    ab = np.array([d.year for d in db])
    qb = qb[(ab >= BASE[0]) & (ab <= BASE[1])]
    base[nb] = {'arquivo': arq, 'sha256': sha(arq), 'Q_media_m3s': round(float(qb.mean()), 2)}
    for k, qt in QT.items():
        base[nb]['E_' + k] = round(float(energia(qb, qt).mean()), 2)

# ------------------------------------------------------------ cenarios
linhas, faltam = [], []
for m in MODELOS:
    for s in SSPS:
        for j in JANELAS:
            rot = f'{m}_{s}_{j}'
            pasta = os.path.join(CEN, rot)
            npz, val = os.path.join(pasta, 'series_reduzidas.npz'), os.path.join(pasta, 'validacao.json')
            if not os.path.exists(npz):
                faltam.append(rot)
                continue
            v = json.load(open(val, encoding='utf-8'))
            z = np.load(npz)
            d0 = date.fromisoformat(str(z['datas_inicio']))
            q = z['Q_exutorio_diario'].astype('f8')
            anos = np.array([(d0 + timedelta(days=i)).year for i in range(len(q))])
            q = q[anos >= d0.year + ANOS_AQUECIMENTO]
            l = {'cenario': rot, 'modelo': m, 'ssp': s, 'janela': j, 'veredicto_mgb': v.get('veredicto'),
                 'Q_media_m3s': round(float(q.mean()), 2),
                 'Q_media_m3s_bruto': None}
            l.pop('Q_media_m3s_bruto')
            for nb in BASES:
                suf = '' if nb == 'power' else '_base_chirps'
                l['f_vazao' + suf] = round(float(q.mean() / base[nb]['Q_media_m3s']), 4)
                for k, qt in QT.items():
                    l['f_energia_' + k + suf] = round(float(energia(q, qt).mean() / base[nb]['E_' + k]), 4)
            l['sha256_npz'] = sha(npz)
            linhas.append(l)

os.makedirs(SAI, exist_ok=True)
if linhas:
    with open(os.path.join(SAI, 'fator_restricao_hidrica.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=';')
        w.writeheader()
        w.writerows(linhas)
    resumo = []
    for s in SSPS:
        for j in JANELAS:
            g = [l for l in linhas if l['ssp'] == s and l['janela'] == j]
            if not g:
                continue
            r = {'ssp': s, 'janela': j, 'n_gcm': len(g)}
            for c in [c for c in g[0] if c.startswith('f_')]:
                vals = [l[c] for l in g]
                r[c + '_media'] = round(float(np.mean(vals)), 4)
                r[c + '_min'] = round(float(np.min(vals)), 4)
                r[c + '_max'] = round(float(np.max(vals)), 4)
            resumo.append(r)
    with open(os.path.join(SAI, 'fator_restricao_hidrica_resumo.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(resumo[0]), delimiter=';')
        w.writeheader()
        w.writerows(resumo)

meta = {'periodo_linha_de_base': f'{BASE[0]}-{BASE[1]}', 'linha_de_base_principal': 'power',
        'linhas_de_base': base,
        'Q_turb_m3s': {k: round(v, 1) for k, v in QT.items()},
        'verificacao_proxy_ons': verif_proxy, 'vies_modelo_calibrado': vies,
        'anos_aquecimento_descartados': ANOS_AQUECIMENTO,
        'rodadas_encontradas': len(linhas), 'rodadas_faltando': faltam}
with open(os.path.join(SAI, 'fator_restricao_hidrica_meta.json'), 'w', encoding='utf-8') as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)
print(json.dumps(meta, indent=2, ensure_ascii=False))
for l in linhas:
    print(l['cenario'], l['veredicto_mgb'], l['Q_media_m3s'], l['f_vazao'],
          l['f_energia_3_unidades_30MW'], l['f_energia_4_unidades_43MW'], '| base chirps:', l['f_vazao_base_chirps'])
