"""Monta o painel bruto em formato longo (uf;ano;indicador;valor;unidade;fonte)
com os valores exatamente como vieram das fontes baixadas por 01_baixar_brutos.py.

Sem harmonizacao: nada de calculo de percentuais, somas de usinas, conversao de
unidades, interpolacao ou preenchimento. Linhas sem valor numerico na fonte
('-', '...', 'X', vazio) ficam de fora e sao contadas no resumo.

Escopo: 9 estados da Amazonia Legal, anos >= 2000.
Le:   04_dados_indicadores/01_brutos/<fonte>/  (versao mais recente de cada arquivo)
Grava: 04_dados_indicadores/02_processados/painel_bruto_longo.csv

Uso:  python 02_painel_bruto_longo.py
"""
import csv
import glob
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.abspath(os.path.join(AQUI, os.pardir))
BRUTOS = os.path.join(DADOS, '01_brutos')
SAIDA = os.path.join(DADOS, '02_processados', 'painel_bruto_longo.csv')

ANO_MIN = 2000
COD_UF = {'11': 'RO', '12': 'AC', '13': 'AM', '14': 'RR', '15': 'PA', '16': 'AP',
          '17': 'TO', '21': 'MA', '51': 'MT'}
NOME_UF = {'rondonia': 'RO', 'acre': 'AC', 'amazonas': 'AM', 'roraima': 'RR', 'para': 'PA',
           'amapa': 'AP', 'tocantins': 'TO', 'maranhao': 'MA', 'mato grosso': 'MT'}

linhas = []
descartes = defaultdict(int)


