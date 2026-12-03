import pandas as pd
import numpy as np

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


# ============================================================================
# ETAPA 3 - ESPAÇO COMBINATÓRIO, PROBABILIDADE E ESTATÍSTICA
# ============================================================================

# ============================================================================
# 3.1 - PRINCÍPIO MULTIPLICATIVO E LACUNAS AMOSTRAIS
# ============================================================================

print("\n" + "=" * 65)
print("ETAPA 3.1 - ESPAÇO COMBINATÓRIO E LACUNAS AMOSTRAIS")
print("=" * 65)

# 1. Considerar somente transações com conta de origem cadastrada.
# Utilizamos a base estrita criada na Etapa 2.
transacoes_validas_etapa3 = transacoes_stritas.copy()

# 2. Adaptar o nome da coluna de limite.
# ATENÇÃO: limite_operacional está sendo usado provisoriamente
transacoes_validas_etapa3["limite_diario"] = (
    transacoes_validas_etapa3["limite_operacional"]
)

colunas_etapa3_1 = [
    "tipo_conta",
    "regiao",
    "faixa_horaria",
    "valor",
    "limite_diario"
]

transacoes_validas_etapa3 = transacoes_validas_etapa3.dropna(
    subset=colunas_etapa3_1
).copy()

transacoes_validas_etapa3["Acima_Limite"] = (
    transacoes_validas_etapa3["valor"]
    > transacoes_validas_etapa3["limite_diario"]
)

dimensoes_perfis = [
    "tipo_conta",
    "regiao",
    "faixa_horaria",
    "Acima_Limite"
]

categorias_perfis = [
    sorted(
        transacoes_validas_etapa3[coluna].unique().tolist(),
        key=str
    )
    for coluna in dimensoes_perfis
]

quantidade_perfis_teoricos = np.prod(
    [len(categorias) for categorias in categorias_perfis]
)

frequencias_perfis = (
    transacoes_validas_etapa3
    .groupby(dimensoes_perfis)
    .size()
)


# ============================================================================
# 3.2 - PROBABILIDADE CONDICIONAL COMPOSTA
# ============================================================================

print("\n" + "=" * 65)
print("ETAPA 3.2 - PROBABILIDADE CONDICIONAL COMPOSTA")
print("=" * 65)

#Considera somente transações com origem e destino cadastrados.
transacoes_validas_3_2 = df_transacoes[
    df_transacoes["id_conta_origem"].isin(contas_cadastradas)
    & df_transacoes["id_conta_destino"].isin(contas_cadastradas)
].copy()

#Associa tipo de conta e região da conta de origem.
transacoes_validas_3_2 = transacoes_validas_3_2.merge(
    df_contas[["id_conta", "tipo_conta", "regiao"]],
    how="inner",
    left_on="id_conta_origem",
    right_on="id_conta",
    validate="many_to_one"
)

# Adaptar o nome do indicador solicitado no enunciado.
# No CSV original, a coluna disponível é alerta_fraude.
transacoes_validas_3_2["alerta_sistema"] = (
    transacoes_validas_3_2["alerta_fraude"]
)

transacoes_validas_3_2 = transacoes_validas_3_2.dropna(
    subset=["faixa_horaria", "tipo_conta", "alerta_sistema"]
).copy()

#Constrói a matriz de probabilidade condicional.
matriz_probabilidades = pd.crosstab(
    [
        transacoes_validas_3_2["faixa_horaria"],
        transacoes_validas_3_2["tipo_conta"]
    ],
    transacoes_validas_3_2["alerta_sistema"],
    normalize="index"
)

#Garanti a apresentação das duas categorias de alerta.
matriz_probabilidades = matriz_probabilidades.reindex(
    columns=[0, 1],
    fill_value=0
)

matriz_probabilidades.columns = [
    "Probabilidade_Sem_Alerta",
    "Probabilidade_Com_Alerta"
]

print("\nMATRIZ DE PROBABILIDADES CONDICIONAIS:")
print(matriz_probabilidades.round(4).to_string())

perfil_maior_alerta = (
    matriz_probabilidades["Probabilidade_Com_Alerta"].idxmax()
)

maior_probabilidade = (
    matriz_probabilidades["Probabilidade_Com_Alerta"].max()
)

print("\nPERFIL COM MAIOR PROBABILIDADE DE ALERTA:")
print("Faixa horária:", perfil_maior_alerta[0])
print("Tipo de conta:", perfil_maior_alerta[1])
print(
    "Probabilidade de alerta:",
    f"{maior_probabilidade:.2%}"
)

