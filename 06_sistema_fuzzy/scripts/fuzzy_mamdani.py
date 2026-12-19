"""Motor de inferencia fuzzy (Mamdani) hierarquico, configurado por JSON.

Tudo o que define o indice (variaveis, termos, regras, operadores) fica no
arquivo de configuracao em 06_sistema_fuzzy/regras/. O codigo nao muda quando a
base de Muniz et al. (2024) for transcrita, nem na analise de sensibilidade:
basta trocar ou perturbar a configuracao.

Estrutura da configuracao
-------------------------
{
  "operadores": {"e": "min", "ou": "max", "implicacao": "min",
                 "agregacao": "max", "defuzzificacao": "centroide",
                 "pontos": 1001},
  "subsistemas": [            # avaliados na ordem; a saida de um pode ser
    {                         # entrada de outro (sistema hierarquico)
      "nome": "ambiental",
      "entradas": {"EN01": {"universo": [0, 1],
                            "termos": {"baixo": ["trap", [0, 0, 0.2, 0.5]], ...}}},
      "saida": {"nome": "I_amb", "universo": [0, 1], "termos": {...}},
      "regras": [{"se": {"EN01": "baixo", "EN02": "alto"}, "conector": "e",
                  "entao": "medio", "peso": 1.0}, ...]
    }, ...
  ],
  "saida_final": "I_final"
}

Funcoes de pertinencia: "tri" [a, b, c], "trap" [a, b, c, d],
"gauss" [media, desvio], "sino" [a, b, c] (generalized bell).
"""
import json

import numpy as np


# ------------------------------------------------------------ pertinencia
def _sobe(x, a, b):
    """0 ate a, rampa ate b, 1 depois. Com a == b vira degrau (ombro)."""
    if b <= a:
        return (x >= b).astype(float)
    return np.clip((x - a) / (b - a), 0.0, 1.0)


def _desce(x, c, d):
    if d <= c:
        return (x <= c).astype(float)
    return np.clip((d - x) / (d - c), 0.0, 1.0)


def pertinencia(tipo, p, x):
    x = np.asarray(x, dtype=float)
    if tipo == 'tri':
        a, b, c = p
        return np.minimum(_sobe(x, a, b), _desce(x, b, c))
    if tipo == 'trap':
        a, b, c, d = p
        return np.minimum(_sobe(x, a, b), _desce(x, c, d))
    if tipo == 'gauss':
        m, s = p
        return np.exp(-0.5 * ((x - m) / s) ** 2)
    if tipo == 'sino':
        a, b, c = p
        return 1.0 / (1.0 + np.abs((x - c) / a) ** (2 * b))
    raise ValueError(f'funcao de pertinencia desconhecida: {tipo}')


T_NORMAS = {'min': np.minimum, 'prod': np.multiply}
S_NORMAS = {'max': np.maximum, 'soma_prob': lambda a, b: a + b - a * b}


# ------------------------------------------------------------ defuzzificacao
def defuzzifica(metodo, x, mu):
    if mu.sum() <= 0:
        return float('nan')
    if metodo == 'centroide':
        return float((x * mu).sum() / mu.sum())
    if metodo == 'bissetriz':
        acum = np.cumsum(mu)
        return float(x[np.searchsorted(acum, acum[-1] / 2.0)])
    if metodo == 'mom':
        return float(x[mu == mu.max()].mean())
    raise ValueError(f'defuzzificacao desconhecida: {metodo}')


# ------------------------------------------------------------ um subsistema
def avalia_subsistema(sub, valores, op):
    """Devolve (saida_crisp, detalhes) de um subsistema Mamdani."""
    t_e = T_NORMAS[op.get('e', 'min')]
    s_ou = S_NORMAS[op.get('ou', 'max')]
    impl = T_NORMAS[op.get('implicacao', 'min')]
    agreg = op.get('agregacao', 'max')
    sai = sub['saida']
    x = np.linspace(sai['universo'][0], sai['universo'][1], int(op.get('pontos', 1001)))

    graus = {}
    for nome, var in sub['entradas'].items():
        v = float(np.clip(valores[nome], *var['universo']))
        graus[nome] = {t: float(pertinencia(f, p, v)) for t, (f, p) in var['termos'].items()}

    mu_saida = np.zeros_like(x)
    disparos = []
    for i, r in enumerate(sub['regras']):
        conector = t_e if r.get('conector', 'e') == 'e' else s_ou
        ativ = None
        for var, termo in r['se'].items():
            neg = termo.startswith('nao ')
            g = graus[var][termo[4:] if neg else termo]
            g = 1.0 - g if neg else g
            ativ = g if ativ is None else float(conector(ativ, g))
        ativ *= float(r.get('peso', 1.0))
        disparos.append(ativ)
        if ativ <= 0:
            continue
        f, p = sai['termos'][r['entao']]
        consequente = impl(ativ, pertinencia(f, p, x))
        mu_saida = np.maximum(mu_saida, consequente) if agreg == 'max' else mu_saida + consequente
    if agreg == 'soma':
        mu_saida = np.clip(mu_saida, 0, 1)
    y = defuzzifica(op.get('defuzzificacao', 'centroide'), x, mu_saida)
    return y, {'graus': graus, 'disparos': disparos}


# ------------------------------------------------------------ sistema inteiro
def avalia(config, entradas, detalhes=False):
    """entradas: {codigo_indicador: valor_normalizado}. Devolve {saida: valor}."""
    op = config.get('operadores', {})
    valores = dict(entradas)
    info = {}
    for sub in config['subsistemas']:
        y, d = avalia_subsistema(sub, valores, op)
        valores[sub['saida']['nome']] = y
        info[sub['nome']] = d
    saidas = {s['saida']['nome']: valores[s['saida']['nome']] for s in config['subsistemas']}
    return (saidas, info) if detalhes else saidas


def carrega(caminho):
    with open(caminho, encoding='utf-8') as f:
        return json.load(f)


# ------------------------------------------------------------ normalizacao
def normaliza(valor, minimo, maximo, polaridade='+'):
    """Min-max com limites FIXOS (ver secao 4.2 da metodologia). Polaridade '-'
    inverte, para que 1 seja sempre o mais sustentavel. Fora dos limites satura."""
    z = (np.asarray(valor, dtype=float) - minimo) / (maximo - minimo)
    z = np.clip(z, 0.0, 1.0)
    return 1.0 - z if polaridade in ('-', '−') else z
