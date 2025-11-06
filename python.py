

from collections import defaultdict, deque
from typing import List, Set, Dict, Optional, Tuple
import sys

try:
    from graphviz import Digraph
    GRAPHVIZ_AVAILABLE = True
except ImportError:
    GRAPHVIZ_AVAILABLE = False


class DependencyGraph:
    def __init__(self):
        self.graph: Dict[str, List[str]] = defaultdict(list)
        self.weights: Dict[Tuple[str, str], float] = {}  # (from, to) -> weight
        self.components: Set[str] = set()

    def add_component(self, name: str):
        self.components.add(name)
        if name not in self.graph:
            self.graph[name] = []

    def add_dependency(self, from_comp: str, to_comp: str, weight: float = 1.0):
        self.add_component(from_comp)
        self.add_component(to_comp)
        self.graph[from_comp].append(to_comp)
        self.weights[(from_comp, to_comp)] = weight

    def _is_acyclic_dfs(self, node: str, visiting: Set[str], visited: Set[str]) -> bool:
        if node in visiting:
            return False
        if node in visited:
            return True
        visiting.add(node)
        for neighbor in self.graph[node]:
            if not self._is_acyclic_dfs(neighbor, visiting, visited):
                return False
        visiting.remove(node)
        visited.add(node)
        return True

    def is_acyclic(self) -> bool:
        visiting = set()
        visited = set()
        for node in self.components:
            if node not in visited:
                if not self._is_acyclic_dfs(node, visiting, visited):
                    return False
        return True

    def get_topological_order(self) -> Optional[List[str]]:
        if not self.is_acyclic():
            return None

        in_degree = {node: 0 for node in self.components}
        for u in self.graph:
            for v in self.graph[u]:
                in_degree[v] += 1

        queue = deque([node for node in self.components if in_degree[node] == 0])
        topo_order = []

        while queue:
            u = queue.popleft()
            topo_order.append(u)
            for v in self.graph[u]:
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    queue.append(v)

        if len(topo_order) != len(self.components):
            return None  # should not happen if acyclic
        return topo_order

    def visualize(self, filename: str = "dependency_graph"):
        if not GRAPHVIZ_AVAILABLE:
            print("[!] graphviz не установлен. Пропуск визуализации.", file=sys.stderr)
            return
        dot = Digraph(comment='Dependency Graph')
        for node in self.components:
            dot.node(node)
        for u in self.graph:
            for v in self.graph[u]:
                label = str(self.weights.get((u, v), 1))
                dot.edge(u, v, label=label)
        dot.render(filename, format='png', cleanup=True)
        print(f"[+] Граф сохранён как {filename}.png")


class DependencyAnalyzer:
    def __init__(self, graph: DependencyGraph):
        self.graph = graph
        self._dfs_cache: Dict[str, Set[str]] = {}

    def find_dependencies_bfs(self, start: str) -> List[List[str]]:
        if start not in self.graph.components:
            return []
        visited = set()
        result: List[List[str]] = []
        queue = deque([start])
        visited.add(start)

        while queue:
            level_size = len(queue)
            current_level = []
            for _ in range(level_size):
                node = queue.popleft()
                for neighbor in self.graph.graph[node]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        current_level.append(neighbor)
                        queue.append(neighbor)
            if current_level:
                result.append(current_level)
        return result

    def _dfs_recursive(self, node: str, visited: Set[str], result: Set[str]):
        for neighbor in self.graph.graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                result.add(neighbor)
                self._dfs_recursive(neighbor, visited, result)

    def find_dependencies_dfs(self, start: str) -> Set[str]:
        if start not in self.graph.components:
            return set()
        if start in self._dfs_cache:
            return self._dfs_cache[start].copy()

        visited = {start}
        result = set()
        self._dfs_recursive(start, visited, result)
        self._dfs_cache[start] = result.copy()
        return result

    def find_critical_path(self) -> Tuple[Optional[List[str]], float]:
        """Возвращает критический путь (максимальная сумма весов) и его длину."""
        topo = self.graph.get_topological_order()
        if topo is None:
            return None, 0.0

        dist: Dict[str, float] = {node: float('-inf') for node in topo}
        predecessor: Dict[str, Optional[str]] = {node: None for node in topo}
        in_degree = defaultdict(int)
        for u in self.graph.graph:
            for v in self.graph.graph[u]:
                in_degree[v] += 1

        
        for node in topo:
            if in_degree[node] == 0:
                dist[node] = 0.0

        for u in topo:
            if dist[u] == float('-inf'):
                continue
            for v in self.graph.graph[u]:
                weight = self.graph.weights.get((u, v), 1.0)
                if dist[u] + weight > dist[v]:
                    dist[v] = dist[u] + weight
                    predecessor[v] = u

        # Найти узел с максимальным dist
        end_node = max(dist, key=dist.get)
        max_dist = dist[end_node]

        if max_dist == float('-inf'):
            return [], 0.0

        # Восстановление пути
        path = []
        cur = end_node
        while cur is not None:
            path.append(cur)
            cur = predecessor[cur]
        path.reverse()

        return path, max_dist



if __name__ == "__main__":
    
    dg = DependencyGraph()
    dg.add_dependency("A", "B", weight=2)
    dg.add_dependency("A", "C", weight=3)
    dg.add_dependency("B", "D", weight=1)
    dg.add_dependency("C", "D", weight=4)
    dg.add_dependency("C", "E", weight=2)
    dg.add_dependency("E", "B", weight=1)

    print("=== Топологическая сортировка ===")
    topo = dg.get_topological_order()
    if topo is None:
        print("❌ Обнаружен цикл! Сборка невозможна.")
    else:
        print("✅ Порядок сборки:", topo)

    analyzer = DependencyAnalyzer(dg)

    print("\n=== Зависимости от A (BFS по уровням) ===")
    bfs_deps = analyzer.find_dependencies_bfs("A")
    print(bfs_deps)

    print("\n=== Зависимости от A (DFS, все) ===")
    dfs_deps = analyzer.find_dependencies_dfs("A")
    print(sorted(dfs_deps))

    print("\n=== Критический путь ===")
    path, length = analyzer.find_critical_path()
    if path:
        print(f"Критический путь: {' → '.join(path)} (длина: {length})")
    else:
        print("Критический путь не найден.")

    print("\n=== Визуализация графа ===")
    dg.visualize("deps")
