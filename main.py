import pandas as pd
import numpy as np
from itertools import product

df_contas = pd.read_csv("contas_clientes.csv")
df_dispositivos = pd.read_csv("dispositivos_autenticados.csv")
df_transacoes = pd.read_csv("transacoes_financeiras.csv")

CONFIG_BASE = 0x5A
CONFIG_COMPLIANCE = 0x0A
MASCARA_Inferior = 0x0F

df_dispositivos["flag_inteiro"] = (
    df_dispositivos["flag_seguranca_hex"]
    .str.replace("0x", "", regex=False)
    .map(lambda valor: int(valor, 16))
    )

df_dispositivos["nibble_inferior"] = (
    df_dispositivos["flag_inteiro"] & MASCARA_Inferior)

config_inferior = CONFIG_COMPLIANCE & MASCARA_Inferior

# XOR bit a bit

df_dispositivos["divergencia"] = (
    df_dispositivos["nibble_inferior"] ^ config_inferior
    )

df_dispositivos["diagnostico"] = np.where(
    df_dispositivos["divergencia"] == 0,
    "Íntegro (Conforme)",
    "Acesso Violado"
    )

total_integros = (
    df_dispositivos["divergencia"] == 0
    ).sum()

total_violados = (
    df_dispositivos["divergencia"] > 0
    ).sum()

dispositivos_agrupados = (
    df_dispositivos
    .groupby("id_device")["id_conta"]
    .agg(
        quantidade_contas="nunique",
        contas_vinculadas=lambda contas: set(contas)
    )
    )

dispositivos_suspeitos = dispositivos_agrupados[
    dispositivos_agrupados["quantidade_contas"] > 1
    ]

#Tabela resultado da etapa 1

print("\n" + "=" * 55)
print("RESUMO FINAL DA ETAPA 1")
print("=" * 55)

etapa1 = pd.DataFrame({
    "Indicador": [
        "Acessos analisados",
        "Acessos íntegros",
        "Acessos violados",
        "Dispositivos suspeitos"
    ],
    "Quantidade": [
        len(df_dispositivos),
        total_integros,
        total_violados,
        len(dispositivos_suspeitos)
    ]
})

print(etapa1.to_string(index=False))
print("\n")

# ============================================================================
# ETAPA 2 - INTEGRIDADE CADASTRAL E ALGEBRA RELACIONAL
# ============================================================================

# Cenário 1: validação estrita.
# INNER JOIN retém somente transferências cuja conta de origem possui cadastro.

transacoes_stritas = df_transacoes.merge(
    df_contas,
    how="inner",
    left_on="id_conta_origem",
    right_on="id_conta",
    validate="many_to_one",
)

# Cenário 2: preservação integral.
# LEFT JOIN mantém todas as transferências e atribui NaN aos dados não encontrados.
transacoes_preservadas = df_transacoes.merge(
    df_contas,
    how="left",
    left_on="id_conta_origem",
    right_on="id_conta",
    validate="many_to_one",
)

# Conjuntos vetorizados das contas cadastradas e das extremidades das operações.
contas_cadastradas = set(df_contas["id_conta"].dropna())
contas_origem = set(df_transacoes["id_conta_origem"].dropna())
contas_destino = set(df_transacoes["id_conta_destino"].dropna())

# Operação de conjunto que isola eventos com origem OU destino não cadastrado.
contas_operadas = contas_origem | contas_destino
contas_fantasma = contas_operadas - contas_cadastradas
transferencias_irregulares = df_transacoes[
    df_transacoes["id_conta_origem"].isin(contas_fantasma)
    | df_transacoes["id_conta_destino"].isin(contas_fantasma)
]

# Universos para o balanço estrutural usando identificadores únicos.
k_a = contas_cadastradas
k_b = contas_origem

k_a_menos_k_b = k_a - k_b
k_b_menos_k_a = k_b - k_a
k_a_inter_k_b = k_a & k_b
k_a_uniao_k_b = k_a | k_b
k_a_diferenca_simetrica = k_a ^ k_b

