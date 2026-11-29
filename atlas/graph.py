"""Graph preparation for the ASN-neighbour view."""

from __future__ import annotations

from typing import Any

import networkx as nx


def build_asn_graph(queried_asn: str, neighbours: list[dict[str, Any]], max_nodes: int = 15) -> dict[str, list]:
    graph = nx.Graph()
    graph.add_node(queried_asn, central=True)

    for item in neighbours:
        raw_asn = item.get("asn")
        if raw_asn is None:
            continue
        neighbour = str(raw_asn)
        if not neighbour.upper().startswith("AS"):
            neighbour = f"AS{neighbour}"
        if graph.number_of_nodes() >= max_nodes + 1:
            break
        graph.add_node(neighbour, central=False)
        graph.add_edge(queried_asn, neighbour, relation=item.get("type", "observed"))

    if graph.number_of_nodes() <= 1:
        return {"nodes": [], "edges": []}

    positions = nx.spring_layout(graph, seed=17)
    nodes = [
        {
            "label": node,
            "x": float(point[0]),
            "y": float(point[1]),
            "central": node == queried_asn,
            "hover": f"{node}<br>{'Queried network' if node == queried_asn else 'Observed BGP neighbour'}",
        }
        for node, point in positions.items()
    ]
    edges = [(positions[first], positions[second]) for first, second in graph.edges()]
    return {"nodes": nodes, "edges": edges}
