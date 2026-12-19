# AESI – Amazônia Legal: reprodução, extensão e teste de estresse hídrico

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25405519.svg)](https://doi.org/10.5281/zenodo.25405519)

Código, dados e saídas do artigo:

> ESQUERDO, P. R. C.; PEREIRA, R. S. **A forma de reposição pesa mais que a seca**: reprodução, extensão e teste de estresse hídrico de um índice fuzzy de sustentabilidade energética da Amazônia Legal. Manuscrito submetido ao *Journal of Engineering Research* (Atena Editora), 2026.

O trabalho reproduz o índice fuzzy de sustentabilidade energética da Amazônia Legal (AESI) de Muniz *et al.* (2024) para 2018, estende a série para 2012–2024 numa régua fixa, projeta o índice para 2035 com as taxas do PDE 2035 e testa o efeito de uma redução hidrológica na UHE Curuá-Una, sob cenários CMIP6, sobre o índice do Pará.

*English summary: code, data and outputs for a reproduction (2018), extension (2012–2024), 2035 projection and hydrological stress test of the fuzzy Amazon Energy Sustainability Index (AESI) of Muniz et al. (2024). Python 3.11; run order below.*

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `04_dados_indicadores` | coleta dos dados públicos (`01_brutos`), painel estado × ano (`02_processados`), série dos 10 indicadores (`03_consolidados`) e inventário das fontes com URL, data de download e SHA-256 (`04_metadados`) |
| `05_hidrologia_curua_una` | operação observada da UHE Curuá-Una (ONS) e fatores de restrição hídrica por cenário CMIP6 |
| `06_sistema_fuzzy` | sistema de inferência Mamdani, configuração do AESI (`regras/muniz_2024.json`, 288 regras) e testes |
| `07_reproducao_historica` | reprodução de 2018, identificação das regras, calibração da 2ª etapa, verificação e índice 2012–2024 |
| `08_cenarios_projecao` | premissas, indicadores projetados e AESI de 2035 por cenário |
| `09_sensibilidade_incertezas` | análise de sensibilidade do AESI de 2035 |
| `10_figuras_tabelas` | scripts das figuras e as figuras do artigo |

## Como reproduzir

Python 3.11.

```
pip install -r requirements.txt
python -m pytest 06_sistema_fuzzy/testes
python 06_sistema_fuzzy/scripts/gera_config_muniz_2024.py
python 07_reproducao_historica/scripts/01_reproduz_muniz_2024.py
python 07_reproducao_historica/verificacao/verificar_reproducao.py 07_reproducao_historica/saidas/aesi_reproduzido_2018.csv
python 07_reproducao_historica/scripts/02_identifica_regras_1a_etapa.py
python 07_reproducao_historica/scripts/03_calibra_2a_etapa_validacao_cruzada.py
python 04_dados_indicadores/scripts/03_serie_indicadores_muniz.py
python 07_reproducao_historica/scripts/04_indice_historico.py
python 08_cenarios_projecao/scripts/01_projeta_2035.py
python 09_sensibilidade_incertezas/scripts/01_sensibilidade_2035.py
python 10_figuras_tabelas/scripts/01_figuras_aesi.py
python 10_figuras_tabelas/scripts/02_figura_pertinencia.py
python 10_figuras_tabelas/scripts/03_figuras_guia.py
```

Todas as saídas já estão no repositório. Rodar os passos acima a partir delas reproduz os mesmos arquivos. Os caminhos são derivados da posição de cada script.

Para coletar os dados brutos de novo: `python 04_dados_indicadores/scripts/01_baixar_brutos.py` e depois `02_painel_bruto_longo.py`. As fontes podem ter sido atualizadas desde o download original; as versões usadas estão identificadas pelo SHA-256 em `04_dados_indicadores/04_metadados/inventario_fontes.csv`.

## O que não está aqui

- **Simulações hidrológicas.** Os fatores de restrição hídrica (`05_hidrologia_curua_una/saidas/fator_restricao_hidrica*.csv` e `fator_queda_variavel*.csv`) vêm de vazões diárias simuladas pelo MGB-IPH para a bacia do Curuá-Una: o modelo foi calibrado com chuva CHIRPS (2000–2009), a linha de base foi forçada com o NASA POWER (1983–2003) e as 18 rodadas futuras combinam 3 modelos CMIP6 (ACCESS-CM2, MPI-ESM1-2-HR, MRI-ESM2-0), 2 cenários (SSP2-4.5 e SSP5-8.5) e 3 janelas, com correção de viés por mapeamento de quantis (QDM). Essas simulações não são distribuídas aqui. Os scripts `02_fator_restricao_hidrica.py` e `03_fator_queda_variavel.py` documentam o cálculo e leem as entradas de uma pasta indicada na variável de ambiente `AESI_HIDRO` (padrão: `dados_externos/hidrologia`), com esta estrutura:

  ```
  ons_bruto/DADOS_HIDROLOGICOS_RES_*.csv           dados hidrológicos de reservatórios do ONS
  mgb/simulacao_calibrada_chirps/SIM_MC_1829.TXT
  mgb/linha_base_power/SIM_MC_1829.TXT
  mgb/cmip6/<modelo>_<ssp>_<janela>/series_reduzidas.npz
  mgb/QOBS.qob
  energia/resumo_produtibilidade.csv
  ```

  Os SHA-256 de cada entrada usada estão nos arquivos `*_meta.json` da mesma pasta de saídas.
- **Geometrias dos mapas** (malha estadual do IBGE de 2023, bacia, rio e localização da UHE), lidas de `AESI_GEO` (padrão: `dados_externos/geo`) por `04_mapas.py`. O mapa de localização (`m4_localizacao_relevo.png`) está incluído só como figura.
- **Documentos de terceiros**: o PDF de Muniz *et al.* (2024), as notas técnicas da ANA e da EPE e os cadernos do PDE 2035. As tabelas do artigo de referência usadas na reprodução estão transcritas em `04_dados_indicadores/01_brutos/muniz_2024_tabelas`. A base SIGA da ANEEL (8 MB, com nomes de pessoas físicas) também não é redistribuída: o script de coleta a baixa dos dados abertos da ANEEL.

## Licença

Código sob a licença MIT (`LICENSE`). Dados derivados, saídas e figuras sob CC BY 4.0. Os dados brutos continuam sob as condições de cada fonte (IBGE, Ipea, EPE, ANEEL, ANA, ONS e SEEG).

## Como citar

Cite o artigo acima e este repositório: ESQUERDO, P. R. C.; PEREIRA, R. S. **AESI – Amazônia Legal**: reprodução, extensão e teste de estresse hídrico. Versão 1.0.0. Zenodo, 2026. DOI: https://doi.org/10.5281/zenodo.25405519. O DOI de conceito, que aponta sempre para a versão mais recente, é https://doi.org/10.5281/zenodo.25405518.

## Referência

MUNIZ, R. N.; SÁ, J. A. S.; ROCHA, B. R. P.; BURATTO, W. G.; NIED, A.; COSTA, C. T. A new Brazilian Amazon energy sustainability index based on fuzzy systems. **Journal of Intelligent & Fuzzy Systems**, v. 46, n. 1, p. 2433-2446, 2024. DOI: https://doi.org/10.3233/JIFS-235750.