def sem_acento(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', s).strip().lower()


def slug(s):
    return re.sub(r'[^a-z0-9]+', '_', sem_acento(s)).strip('_')


def uf_por_nome(nome):
    return NOME_UF.get(sem_acento(nome)) if nome is not None else None


def recente(padrao):
    arqs = sorted(glob.glob(os.path.join(BRUTOS, padrao)))
    if not arqs:
        raise FileNotFoundError(padrao)
    return arqs[-1]


def rel(caminho):
    return os.path.relpath(caminho, BRUTOS).replace(os.sep, '/')


def add(uf, ano, indicador, valor, unidade, fonte):
    if uf is None:
        return
    try:
        ano = int(str(ano)[:4])
    except ValueError:
        return
    if ano < ANO_MIN:
        return
    if isinstance(valor, str):
        v = valor.strip()
        try:
            valor = float(v)
        except ValueError:
            descartes[(indicador, v)] += 1
            return
    if valor is None:
        descartes[(indicador, 'vazio')] += 1
        return
    linhas.append((uf, ano, indicador, valor, unidade, fonte))


# ------------------------------------------------------------------ SIDRA
def sidra(padrao, indicador, unidade, filtro=None, var=None):
    f = recente(padrao)
    d = json.load(open(f, encoding='utf-8'))
    cab = d[0]
    chave = {v: k for k, v in cab.items()}
    k_uf = chave['Unidade da Federação (Código)']
    k_ano = chave['Ano (Código)']
    k_var = chave['Variável (Código)']
    tab = re.search(r'_t(\d+)_', os.path.basename(f)).group(1)
    for r in d[1:]:
        if var and r[k_var] != var:
            continue
        if filtro and not all(r[chave[c]] == v for c, v in filtro.items()):
            continue
        add(COD_UF.get(r[k_uf]), r[k_ano], indicador, r['V'], unidade,
            f'IBGE/SIDRA t{tab} v{r[k_var]} [{rel(f)}]')


sidra('ibge_sidra/sidra_t6579_*.json', 'populacao', 'pessoas')
sidra('ibge_sidra/sidra_t202_*.json', 'populacao', 'pessoas', var='93')
sidra('ibge_sidra/sidra_t4709_*.json', 'populacao', 'pessoas', var='93')
sidra('ibge_sidra/sidra_t5938_*.json', 'pib_precos_correntes', 'mil R$')
sidra('ibge_sidra/sidra_t10658_*.json', 'ods711_pct_moradores_domicilios_com_energia_eletrica', '%',
      filtro={'Situação do domicílio (Código)': '6795'}, var='10137')
sidra('ibge_sidra/sidra_t10659_*.json', 'ods712_pct_moradores_domicilios_combustivel_limpo_cozinhar',
      '%', filtro={'Situação do domicílio (Código)': '6795'}, var='9135')
sidra('ibge_sidra/sidra_t1959_*.json', 'pnad_moradores_dpp_total', 'mil pessoas',
      filtro={'Iluminação elétrica (Código)': '0'}, var='137')
sidra('ibge_sidra/sidra_t1959_*.json', 'pnad_moradores_dpp_com_iluminacao_eletrica', 'mil pessoas',
      filtro={'Iluminação elétrica (Código)': '99676'}, var='137')
sidra('ibge_sidra/sidra_t1959_*.json', 'pnad_pct_moradores_dpp_com_iluminacao_eletrica', '%',
      filtro={'Iluminação elétrica (Código)': '99676'}, var='1000137')
sidra('ibge_sidra/sidra_t7435_*.json', 'gini_rendimento_domiciliar_per_capita', 'indice', var='10681')


# ------------------------------------------------------------------ Ipeadata
def ipea(serie, indicador, unidade):
    f = recente(f'ipeadata/ipeadata_{serie}_*.json')
    for r in json.load(open(f, encoding='utf-8'))['value']:
        if r['NIVNOME'] != 'Estados':
            continue
        add(COD_UF.get(str(r['TERCODIGO'])), r['VALDATA'][:4], indicador, r['VALVALOR'], unidade,
            f'Ipeadata {serie} [{rel(f)}]')


ipea('PIBPCE', 'pib_per_capita_precos_2010', 'mil R$ de 2010 por habitante')
ipea('PIBPMCE', 'pib_precos_correntes', 'mil R$')
ipea('CONSUMOTOT', 'consumo_eletricidade', 'MWh')
ipea('ADH_T_LUZ', 'adh_pct_pop_domicilios_com_energia_eletrica', '%')


# ------------------------------------------------------------------ EPE Anuario
def tabela_anos_por_uf(ws, indicador, unidade, fonte):
    """Tabela com uma linha de anos (cabecalho) e linhas por UF."""
    anos = None
    for r in ws.iter_rows(values_only=True):
        if anos is None:
            cand = {i: int(str(x)) for i, x in enumerate(r)
                    if x is not None and re.fullmatch(r'(19|20)\d\d', str(x).strip())}
            if len(cand) >= 3:
                anos = cand
            continue
        nome = next((x for x in r if x is not None), None)   # 1a celula preenchida
        uf = uf_por_nome(nome) if isinstance(nome, str) else None
        if uf:
            for i, a in anos.items():
                add(uf, a, indicador, r[i], unidade, fonte)


f_anu = recente('epe/epe_anuario_estatistico_energia_eletrica_*_workbook_*.xlsx')
wb = openpyxl.load_workbook(f_anu, read_only=True, data_only=True)
tabela_anos_por_uf(wb['Tabela 2.1'], 'capacidade_instalada_total', 'MW',
                   f'EPE Anuario tab. 2.1 (inclui autoproducao e MMGD) [{rel(f_anu)}]')
tabela_anos_por_uf(wb['Tabela 2.5'], 'geracao_eletrica_total', 'GWh',
                   f'EPE Anuario tab. 2.5 (inclui autoproducao e MMGD) [{rel(f_anu)}]')
tabela_anos_por_uf(wb['Tabela 3.12'], 'consumo_eletricidade', 'GWh',
                   f'EPE Anuario tab. 3.12 (consumo na rede, sem autoconsumo de MMGD) [{rel(f_anu)}]')
tabela_anos_por_uf(wb['Tabela 3.15'], 'consumo_eletricidade_residencial', 'GWh',
                   f'EPE Anuario tab. 3.15 (consumo residencial) [{rel(f_anu)}]')
wb.close()

# ------------------------------------------------------------------ EPE BEN cap. 8
f_ben = recente('epe/epe_BEN*_cap8_dados_estaduais_*.xlsx')
wb = openpyxl.load_workbook(f_ben, read_only=True, data_only=True)

# 8.1.2: geracao eletrica total por UF (primeiro bloco de anos; o segundo e alcool)
anos = None
for r in wb['8.1.2'].iter_rows(values_only=True):
    if anos is None:
        cols = [(i, x) for i, x in enumerate(r) if isinstance(x, int) and 1970 <= x <= 2100]
        if len(cols) >= 3:
            anos, ult = {}, 0
            for i, a in cols:
                if a <= ult:
                    break
                anos[i], ult = a, a
        continue
    uf = uf_por_nome(r[0]) if isinstance(r[0], str) else None
    if uf:
        for i, a in anos.items():
            add(uf, a, 'geracao_eletrica_total', r[i], 'GWh', f'EPE BEN cap. 8 tab. 8.1.2 [{rel(f_ben)}]')

# 8.1.3: geracao por fonte, blocos "ANO BASE AAAA"
ano, cab = None, None
for r in wb['8.1.3'].iter_rows(values_only=True):
    txt = [x for x in r if x is not None]
    if not txt:
        continue
    m = re.match(r'ANO BASE (\d{4})', str(txt[0]).strip().upper())
    if m:
        ano, cab = int(m.group(1)), None
        continue
    if ano and isinstance(r[0], str) and sem_acento(r[0]).startswith('estado'):
        cab = {i: slug(str(x).split('\n')[0]) for i, x in enumerate(r) if x is not None and i > 0}
        cab = {i: n for i, n in cab.items() if n != 'state'}   # coluna de rotulo em ingles
        continue
    uf = uf_por_nome(r[0]) if isinstance(r[0], str) else None
    if uf and ano and cab:
        for i, nome in cab.items():
            ind = 'geracao_eletrica_total' if nome == 'geracao_total' else f'geracao_eletrica_{nome}'
            add(uf, ano, ind, r[i], 'GWh', f'EPE BEN cap. 8 tab. 8.1.3 (ano base {ano}) [{rel(f_ben)}]')

# 8.4: capacidade instalada por fonte e tipo (SP/APE/TOTAL), ano-base 2025 (nome do arquivo)
ANO_84 = int(re.search(r'BEN(\d{4})', os.path.basename(f_ben)).group(1)) - 1
fontes_lin, tipos_lin = None, None
for r in wb['8.4 '].iter_rows(values_only=True):
    txt = [x for x in r if x is not None]
    if txt and isinstance(txt[0], str) and txt[0].startswith('TABELA 8.4.a'):
        break                                   # fim da tabela em MW
    if txt and isinstance(r[0], str) and sem_acento(r[0]) == 'estado':
        fontes_lin = r
        continue
    if fontes_lin is not None and tipos_lin is None and txt and txt[0] == 'SP':
        tipos_lin = r
        mapa, fonte_atual = {}, None
        for i in range(1, len(r)):
            if fontes_lin[i] is not None and str(fontes_lin[i]).strip() not in ('STATE', ''):
                fonte_atual = slug(fontes_lin[i])
            if r[i] is not None and fonte_atual:
                mapa[i] = f'{fonte_atual}_{slug(r[i])}'
        continue
    uf = uf_por_nome(r[0]) if isinstance(r[0], str) else None
    if uf and tipos_lin is not None:
        for i, nome in mapa.items():
            add(uf, ANO_84, f'capacidade_instalada_{nome}', r[i], 'MW',
                f'EPE BEN cap. 8 tab. 8.4 (sem MMGD; SP=servico publico, APE=autoprodutor; '
                f'ano {ANO_84} inferido da edicao) [{rel(f_ben)}]')
wb.close()

# ------------------------------------------------------------------ SEEG
f = recente('seeg/seeg_c14_energia_co2_por_estado_*.json')
for bloco in json.load(open(f, encoding='utf-8'))['data']['emissionsSummary']['data']:
    for p in bloco['data']:
        add(uf_por_nome(bloco['name']), p['year'], 'emissoes_co2_energia', p['value'], 't CO2',
            f'SEEG colecao 14.0, setor Energia, CO2, Emissao [{rel(f)}]')
for sig in COD_UF.values():
    f = recente(f'seeg/seeg_c14_energia_co2_{sig}_por_categoria_*.json')
    for bloco in json.load(open(f, encoding='utf-8'))['data']['emissionsSummary']['data']:
        for p in bloco['data']:
            add(sig, p['year'], f'emissoes_co2_energia_{slug(bloco["name"])}', p['value'], 't CO2',
                f'SEEG colecao 14.0, setor Energia, CO2, Emissao, por categoria [{rel(f)}]')

# ------------------------------------------------------------------ saida
os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
linhas.sort(key=lambda x: (x[2], x[0], x[1], x[5]))
with open(SAIDA, 'w', encoding='utf-8', newline='') as fo:
    w = csv.writer(fo, delimiter=';')
    w.writerow(['uf', 'ano', 'indicador', 'valor', 'unidade', 'fonte'])
    for uf, ano, ind, v, un, fonte in linhas:
        w.writerow([uf, ano, ind, repr(float(v)) if not float(v).is_integer() else int(v), un,
                    fonte.replace(';', ',')])

print(f'{len(linhas)} linhas -> {SAIDA}')
cob = defaultdict(lambda: defaultdict(set))
for uf, ano, ind, v, un, fonte in linhas:
    cob[ind][uf].add(ano)
print('\nCobertura (indicador: anos min-max, n anos, UFs):')
for ind in sorted(cob):
    anos_t = set().union(*cob[ind].values())
    ufs = sorted(cob[ind])
    print(f'  {ind}: {min(anos_t)}-{max(anos_t)} ({len(anos_t)} anos), {len(ufs)} UF '
          f'{"" if len(ufs) == 9 else ufs}')
if descartes:
    print('\nValores nao numericos descartados (indicador, marca): n')
    for k, n in sorted(descartes.items()):
        print(f'  {k}: {n}')
sys.exit(0)
