import os
import platform
import re
import sys
import time
from collections import defaultdict

import pandas as pd

DATASET_PATH = "amazon_delivery_dataset.csv"
BENCHMARK_RUNS = 10
DATE_RE = re.compile(r"\d{2}/\d{2}/\d{4}")


def parse_coordinate(raw, limit):
    """Ubah teks koordinat (mis. '22.745.049' atau '776.784') menjadi angka."""
    text = raw.strip()
    sign = -1 if text.startswith("-") else 1
    digits_text = text.lstrip("-")
    if not re.fullmatch(r"\d+(?:\.\d+)*", digits_text):
        raise ValueError(f"koordinat tidak valid: {raw!r}")

    # shortcut: koordinat bertitik ribuan dianggap format India (2 digit di depan
    # desimal); ganti parser jika dataset memuat koordinat < 10 derajat.
    if digits_text.count(".") <= 1:
        value = float(digits_text)
        if value <= limit:
            return round(sign * value, 4) + 0.0  # + 0.0 menghindari -0.0

    digits = digits_text.replace(".", "")
    value = int(digits) / 10 ** (len(digits) - 2)
    return round(sign * value, 4) + 0.0


def build_graph(path):
    df = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)
    adj = defaultdict(set)
    repaired = skipped = 0

    for row in df.itertuples(index=False, name=None):
        row = list(row)
        # 54 baris kehilangan kolom Agent_Rating sehingga kolom bergeser ke kiri.
        if DATE_RE.fullmatch(row[6].strip()):
            row = row[:2] + [""] + row[2:16]
            repaired += 1
        try:
            store_lat = parse_coordinate(row[3], 90)
            store_lon = parse_coordinate(row[4], 180)
            drop_lat = parse_coordinate(row[5], 90)
            drop_lon = parse_coordinate(row[6], 180)
        except ValueError:
            skipped += 1
            continue

        store = f"S_{store_lat:.4f}_{store_lon:.4f}"
        drop = f"D_{drop_lat:.4f}_{drop_lon:.4f}"
        adj[store].add(drop)
        adj[drop].add(store)

    return adj, len(df), repaired, skipped


def dfs_recursive(adj, node, visited, component):
    visited.add(node)
    component.append(node)
    for neighbor in adj[node]:
        if neighbor not in visited:
            dfs_recursive(adj, neighbor, visited, component)


def connected_components_recursive(adj):
    visited = set()
    components = []
    for node in adj:
        if node not in visited:
            component = []
            dfs_recursive(adj, node, visited, component)
            components.append(component)
    return components


def connected_components_iterative(adj):
    visited = set()
    components = []
    for start in adj:
        if start in visited:
            continue
        component = []
        stack = [start]
        visited.add(start)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in adj[node]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        components.append(component)
    return components


def canonical(components):
    return sorted(sorted(component) for component in components)


def benchmark(adj, runs):
    recursive_ms = []
    iterative_ms = []
    for _ in range(runs):
        start = time.perf_counter()
        connected_components_recursive(adj)
        recursive_ms.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        connected_components_iterative(adj)
        iterative_ms.append((time.perf_counter() - start) * 1000)
    return recursive_ms, iterative_ms


def format_int(value):
    return f"{value:,}".replace(",", ".")


def print_environment():
    print("Lingkungan pengujian:")
    print(f"  OS      : {platform.platform()}")
    print(f"  Python  : {sys.version.split()[0]}")
    print(f"  CPU     : {platform.processor()} ({os.cpu_count()} logical CPU)")
    print(f"  pandas  : {pd.__version__}")


def main():
    adj, total_rows, repaired, skipped = build_graph(DATASET_PATH)

    recursive_components = connected_components_recursive(adj)
    iterative_components = connected_components_iterative(adj)
    if canonical(recursive_components) != canonical(iterative_components):
        raise RuntimeError("Hasil DFS recursive dan iterative tidak identik")

    components = iterative_components
    vertex_count = len(adj)
    edge_count = sum(len(neighbors) for neighbors in adj.values()) // 2
    max_edges = vertex_count * (vertex_count - 1) // 2
    density = edge_count / max_edges if max_edges else 0.0
    largest = max(components, key=len)
    outside_main = vertex_count - len(largest)
    isolated_vertices = sum(1 for node in adj if not adj[node])
    singleton_components = sum(1 for component in components if len(component) == 1)

    recursive_ms, iterative_ms = benchmark(adj, BENCHMARK_RUNS)
    avg_recursive = sum(recursive_ms) / len(recursive_ms)
    avg_iterative = sum(iterative_ms) / len(iterative_ms)

    print_environment()
    print("\nRingkasan graf:")
    print(f"  Total transaksi          : {format_int(total_rows)}")
    print(f"  Baris diperbaiki         : {repaired}")
    print(f"  Baris dilewati           : {skipped}")
    print(f"  Jumlah vertex (V)        : {format_int(vertex_count)}")
    print(f"  Jumlah edge (E)          : {format_int(edge_count)}")
    print(f"  Maximum possible edges   : {format_int(max_edges)}")
    print(f"  Kepadatan graf (E/max)   : {density:.5f}")
    print(f"  Connected components     : {format_int(len(components))}")
    print(f"  Komponen terbesar        : {format_int(len(largest))}")
    print(f"  Simpul di luar komponen utama : {format_int(outside_main)} "
          f"({outside_main / vertex_count * 100:.2f}%)")
    print(f"  Simpul terisolasi (derajat 0) : {format_int(isolated_vertices)} "
          f"({isolated_vertices / vertex_count * 100:.2f}%)")
    print(f"  Komponen berukuran 1 simpul   : {format_int(singleton_components)}")
    print("  DFS recursive == iterative    : ya")

    print("\nKompleksitas waktu DFS:")
    print("  Time complexity  : O(V + E)")
    print(f"  V + E            : {format_int(vertex_count)} + "
          f"{format_int(edge_count)} = {format_int(vertex_count + edge_count)}")

    print(f"\nBenchmark ({BENCHMARK_RUNS} kali, di luar preprocessing):")
    print("| Pengujian | DFS Recursive (ms) | DFS Iterative (ms) |")
    print("|---|---:|---:|")
    for run, (rec, itr) in enumerate(zip(recursive_ms, iterative_ms), start=1):
        print(f"| {run} | {rec:.4f} | {itr:.4f} |")
    print(f"| Average execution time (ms) | {avg_recursive:.4f} | {avg_iterative:.4f} |")


if __name__ == "__main__":
    main()