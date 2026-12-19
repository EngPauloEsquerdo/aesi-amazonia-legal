# Premissas dos cenários de projeção

Versão 1, 27/10/2026. Contribuição original (C). Esta é a versão **usada** no script `08_cenarios_projecao/scripts/01_projeta_2035.py`. A versão 0 era um rascunho com regras previstas e foi substituída por esta.

## Horizonte e base

- **Ano-alvo: 2035**, o horizonte do PDE 2035 (EPE/MME, publicado no DOU em 02/07/2026). A hidrologia correspondente é a janela 2021–2040 do CMIP6.
- **Ano-base: 2024**, o último com as 10 variáveis observadas. São 11 anos até 2035.
- **Geração:** base na média de 2022–2024 por fonte, para suavizar a hidrologia de um único ano.

## Fontes oficiais (em `01_premissas/fontes/`)

| Arquivo | SHA-256 (início) | Uso |
|---|---|---|
| `PDE2035_Caderno_Demanda_Eletricidade.pdf` (EPE, rev. MME 14/09/2025) | `b618345f…` | carga por subsistema, p. 25 |
| `PDE2035_Relatorio_Final.pdf` (EPE/MME, aprovado) | `836f13e0…` | PIB, consumo residencial e consumo final de energia |
| IBGE, Projeções da População, revisão 2024, tab. 4 (`04_dados_indicadores/01_brutos/ibge_sidra/`) | `01696449…` | população por UF |

## Regra por variável

| Variável | Regra para 2035 | Taxa ou fonte | Ordem de preferência |
|---|---|---|---|
| Pop | 2024 × crescimento da projeção IBGE, com a média de 2035 e 2036 (mesma convenção do artigo) | IBGE revisão 2024 | projeção oficial direta |
| GDP (real, t−1) | 2023 × (1 + g)¹¹ | g = 2,8% a.a. (referência); 1,9% e 3,9% nas variantes | derivada do PDE (taxa nacional, sem regionalização) |
| TFC | 2024 × (1 + r)¹¹ | carga do subsistema: Norte 3,3% (PA, AP, AM, RR, TO, MA); SE/CO 3,1% (RO, AC, MT). Variantes: 2,9/2,6% e 4,1/4,8% | derivada do PDE |
| REC | 2024 × 1,030¹¹ | consumo residencial, Brasil, 3,0% a.a. | derivada do PDE |
| GNI (Gini) | persistência do valor de 2024 | — | persistência declarada |
| TCO2 | 2024 × 1,019¹¹ | consumo final de energia, 1,9% a.a. | derivada do PDE |
| ARH | área de 2025 | o PDE 2035 só prevê uma UHE nova na Amazônia Legal, a Bem Querer (RR, 650 MW), em 2035 (Relatório Final, p. 85, 95 e 400); ela fica fora do E0 e entra na variante E0-BQ | persistência declarada |
| Geração por fonte | média 2022–2024 × (1 + r)¹¹, com o mix constante e a geração acompanhando a carga do subsistema | mesma r do TFC | derivada do PDE |

## Cenários

| Código | Energia | Hidrologia | Reposição da energia perdida |
|---|---|---|---|
| E0 | PDE 2035, referência | sem restrição (f = 1) | — |
| E0-H245-a | idem | f do SSP2-4.5, 2021–2040, média de 3 GCM = **0,808** | nenhuma |
| E0-H245-b | idem | idem | térmica a gás |
| E0-H585-a | idem | f do SSP5-8.5 = **0,742** | nenhuma |
| E0-H585-b | idem | idem | térmica a gás |
| E0-BQ (variante) | E0 + UHE Bem Querer em RR: +553 km² de reservatório e +389 MWmed (3.408 GWh/ano) de energia firme (EVTE da EPE, 2015, na NT EPE-DEE-NT-032/2017, guardada em `04_dados_indicadores/01_brutos/reservatorios/`) | sem restrição | — |

O fator f é o da energia gerável da UHE Curuá-Una com 4 unidades (262 m³/s), a configuração atual. Ele vem de `05_hidrologia_curua_una/saidas/fator_restricao_hidrica_resumo.csv`.

**Alcance:** no cenário principal, f se aplica só à geração hidrelétrica do **Pará**, o estado da bacia. Aplicá-lo a todos os estados é uma variante de sensibilidade, porque extrapola uma bacia para a região.

**Reposição térmica (H-b):**
- a energia hidrelétrica perdida vira geração não renovável;
- o TCO2 sobe 404 t CO₂ por GWh reposto. O valor vem do IPCC para gás natural (56,1 t CO₂/TJ) com eficiência de 50%.

## Limitações declaradas

1. As taxas do PDE são nacionais ou por subsistema. A repartição por UF assume que cada estado cresce à taxa do seu subsistema.
2. Com os limites fixos de 2018, o SOC1 (consumo residencial per capita) satura em 1 em todos os estados em 2035. Ele deixa de diferenciar os estados, o que é uma limitação da âncora em 2018.
3. O fator f é de uma única bacia de 16,5 mil km² e é usado como teste de estresse, não como previsão.
