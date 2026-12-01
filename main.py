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