diferenca_simetrica_cardinalidade = len(k_a_diferenca_simetrica)
identidade_esquerda = len(k_a_diferenca_simetrica)
identidade_direita = len(k_a_uniao_k_b) - len(k_a_inter_k_b)

# Tabela resumo da Etapa 2.
print("=" * 55)
print("RESUMO DA ETAPA 2")
print("=" * 55)

etapa2_relacional = pd.DataFrame({
    "Indicador": [
        "Eventos no log original",
        "Eventos com cadastro estrito",
        "Eventos preservados por LEFT JOIN",
        "Diferença entre cenários",
        "Transferências irregulares",
        "Montante irregular (R$)",
    ],
    "Resultado": [
        len(df_transacoes),
        len(transacoes_stritas),
        len(transacoes_preservadas),
        len(transacoes_preservadas) - len(transacoes_stritas),
        len(transferencias_irregulares),
        f"{transferencias_irregulares['valor'].sum():,.2f}",
    ],
})

print("\n2.1 - Comparação dos cenários relacionais")
print(etapa2_relacional.to_string(index=False))
print("\nOperação estrita: INNER JOIN pela coluna id_conta_origem.")
print("Operação preservadora: LEFT JOIN pela coluna id_conta_origem.")

print("\n2.2 - Operações órfãs e contas clandestinas")
print("Contas fantasma:", sorted(contas_fantasma))
print("Quantidade de contas fantasma:",
      len(contas_fantasma))
print("Quantidade de transferências irregulares:",
      len(transferencias_irregulares))
print("Montante financeiro irregular:",
      f"R$ {transferencias_irregulares['valor'].sum():,.2f}")

print("\n2.3 - Balanço de atividade das chaves")
print("K_A (cadastradas):", len(k_a))
print("K_B (contas que enviaram):", len(k_b))
print("K_A - K_B (clientes cadastrados ociosos):",
      len(k_a_menos_k_b))
print("K_B - K_A (contas clandestinas que operaram):",
      len(k_b_menos_k_a))
print("K_A intersecção K_B:",
      len(k_a_inter_k_b))
print("K_A união K_B:",
      len(k_a_uniao_k_b))
print("Identidade: |K_A Δ K_B| =", diferenca_simetrica_cardinalidade)
print("Identidade: |K_A ∪ K_B| - |K_A ∩ K_B| =",
      identidade_direita)
print("Prova: |K_A Δ K_B| =", identidade_esquerda,
      "=", identidade_direita)

print("\nClientes cadastrados ociosos:",
      sorted(k_a_menos_k_b))
print("Contas clandestinas que operaram:",
      sorted(k_b_menos_k_a))

# ==========================================
# ETAPA 3 - ESPACO COMBINATORIO,
# PROBABILIDADE CONDICIONAL E ESTATISTICA
# ==========================================

# REQUISITO 3.1 - Principio Multiplicativo
# e Lacunas Amostrais

print("\n===== REQUISITO 3.1 =====")

df_validas = transacoes_stritas.copy()

# Criacao da coluna booleana
df_validas["Acima_Limite"] = (
    df_validas["valor"] > df_validas["limite_operacional"]
)

# Definicao das quatro dimensoes
dimensoes_4d = [
    "tipo_conta",
    "regiao",
    "faixa_horaria",
    "Acima_Limite"
]

# Cardinalidade de cada dimensao
cardinalidades = df_validas[dimensoes_4d].nunique()
cardinalidades["Acima_Limite"] = 2

# Principio Multiplicativo
n_teoricos_4d = int(cardinalidades.prod())

# Contagem dos perfis observados
perfis_4d = (
    df_validas.groupby(dimensoes_4d, observed=True)
    .size()
    .rename("frequencia")
    .sort_index()
)

n_observados_4d = len(perfis_4d)
n_lacunas_4d = n_teoricos_4d - n_observados_4d

