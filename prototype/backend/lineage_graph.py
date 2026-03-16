from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import networkx as nx


@dataclass(frozen=True)
class ColumnEdge:
    source_node: str
    source_column: str


class LineageGraph:
    """Build and query table-level and column-level lineage from JSON data."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload
        self.graph = nx.DiGraph()
        self._nodes: dict[str, dict[str, Any]] = {}
        self._column_map: dict[tuple[str, str], list[ColumnEdge]] = {}
        self._build()

    @classmethod
    def from_file(cls, path: str | Path) -> "LineageGraph":
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return cls(payload)

    def _build(self) -> None:
        for node in self.payload.get("nodes", []):
            node_id = node["id"]
            self._nodes[node_id] = node
            self.graph.add_node(node_id, **node)

        for edge in self.payload.get("edges", []):
            src = edge["source"]
            dst = edge["target"]
            self.graph.add_edge(src, dst, relation=edge.get("relation", "depends_on"))

        for mapping in self.payload.get("column_mappings", []):
            target_node = mapping["target_node"]
            target_column = mapping["target_column"]
            key = (target_node, target_column)
            sources = [
                ColumnEdge(source_node=item["source_node"], source_column=item["source_column"])
                for item in mapping.get("sources", [])
            ]
            self._column_map[key] = sources

    def get_nodes(self) -> list[dict[str, Any]]:
        return list(self._nodes.values())

    def get_edges(self) -> list[dict[str, str]]:
        return [
            {"source": src, "target": dst, "relation": attrs.get("relation", "depends_on")}
            for src, dst, attrs in self.graph.edges(data=True)
        ]

    def get_upstream(self, node_id: str, depth: int | None = None) -> list[str]:
        return self._traverse(node_id=node_id, direction="upstream", depth=depth)

    def get_downstream(self, node_id: str, depth: int | None = None) -> list[str]:
        return self._traverse(node_id=node_id, direction="downstream", depth=depth)

    def _traverse(self, node_id: str, direction: str, depth: int | None = None) -> list[str]:
        if node_id not in self.graph:
            raise KeyError(f"Unknown node: {node_id}")

        if depth is not None and depth < 1:
            return []

        visited: set[str] = set()
        results: list[str] = []
        queue: deque[tuple[str, int]] = deque([(node_id, 0)])

        while queue:
            current, hops = queue.popleft()
            neighbors = (
                self.graph.predecessors(current)
                if direction == "upstream"
                else self.graph.successors(current)
            )
            for nxt in neighbors:
                if nxt in visited:
                    continue
                next_hops = hops + 1
                if depth is not None and next_hops > depth:
                    continue
                visited.add(nxt)
                results.append(nxt)
                queue.append((nxt, next_hops))

        return results

    def get_column_sources(self, node_id: str, column_name: str) -> list[dict[str, str]]:
        key = (node_id, column_name)
        sources = self._column_map.get(key, [])
        return [
            {"source_node": edge.source_node, "source_column": edge.source_column}
            for edge in sources
        ]

    def trace_column_upstream(
        self,
        node_id: str,
        column_name: str,
        max_depth: int = 10,
    ) -> list[dict[str, Any]]:
        if max_depth < 1:
            return []

        traces: list[dict[str, Any]] = []
        queue: deque[tuple[str, str, int]] = deque([(node_id, column_name, 0)])
        seen: set[tuple[str, str]] = set()

        while queue:
            current_node, current_col, depth = queue.popleft()
            key = (current_node, current_col)
            if key in seen:
                continue
            seen.add(key)

            sources = self.get_column_sources(current_node, current_col)
            traces.append(
                {
                    "node": current_node,
                    "column": current_col,
                    "depth": depth,
                    "sources": sources,
                }
            )

            if depth >= max_depth:
                continue

            for source in sources:
                queue.append((source["source_node"], source["source_column"], depth + 1))

        return traces

    def impact_analysis(self, node_id: str) -> dict[str, Any]:
        downstream = self.get_downstream(node_id)
        return {
            "node": node_id,
            "downstream_dependents": downstream,
            "impact_count": len(downstream),
        }

    def search_nodes(self, query: str) -> list[dict[str, Any]]:
        token = query.strip().lower()
        if not token:
            return self.get_nodes()

        matches = []
        for node in self._nodes.values():
            haystack = f"{node.get('id', '')} {node.get('name', '')} {node.get('layer', '')}".lower()
            if token in haystack:
                matches.append(node)
        return matches

    def detect_cycles(self) -> list[list[str]]:
        return [list(cycle) for cycle in nx.simple_cycles(self.graph)]
