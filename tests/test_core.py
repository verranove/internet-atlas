from atlas.graph import build_asn_graph
from atlas.ripe import normalize_asn


def test_normalize_asn_accepts_prefix_and_digits():
    assert normalize_asn("AS3333") == "AS3333"
    assert normalize_asn(" 3333 ") == "AS3333"


def test_normalize_asn_rejects_invalid_values():
    for value in ("", "AS", "abc", "-1", "4294967295"):
        try:
            normalize_asn(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected ValueError for {value!r}")


def test_build_asn_graph_creates_central_node_and_neighbours():
    graph = build_asn_graph("AS3333", [
        {"asn": 64500, "type": "left"},
        {"asn": "64501", "type": "right"},
    ])
    assert len(graph["nodes"]) == 3
    assert len(graph["edges"]) == 2
    assert any(node["label"] == "AS3333" and node["central"] for node in graph["nodes"])


def test_build_asn_graph_handles_empty_neighbours():
    assert build_asn_graph("AS3333", []) == {"nodes": [], "edges": []}
