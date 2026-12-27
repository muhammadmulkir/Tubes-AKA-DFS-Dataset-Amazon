import pandas as pd
from collections import defaultdict

nodes_df = pd.read_csv("amazon_nodes.csv")
edges_df = pd.read_csv("amazon_edges.csv")

# Bangun Adjacency List
adj = defaultdict(list)
for row in edges_df.itertuples(index=False):
    adj[row.source].append(row.target)
    adj[row.target].append(row.source)

all_nodes = nodes_df["node_id"].tolist()

# DFS iteratif untuk mencari semua komponen terhubung
visited = set()
components = []

for node in all_nodes:
    if node not in visited:
        comp = []
        stack = [node]
        visited.add(node)
        while stack:
            curr = stack.pop()
            comp.append(curr)
            for neighbor in adj[curr]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        components.append(comp)

# Urutkan dari komponen terbesar (jaringan distribusi utama)
components.sort(key=len, reverse=True)
main_network = components[0]
isolated_components = components[1:]

print(f"Total komponen terhubung: {len(components)}")
print(f"Ukuran jaringan utama: {len(main_network)} simpul")
print(f"Jumlah komponen terisolasi: {len(isolated_components)}")
print(f"Total simpul di luar jaringan utama: {sum(len(c) for c in isolated_components)}")