#Cria tabela de resultados.
resultado_etapa3_2 = (
    matriz_probabilidades.reset_index()
)

print("\nRESUMO DA ETAPA 3.2:")
print(resultado_etapa3_2.to_string(index=False))

espaco_combinatorio = pd.MultiIndex.from_product(
    categorias_perfis,
    names=dimensoes_perfis
)

frequencias_completas = frequencias_perfis.reindex(
    espaco_combinatorio,
    fill_value=0
)

lacunas_amostrais = frequencias_completas[
    frequencias_completas == 0
]

perfis_observados = (
    frequencias_completas > 0
).sum()

quantidade_lacunas = len(lacunas_amostrais)

#Exibi os resultados.
print("\nDIMENSÕES ANALISADAS:")
for coluna, categorias in zip(dimensoes_perfis, categorias_perfis):
    print(f"{coluna}: {len(categorias)} categorias")

print("\nRESULTADO DO PRINCÍPIO MULTIPLICATIVO:")
print(
    "Total de perfis teóricos:",
    quantidade_perfis_teoricos
)

print("Perfis efetivamente observados:", perfis_observados)

print("Lacunas amostrais:", quantidade_lacunas)

print("\nCOMBINAÇÕES COM FREQUÊNCIA ZERO:")
print(lacunas_amostrais.to_string())

resumo_etapa3_1 = pd.DataFrame({
    "Indicador": [
        "Transações válidas analisadas",
        "Perfis teóricos possíveis",
        "Perfis observados",
        "Lacunas amostrais"
    ],
    "Quantidade": [
        len(transacoes_validas_etapa3),
        quantidade_perfis_teoricos,
        perfis_observados,
        quantidade_lacunas
    ]
   
# ============================================================================
# 3.3 - DISTORÇÃO ESTATÍSTICA: MÉDIA VERSUS MEDIANA
# ============================================================================

print("\n" + "=" * 65)
print("ETAPA 3.3 - DISTORÇÃO ESTATÍSTICA")
print("=" * 65)

transacoes_validas_3_3 = df_transacoes[
    df_transacoes["id_conta_origem"].isin(contas_cadastradas)
    & df_transacoes["id_conta_destino"].isin(contas_cadastradas)
].copy()

transacoes_validas_3_3 = transacoes_validas_3_3.merge(
    df_contas[["id_conta", "regiao"]],
    how="inner",
    left_on="id_conta_origem",
    right_on="id_conta",
    validate="many_to_one"
)

transacoes_validas_3_3 = transacoes_validas_3_3.dropna(
    subset=["regiao", "valor"]
).copy()

transacoes_validas_3_3["valor"] = pd.to_numeric(
    transacoes_validas_3_3["valor"],
    errors="coerce"
)

transacoes_validas_3_3 = transacoes_validas_3_3.dropna(
    subset=["valor"]
)

# Agrupa por região e calcula as estatísticas solicitadas.
estatisticas_regionais = (
    transacoes_validas_3_3
    .groupby("regiao")["valor"]
    .agg(
        quantidade_transacoes="count",
        media="mean",
        mediana="median",
        desvio_padrao="std",
        valor_maximo="max"
    )
)

#Calcula a distorção entre média e mediana.
estatisticas_regionais["distorcao_media_mediana"] = (
    estatisticas_regionais["media"]
    - estatisticas_regionais["mediana"]
).abs()

#Ordena regiões pela maior distorção.
estatisticas_regionais = estatisticas_regionais.sort_values(
    by="distorcao_media_mediana",
    ascending=False
)

#Apresenta os resultados.
print("\nESTATÍSTICAS FINANCEIRAS POR REGIÃO:")
print(estatisticas_regionais.round(2).to_string())

#Identifica a região com maior diferença entre média e mediana.
regiao_maior_distorcao = (
    estatisticas_regionais["distorcao_media_mediana"].idxmax()
)

print("\nREGIÃO COM MAIOR DISTORÇÃO ESTATÍSTICA:")
print("Região:", regiao_maior_distorcao)

print(
    "Diferença entre média e mediana: R$",
    f"{estatisticas_regionais.loc[regiao_maior_distorcao, 'distorcao_media_mediana']:,.2f}"
)

})

print("\nRESUMO DA ETAPA 3.1:")
print(resumo_etapa3_1.to_string(index=False))
