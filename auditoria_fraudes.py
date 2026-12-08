import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

# AJUSTE: df = suas transferências; contas = as 10 a 12 contas do gerador
# colunas usadas: 'origem' e 'destino'

# 4.1 Matriz de adjacência
M = (pd.crosstab(df['origem'], df['destino'])
       .reindex(index=contas, columns=contas, fill_value=0)
       .gt(0).astype(int))
A = M.to_numpy().astype(bool)
nomes = M.index.to_numpy()

# 4.2 (a) Auto-transferência: diagonal principal
auto = nomes[np.diag(A)]

# S = matriz sem a diagonal
S = A & ~np.eye(len(A), dtype=bool)

# 4.2 (b) Pares recíprocos (triu evita repetir o par)
i, j = np.nonzero(np.triu(S & S.T))
reciprocos = pd.DataFrame({'conta_1': nomes[i], 'conta_2': nomes[j]})

# 4.2 (c) Ciclo A -> B -> C -> A
caminho2 = (S.astype(int) @ S.astype(int)) > 0   # A chega em C em 2 passos
fechamento_tc = bool((caminho2 & S.T).any())     # e C volta para A

a, b, c = np.nonzero(S[:, :, None] & S[None, :, :] & S.T[:, None, :])
unico = (a < b) & (a < c)                        # não repete o mesmo ciclo
ciclos = pd.DataFrame({'A': nomes[a[unico]], 'B': nomes[b[unico]], 'C': nomes[c[unico]]})

print('Auto-transferências:', auto)
print('Pares recíprocos:', reciprocos, sep='\n')
print('fechamento_tc:', fechamento_tc)
print('Ciclos:', ciclos, sep='\n')

# 4.3 Grafo
G = nx.from_pandas_adjacency(M, create_using=nx.DiGraph)
nos = np.array(G.nodes)
em_ciclo = np.isin(nos, ciclos.to_numpy())
em_par = np.isin(nos, reciprocos.to_numpy())
cores = np.select([em_ciclo & em_par, em_ciclo, em_par],
                  ['purple', 'red', 'orange'], default='lightgray')

nx.draw_networkx(G, nx.circular_layout(G), node_color=cores.tolist(),
                 node_size=900, arrowsize=18, connectionstyle='arc3,rad=0.1')
plt.title('Vermelho: ciclo | Laranja: par recíproco | Roxo: ambos')
plt.axis('off')
plt.show()
