import csv
import os
import networkx as nx

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
CAMINHO_TRANSACOES = os.path.join(PASTA_BASE, "transacoes_financeiras.csv")
CAMINHO_CONTAS = os.path.join(PASTA_BASE, "contas_clientes.csv")


def carregar_contas_extras(caminho_csv):
    contas_extras = []
    if os.path.exists(caminho_csv):
        with open(caminho_csv, mode="r", encoding="utf-8-sig", newline="") as f:
            leitor = csv.DictReader(f)
            for linha in leitor:
                for campo in ("id_conta", "conta_id", "conta", "id"):
                    valor = (linha.get(campo) or "").strip()
                    if valor:
                        contas_extras.append(valor)
                        break
    return contas_extras


def carregar_grafo_e_matriz(caminho_transacoes, caminho_contas):
    arestas = set()
    conjunto_contas = set(carregar_contas_extras(caminho_contas))

    with open(caminho_transacoes, mode="r", encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            origem = (linha.get("id_conta_origem") or "").strip()
            destino = (linha.get("id_conta_destino") or "").strip()
            if origem and destino:
                conjunto_contas.add(origem)
                conjunto_contas.add(destino)
                arestas.add((origem, destino))

    contas = sorted(conjunto_contas)
    indice = {conta: i for i, conta in enumerate(contas)}
    n = len(contas)

    matriz = [[0 for _ in range(n)] for _ in range(n)]
    grafo = nx.DiGraph()
    grafo.add_nodes_from(contas)

    for origem, destino in sorted(arestas):
        i = indice[origem]
        j = indice[destino]
        matriz[i][j] = 1
        grafo.add_edge(origem, destino)

    return contas, matriz, grafo


def detectar_fraudes(contas, matriz, grafo):
    n = len(contas)

    # (a) Auto-transferência: M[i][i] == 1
    auto_transferencias = [contas[i] for i in range(n) if matriz[i][i] == 1]

    # (b) Lavagem cruzada direta: u -> v e v -> u (u < v para não duplicar par)
    lavagem_cruzada = []
    for i in range(n):
        for j in range(i + 1, n):
            if matriz[i][j] == 1 and matriz[j][i] == 1:
                lavagem_cruzada.append((contas[i], contas[j]))

    # (c) Ciclos de triangulação rápidos: A -> B -> C -> A (com A sendo o menor ID para evitar triângulos repetidos)
    triangulacoes = []
    for a in contas:
        for b in grafo.successors(a):
            if b <= a:
                continue
            for c in grafo.successors(b):
                if c <= a or c == b:
                    continue
                if grafo.has_edge(c, a):
                    triangulacoes.append([a, b, c, a])

    return auto_transferencias, lavagem_cruzada, triangulacoes


def exibir_matriz(contas, matriz):
    print("=== MATRIZ DE ADJACÊNCIA M ===")
    if len(contas) <= 25:
        cabecalho = "       " + " ".join(f"{c:>7}" for c in contas)
        print(cabecalho)
        for i, conta in enumerate(contas):
            linha_str = " ".join(f"{matriz[i][j]:>7}" for j in range(len(contas)))
            print(f"{conta:>7} {linha_str}")
    else:
        print(f"Total de contas: {len(contas)} (exibindo amostra 15x15)")
        resumo = contas[:15]
        print("       " + " ".join(f"{c:>7}" for c in resumo))
        for i in range(15):
            linha_str = " ".join(f"{matriz[i][j]:>7}" for j in range(15))
            print(f"{contas[i]:>7} {linha_str}")


def main():
    contas, matriz, grafo = carregar_grafo_e_matriz(CAMINHO_TRANSACOES, CAMINHO_CONTAS)
    auto_tx, lavagem, triangulos = detectar_fraudes(contas, matriz, grafo)

    exibir_matriz(contas, matriz)

    print("\n=== DIAGNÓSTICO DE FRAUDES ===")
    print(f"(a) Auto-transferência ({len(auto_tx)}): {auto_tx}")
    print(f"(b) Lavagem cruzada direta ({len(lavagem)}): {lavagem}")
    print(f"(c) Ciclos de triangulação ({len(triangulos)}): {triangulos}")

    print("\n=== RESUMO DO GRAFO ===")
    print(f"Total de contas (nós): {grafo.number_of_nodes()}")
    print(f"Total de conexões únicas (arestas): {grafo.number_of_edges()}")


if __name__ == "__main__":
    main()