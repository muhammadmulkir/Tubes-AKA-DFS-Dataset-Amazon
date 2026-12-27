import time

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