# Produto cartesiano das quatro dimensoes
todos_perfis = pd.MultiIndex.from_tuples(
    list(product(
        df_validas["tipo_conta"].dropna().unique(),
        df_validas["regiao"].dropna().unique(),
        df_validas["faixa_horaria"].dropna().unique(),
        [False, True]
    )),
    names=dimensoes_4d
)

# Identificacao das combinacoes ausentes
frequencias = perfis_4d.reindex(
    todos_perfis,
    fill_value=0
)

lacunas = frequencias[frequencias == 0]

# Exibicao dos resultados
print("\nCardinalidades:")
print(cardinalidades)

print(f"\nPerfis teoricos: {n_teoricos_4d}")
print(f"Perfis observados: {n_observados_4d}")
print(f"Lacunas amostrais: {n_lacunas_4d}")

print("\nFrequencias dos perfis:")
print(frequencias.to_frame())

print("\nCombinacoes com frequencia zero:")
print(lacunas.to_frame())

# REQUISITO 3.2 - Probabilidade Condicional Composta

print("\n===== REQUISITO 3.2 =====")

# Tabela de frequencias absolutas
tab_composta_abs = pd.crosstab(
    [
        df_validas["faixa_horaria"],
        df_validas["tipo_conta"]
    ],
    df_validas["alerta_fraude"]
)

# Matriz de probabilidade condicional
tab_composta_prob = pd.crosstab(
    [
        df_validas["faixa_horaria"],
        df_validas["tipo_conta"]
    ],
    df_validas["alerta_fraude"],
    normalize="index"
)

tab_composta_prob = tab_composta_prob.reindex(
    columns=[0, 1],
    fill_value=0
)

# Exibicao das tabelas
print("\nFrequencias absolutas:")
print(tab_composta_abs)

print("\nProbabilidades condicionais (%):")
print((tab_composta_prob * 100).round(2))

# Identificacao do perfil com maior probabilidade
maior_probabilidade = tab_composta_prob[1].max()

perfis_maior_alerta = tab_composta_prob[
    tab_composta_prob[1] == maior_probabilidade
]

print("\nPerfil ou perfis com maior probabilidade:")
print((perfis_maior_alerta * 100).round(2))

print(f"\nMaior probabilidade: {maior_probabilidade:.2%}")

# REQUISITO 3.3 - Distorcao Estatistica

print("\n===== REQUISITO 3.3 =====")

# Estatisticas agrupadas por regiao
stats_regiao = (
    df_validas.groupby("regiao")["valor"]
    .agg(
        contagem="count",
        media="mean",
        mediana="median",
        desvio_padrao="std",
        maximo="max"
    )
)

# Diferenca absoluta entre media e mediana
stats_regiao["distorcao"] = (
    stats_regiao["media"]
    - stats_regiao["mediana"]
).abs()

# Diferenca relativa percentual
# Conforme o exemplo da Aula 09
stats_regiao["diferenca_relativa_pct"] = (
    (
        stats_regiao["media"]
        / stats_regiao["mediana"].replace(
            0, float("nan")
        )
        - 1
    ) * 100
)

# Identificacao da maior distorcao absoluta
regiao_maior_distorcao = (
    stats_regiao["distorcao"].idxmax()
)

# Identificacao da maior inflacao da media
inflacao = (
    stats_regiao["media"]
    - stats_regiao["mediana"]
)

# Exibicao dos resultados
print("\nEstatisticas por regiao:")
print(stats_regiao.round(2).to_string())

print(
    "\nRegiao com maior distorcao absoluta:",
    regiao_maior_distorcao
)

if inflacao.max() > 0:
    regiao_maior_inflacao = inflacao.idxmax()

    print(
        "Regiao com maior inflacao da media:",
        regiao_maior_inflacao
    )

    print(
        stats_regiao.loc[
            regiao_maior_inflacao
        ].round(2)
    )
else:
    print("Nenhuma regiao possui media acima da mediana.")
