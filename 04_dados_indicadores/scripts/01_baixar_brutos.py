"""Baixa os dados brutos dos indicadores de sustentabilidade energetica dos
9 estados da Amazonia Legal (AC, AM, AP, MA, MT, PA, RO, RR, TO).

Indicadores-alvo: os 12 de Nunes et al. (2026, urbe), que usaram o SIE Brasil
(MME). O SIE Brasil devolve 403; aqui se usam fontes oficiais equivalentes:
IBGE (SIDRA), Ipeadata, EPE (Anuario e BEN cap. 8), ANEEL (SIGA) e SEEG.

Regras:
- brutos nunca sao sobrescritos: o nome leva a data do download e, se o
  arquivo ja existir, o item e pulado;
- cada arquivo e conferido (tipo esperado, nao e pagina HTML de erro) antes
  de ser gravado; o SHA-256 vai para o inventario;
- caminhos derivados da posicao deste script (sem caminhos fixos).

Saidas:
    04_dados_indicadores/01_brutos/<fonte>/<arquivo>
    04_dados_indicadores/04_metadados/inventario_fontes.csv  (separador ';')

Uso:  python 01_baixar_brutos.py
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import sys
import zipfile

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.abspath(os.path.join(AQUI, os.pardir))          # 04_dados_indicadores
BRUTOS = os.path.join(DADOS, '01_brutos')
INVENTARIO = os.path.join(DADOS, '04_metadados', 'inventario_fontes.csv')
COLUNAS = ['arquivo', 'fonte', 'instituicao', 'url', 'data_download', 'periodo',
           'escala', 'variaveis', 'sha256', 'observacao']

HOJE = dt.date.today().isoformat()
UA = {'User-Agent': 'Mozilla/5.0 (coleta de dados publicos para pesquisa)'}

SIDRA = 'https://apisidra.ibge.gov.br/values'
IPEA = 'https://www.ipeadata.gov.br/api/odata4'
EPE_BEN = ('https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/'
           'PublicacoesArquivos/publicacao-145/topico-515/')
EPE_ANU = ('https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/'
           'PublicacoesArquivos/publicacao-160/topico-168/')
ANEEL_SIGA = ('https://dadosabertos.aneel.gov.br/dataset/6d90b77c-c5f5-4d81-bdec-7bc619494bb9/'
              'resource/')
SEEG_API = 'https://api.plataforma.seeg.eco.br/graphql'

# Codigos IBGE e ids de territorio do SEEG (consulta "areas" da API do SEEG, colecao 14.0)
UFS = {'RO': (11, 2012), 'AC': (12, 1971), 'AM': (13, 2788), 'RR': (14, 890),
       'PA': (15, 1825), 'AP': (16, 1996), 'TO': (17, 1591), 'MA': (21, 2146),
       'MT': (51, 274)}

SEEG_Q = ('query($t:[Int!],$y:[Int!],$g:EmissionGroupEnum!){ emissionsSummary('
          'sectorId:[477], gasId:[49], emissionTypeId:[1], territoriesIds:$t, years:$y, '
          'grouping:$g, ranking:$g, language: pt_BR){ data } }')
ANOS_SEEG = list(range(1990, 2026))


def seeg_body(territorios, agrupamento):
    v = {'y': ANOS_SEEG, 'g': agrupamento}
    if territorios:
        v['t'] = territorios
    return {'query': SEEG_Q, 'variables': v}


# ---------------------------------------------------------------------------
# Lista de itens. Cada item: fonte (subpasta), nome base, url, tipo esperado,
# metadados do inventario. 'post' = corpo JSON (APIs GraphQL).
# ---------------------------------------------------------------------------
ITENS = [
    # ---------------- IBGE / SIDRA ----------------
    dict(fonte='ibge_sidra', nome='sidra_t6579_populacao_estimada', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/6579/n3/all/v/9324/p/all',
         inst='IBGE - Estimativas de Populacao (SIDRA tabela 6579)',
         periodo='2001-2006, 2008-2009, 2011-2021, 2024-2026', escala='UF (todas)',
         var='v9324 Populacao residente estimada (pessoas)',
         obs='Sem estimativa em 2007, 2010, 2022 e 2023 (anos de contagem/censo ou nao publicados). '
             'Indicador: Populacao.'),
    dict(fonte='ibge_sidra', nome='sidra_t202_populacao_censos', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/202/n3/all/v/93/p/all/c2/0/c1/0',
         inst='IBGE - Censo Demografico (SIDRA tabela 202)',
         periodo='1970, 1980, 1991, 2000, 2010', escala='UF (todas)',
         var='v93 Populacao residente (pessoas), sexo=Total, situacao=Total',
         obs='Cobre 2000 e 2010, ausentes na tabela 6579. Indicador: Populacao.'),
    dict(fonte='ibge_sidra', nome='sidra_t4709_populacao_censo2022', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/4709/n3/all/v/93/p/all',
         inst='IBGE - Censo Demografico 2022 (SIDRA tabela 4709)',
         periodo='2022', escala='UF (todas)', var='v93 Populacao residente (pessoas)',
         obs='Cobre 2022. Indicador: Populacao.'),
    dict(fonte='ibge_sidra', nome='sidra_t5938_pib_precos_correntes', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/5938/n3/all/v/37/p/all',
         inst='IBGE - PIB dos Municipios / Contas Regionais (SIDRA tabela 5938)',
         periodo='2002-2023', escala='UF (todas)',
         var='v37 PIB a precos correntes (mil reais)',
         obs='PIB nominal por UF; PIB per capita nao e publicado por UF nas Contas Regionais '
             '2002-2023 (ver Ipeadata PIBPCE). Indicador: PIB per capita (insumo).'),
    dict(fonte='ibge_sidra', nome='sidra_t10658_ods711_acesso_eletricidade', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/10658/n3/all/v/10137,10138/p/all/c1/all',
         inst='IBGE - ODS 7.1.1 (PNAD Continua; SIDRA tabela 10658)',
         periodo='2016-2019, 2022-2025 (sem 2020 e 2021)', escala='UF (todas); situacao Total/Urbana/Rural',
         var='v10137 % de moradores em domicilios com energia eletrica; v10138 CV (%)',
         obs='Indicador ODS 7.1.1. Tabela 9740 (2016-2024, sem situacao) e a versao anterior.'),
    dict(fonte='ibge_sidra', nome='sidra_t10659_ods712_combustivel_limpo', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/10659/n3/all/v/9135,9139/p/all/c1/all',
         inst='IBGE - ODS 7.1.2 (PNAD Continua; SIDRA tabela 10659)',
         periodo='2022-2025', escala='UF (todas); situacao Total/Urbana/Rural',
         var='v9135 % de moradores em domicilios que usam combustivel limpo no preparo de alimentos; '
             'v9139 CV (%)',
         obs='Indicador ODS 7.1.2. Serie oficial por UF so existe a partir de 2022 (tabela 9731 '
             'tem 2022-2024). Lacuna 2000-2021.'),
    dict(fonte='ibge_sidra', nome='sidra_t1959_pnad_iluminacao_eletrica', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/1959/n3/all/v/137,1000137/p/all/c12058/0/c1/0/c2613/all',
         inst='IBGE - PNAD anual (SIDRA tabela 1959)',
         periodo='2001-2009, 2011-2015', escala='UF (todas)',
         var='v137 Moradores em domicilios particulares permanentes (mil pessoas) e v1000137 % do '
             'total geral, por iluminacao eletrica (Tinham/Nao tinham/Sem declaracao); '
             'rendimento=Total, situacao=Total',
         obs='Complementar ao ODS 7.1.1 antes de 2016 (PNAD antiga; metodologia diferente da PNAD '
             'Continua). PNAD antiga nao cobria a area rural de RO, AC, AM, RR, PA e AP ate 2003.'),
    dict(fonte='ibge_sidra', nome='sidra_t7435_gini_rendimento_domiciliar', ext='json', tipo='sidra',
         url=f'{SIDRA}/t/7435/n3/all/v/all/p/all',
         inst='IBGE - PNAD Continua, rendimento de todas as fontes (SIDRA tabela 7435)',
         periodo='2012-2025', escala='UF (todas)',
         var='v10681 Indice de Gini do rendimento domiciliar per capita; v10682 CV (%)',
         obs='Indicador SOC2 de Muniz et al. (2024). Em 2018 coincide com a Tabela 2 do artigo '
             '(diferenca <= 0,002).'),

    # ---------------- Ipeadata ----------------
    dict(fonte='ipeadata', nome='ipeadata_PIBPCE_pib_per_capita_estadual', ext='json', tipo='ipea',
         url=f"{IPEA}/ValoresSerie(SERCODIGO='PIBPCE')",
         inst='Ipeadata (serie PIBPCE; fonte primaria IBGE)',
         periodo='1985-2023', escala='UF (todas)',
         var='PIB Estadual per capita - precos de mercado (R$ mil de 2010 por habitante)',
         obs='Indicador: PIB per capita. Nunes et al. (2026) citam Ipea como fonte. Valores a '
             'precos constantes de 2010 (deflacionados pelo Ipea).'),
    dict(fonte='ipeadata', nome='ipeadata_PIBPMCE_pib_estadual_correntes', ext='json', tipo='ipea',
         url=f"{IPEA}/ValoresSerie(SERCODIGO='PIBPMCE')",
         inst='Ipeadata (serie PIBPMCE; fonte primaria IBGE)',
         periodo='1939-2023 (AC, AP, RO, RR desde 1970, TO desde 1989)', escala='UF (todas)',
         var='PIB Estadual - precos de mercado (R$ mil, correntes)',
         obs='Complementar ao PIB per capita.'),
    dict(fonte='ipeadata', nome='ipeadata_CONSUMOTOT_consumo_eletricidade', ext='json', tipo='ipea',
         url=f"{IPEA}/ValoresSerie(SERCODIGO='CONSUMOTOT')",
         inst='Ipeadata (serie CONSUMOTOT; fonte primaria MME/EPE)',
         periodo='1961-1996, 1998-2025', escala='Brasil, regioes e UF',
         var='Energia eletrica - consumo final (MWh)',
         obs='Indicador: demanda/consumo de eletricidade. Nao e a demanda total de energia '
             '(todas as fontes) do SIE Brasil.'),
    dict(fonte='ipeadata', nome='ipeadata_ADH_T_LUZ_pop_com_energia_censos', ext='json', tipo='ipea',
         url=f"{IPEA}/ValoresSerie(SERCODIGO='ADH_T_LUZ')",
         inst='Ipeadata (serie ADH_T_LUZ; Atlas do Desenvolvimento Humano / Censos IBGE)',
         periodo='1991, 2000, 2010', escala='UF e outros niveis',
         var='% da populacao que vive em domicilios com energia eletrica',
         obs='Complementar ao ODS 7.1.1 para 2000 e 2010.'),

    # ---------------- EPE ----------------
    dict(fonte='epe', nome='epe_BEN2026_cap8_dados_estaduais', ext='xlsx', tipo='xlsx',
         url=EPE_BEN + 'Cap%C3%ADtulo%208%20(Dados%20Estaduais)%20-%202025.xlsx',
         inst='EPE - Balanco Energetico Nacional 2026 (ano-base 2025), Capitulo 8',
         periodo='geracao total 2000-2025 (8.1.2); geracao por fonte 2011-2025 (8.1.3); '
                 'capacidade por fonte 2025 (8.4)',
         escala='Brasil, regioes e UF',
         var='Geracao eletrica total e por fonte (GWh); capacidade instalada por fonte, servico '
             'publico e autoprodutor (MW); producao de petroleo/gas; consumo residencial de '
             'eletricidade e GLP',
         obs='Indicadores: producao de energia eletrica por fonte; % fosseis/renovaveis na matriz '
             'eletrica (insumo); capacidade instalada por fonte (so 2025). 8.4 nao inclui MMGD; '
             'ano 2025 da tabela 8.4 inferido do nome do arquivo.'),
    dict(fonte='epe', nome='epe_anuario_estatistico_energia_eletrica_2026_workbook', ext='xlsx',
         tipo='xlsx', url=EPE_ANU + 'anuario-workbook.xlsx',
         inst='EPE - Anuario Estatistico de Energia Eletrica (edicao 2026, ano-base 2025)',
         periodo='capacidade e geracao por UF 2004-2025; consumo por UF 2011-2025',
         escala='Brasil, regioes e UF',
         var='Capacidade instalada total por UF (MW, tab. 2.1, inclui MMGD e autoproducao); '
             'geracao total por UF (GWh, tab. 2.5); consumo por UF e classe (GWh, tab. 3.12-3.22); '
             'consumo per capita (tab. 3.63)',
         obs='Indicadores: capacidade instalada (total), producao de eletricidade (total), consumo '
             'de eletricidade. Sem abertura por fonte e UF.'),

    # ---------------- ANEEL ----------------
    dict(fonte='aneel_siga', nome='aneel_siga_empreendimentos_geracao', ext='csv', tipo='csv',
         url=ANEEL_SIGA + '11ec447d-698d-4ab8-977f-b424d5deee6a/download/siga-empreendimentos-geracao.csv',
         inst='ANEEL - SIGA (dados abertos)',
         periodo='retrato atual (atualizacao mensal de 01/10/2026)',
         escala='usina (com UF, fonte, combustivel, potencia, data de entrada em operacao)',
         var='Empreendimentos de geracao: potencia outorgada e fiscalizada (kW), fonte, fase',
         obs='Indicador: capacidade instalada por fonte (retrato atual). Serie historica so por '
             'reconstrucao a partir da data de operacao (nao feito; usinas desativadas nao '
             'aparecem). Nao inclui MMGD.'),
    dict(fonte='aneel_siga', nome='aneel_siga_dicionario_dados', ext='pdf', tipo='pdf',
         url=ANEEL_SIGA + '25722a60-194d-4234-ab3b-b71354078402/download/'
                          'dm-siga-sistema-de-informacoes-de-geracao-da-aneel.pdf',
         inst='ANEEL - SIGA (dados abertos)', periodo='-', escala='-',
         var='Dicionario de dados do SIGA', obs='Documentacao.'),

    # ---------------- SEEG ----------------
    dict(fonte='seeg', nome='seeg_c14_energia_co2_por_estado', ext='json', tipo='seeg',
         url=SEEG_API, post=seeg_body(None, 'State'),
         inst='SEEG/Observatorio do Clima - API da plataforma (colecao 14.0)',
         periodo='1990-2025', escala='UF (todas) + "Nao Alocado"',
         var='Emissoes de CO2 (t), setor Energia, tipo Emissao, agrupado por estado',
         obs='Indicador: emissoes de CO2 pelo uso de energia. Consulta GraphQL emissionsSummary '
             '(sectorId 477, gasId 49, emissionTypeId 1). Parte das emissoes do setor fica em '
             '"Nao Alocado". API publica usada pela propria plataforma (sem login).'),
] + [
    dict(fonte='seeg', nome=f'seeg_c14_energia_co2_{uf}_por_categoria', ext='json', tipo='seeg',
         url=SEEG_API, post=seeg_body([ids[1]], 'Category'),
         inst='SEEG/Observatorio do Clima - API da plataforma (colecao 14.0)',
         periodo='1990-2025', escala=f'UF {uf}',
         var='Emissoes de CO2 (t), setor Energia, tipo Emissao, por categoria (transportes, '
             'geracao de eletricidade, industrial, residencial etc.)',
         obs=f'Abertura por categoria do setor Energia em {uf} (territoriesIds [{ids[1]}]).')
    for uf, ids in UFS.items()
]

# Fontes consultadas e nao obtidas (registradas no inventario sem arquivo)
NAO_OBTIDOS = [
    dict(fonte='mme_sie_brasil', url='https://www.mme.gov.br/SIEBRASIL/',
         inst='MME - SIE Brasil', var='Fonte usada por Nunes et al. (2026) para 9 dos 12 indicadores',
         obs_fixa='nao obtido: portal devolve HTTP {status} (acesso bloqueado); nao contornado.'),
    dict(fonte='mme_sie_brasil', url='-', inst='-',
         var='% fosseis e % renovaveis na matriz ENERGETICA por UF; demanda total de energia '
             '(todas as fontes) por UF',
         obs_fixa='nao obtido: nenhuma fonte oficial alternativa publica balanco energetico por UF '
                  '(o BEN/EPE so traz eletricidade, petroleo, gas, alcool e GLP residencial por UF). '
                  'Dependem do SIE Brasil (403) ou de balancos estaduais avulsos.'),
    dict(fonte='seeg', url='https://seeg.eco.br/wp-content/uploads/2025/12/Dados-nacionais-13.0.xlsx',
         inst='SEEG/Observatorio do Clima', checar=False,
         var='Planilha oficial "Dados nacionais" do SEEG (colecao 13.0), com abertura por estado',
         obs_fixa='nao baixado de proposito: arquivo de ~185 MB (colecao 13.0, publicado em '
                  'seeg.eco.br/dados). Usada a API da plataforma, que serve a colecao 14.0, mais '
                  'recente (arquivos seeg_c14_*). Baixar so se for preciso citar a planilha.'),
]


# ---------------------------------------------------------------------------
def sha256(caminho):
    m = hashlib.sha256()
    with open(caminho, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            m.update(b)
    return m.hexdigest()


def parece_html(conteudo):
    ini = conteudo[:600].lstrip().lower()
    return ini.startswith(b'<!doctype html') or ini.startswith(b'<html') or b'<html' in ini[:300]


def validar(conteudo, tipo):
    """Levanta ValueError se o conteudo nao for do tipo esperado."""
    if not conteudo:
        raise ValueError('resposta vazia')
    if tipo in ('xlsx',):
        if conteudo[:4] != b'PK\x03\x04':
            raise ValueError('nao e xlsx (assinatura ZIP ausente)')
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            if '[Content_Types].xml' not in z.namelist():
                raise ValueError('ZIP sem [Content_Types].xml (nao e Office Open XML)')
        return
    if tipo == 'pdf':
        if conteudo[:5] != b'%PDF-':
            raise ValueError('nao e PDF')
        return
    if parece_html(conteudo):
        raise ValueError('resposta e pagina HTML')
    if tipo == 'csv':
        txt = conteudo[:4000].decode('utf-8', errors='replace')
        primeira = txt.splitlines()[0]
        if ';' not in primeira and ',' not in primeira:
            raise ValueError('CSV sem separador na primeira linha')
        return
    d = json.loads(conteudo.decode('utf-8'))
    if tipo == 'sidra':
        if not isinstance(d, list) or len(d) < 2 or 'V' not in d[0]:
            raise ValueError('JSON do SIDRA sem linhas de dados')
    elif tipo == 'ipea':
        if not d.get('value'):
            raise ValueError('JSON do Ipeadata sem valores')
    elif tipo == 'seeg':
        if d.get('errors') or not d.get('data', {}).get('emissionsSummary', {}).get('data'):
            raise ValueError(f"resposta do SEEG sem dados: {str(d)[:200]}")


def ler_inventario():
    if not os.path.exists(INVENTARIO):
        return []
    with open(INVENTARIO, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def gravar_inventario(linhas):
    os.makedirs(os.path.dirname(INVENTARIO), exist_ok=True)
    with open(INVENTARIO, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=';')
        w.writeheader()
        for ln in linhas:   # ';' dentro do texto vira ' |' para o CSV abrir sem aspas
            w.writerow({c: str(ln.get(c, '')).replace(';', ' |') for c in COLUNAS})


def baixar(item):
    destino_dir = os.path.join(BRUTOS, item['fonte'])
    os.makedirs(destino_dir, exist_ok=True)
    nome = f"{item['nome']}_{HOJE}.{item['ext']}"
    destino = os.path.join(destino_dir, nome)
    rel = f"{item['fonte']}/{nome}"
    if os.path.exists(destino):
        print(f'  ja existe, nao sobrescrito: {rel}')
        return rel, None
    if 'post' in item:
        r = requests.post(item['url'], json=item['post'], headers=UA, timeout=600)
    else:
        r = requests.get(item['url'], headers=UA, timeout=600)
    if r.status_code != 200:
        raise ValueError(f'HTTP {r.status_code}')
    validar(r.content, item['tipo'])
    tmp = destino + '.parcial'
    with open(tmp, 'wb') as f:
        f.write(r.content)
    if os.path.exists(destino):          # protecao extra contra sobrescrita
        os.remove(tmp)
        raise ValueError('destino apareceu durante o download')
    os.rename(tmp, destino)
    print(f'  ok  {rel}  ({len(r.content):,} bytes)')
    return rel, destino


def status_http(url):
    try:
        return requests.get(url, headers=UA, timeout=60).status_code
    except requests.RequestException as e:
        return f'erro de conexao ({type(e).__name__})'


def main():
    inv = ler_inventario()
    ja = {ln['arquivo'] for ln in inv}
    falhas = []
    for it in ITENS:
        print(f"[{it['fonte']}] {it['nome']}")
        url_inv = it['url'] + (f"  [POST GraphQL; variaveis {json.dumps(it['post']['variables'])}]"
                               if 'post' in it else '')
        try:
            rel, caminho = baixar(it)
        except (requests.RequestException, ValueError) as e:
            print(f'  FALHOU: {e}')
            falhas.append(it['nome'])
            inv.append(dict(arquivo='', fonte=it['fonte'], instituicao=it['inst'], url=url_inv,
                            data_download=HOJE, periodo=it['periodo'], escala=it['escala'],
                            variaveis=it['var'], sha256='',
                            observacao=f'nao obtido: {e}. {it["obs"]}'))
            continue
        if caminho is None or rel in ja:
            continue
        inv.append(dict(arquivo=rel, fonte=it['fonte'], instituicao=it['inst'], url=url_inv,
                        data_download=HOJE, periodo=it['periodo'], escala=it['escala'],
                        variaveis=it['var'], sha256=sha256(caminho), observacao=it['obs']))
        ja.add(rel)

    chaves = {(ln['fonte'], ln['url'], ln['variaveis']) for ln in inv if not ln['arquivo']}
    for n in NAO_OBTIDOS:
        if (n['fonte'], n['url'], n['var']) in chaves:
            continue
        st = status_http(n['url']) if n['url'].startswith('http') and n.get('checar', True) else '-'
        print(f"[{n['fonte']}] nao obtido: {n['url']} -> {st}")
        inv.append(dict(arquivo='', fonte=n['fonte'], instituicao=n['inst'], url=n['url'],
                        data_download=HOJE, periodo='-', escala='UF', variaveis=n['var'],
                        sha256='', observacao=n['obs_fixa'].format(status=st)))

    gravar_inventario(inv)
    print(f'\nInventario: {INVENTARIO}')
    if falhas:
        print('Falhas:', ', '.join(falhas))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
