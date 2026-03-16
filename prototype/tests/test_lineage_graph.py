from pathlib import Path

from backend.lineage_graph import LineageGraph
from scripts.generate_lineage_data import build_payload


def _graph() -> LineageGraph:
    payload = build_payload()
    return LineageGraph(payload)


def test_upstream_for_exec_dashboard() -> None:
    graph = _graph()
    upstream = graph.get_upstream("mart_exec_dashboard")
    assert "mart_sales_daily" in upstream
    assert "mart_customer_360" in upstream
    assert "raw_orders" in upstream


def test_downstream_for_raw_customers() -> None:
    graph = _graph()
    downstream = graph.get_downstream("raw_customers")
    assert "stg_customers" in downstream
    assert "mart_customer_360" in downstream
    assert "mart_exec_dashboard" in downstream


def test_column_trace_reaches_raw() -> None:
    graph = _graph()
    trace = graph.trace_column_upstream("mart_exec_dashboard", "total_revenue", max_depth=6)
    nodes = {(item["node"], item["column"]) for item in trace}
    assert ("mart_exec_dashboard", "total_revenue") in nodes
    assert ("mart_sales_daily", "daily_revenue") in nodes
    assert ("int_order_profit", "gross_sales") in nodes


def test_cycle_detection_empty() -> None:
    graph = _graph()
    assert graph.detect_cycles() == []


def test_load_from_file(tmp_path: Path) -> None:
    payload = build_payload()
    file_path = tmp_path / "lineage.json"
    file_path.write_text(__import__("json").dumps(payload), encoding="utf-8")
    graph = LineageGraph.from_file(file_path)
    assert len(graph.get_nodes()) == len(payload["nodes"])
