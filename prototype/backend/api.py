from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

from .lineage_graph import LineageGraph

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "synthetic_lineage.json"

app = FastAPI(title="Lineage Prototype API", version="0.1.0")
lineage = LineageGraph.from_file(DATA_FILE)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/graph")
def graph_payload() -> dict[str, list[dict[str, str]]]:
    return {"nodes": lineage.get_nodes(), "edges": lineage.get_edges()}


@app.get("/api/v1/search")
def search(query: str = Query(default="")) -> dict[str, list[dict[str, str]]]:
    return {"results": lineage.search_nodes(query)}


@app.get("/api/v1/lineage/{node_id}/upstream")
def upstream(node_id: str, depth: int | None = Query(default=None, ge=1)) -> dict[str, object]:
    try:
        nodes = lineage.get_upstream(node_id, depth)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"node": node_id, "direction": "upstream", "results": nodes}


@app.get("/api/v1/lineage/{node_id}/downstream")
def downstream(node_id: str, depth: int | None = Query(default=None, ge=1)) -> dict[str, object]:
    try:
        nodes = lineage.get_downstream(node_id, depth)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"node": node_id, "direction": "downstream", "results": nodes}


@app.get("/api/v1/lineage/{node_id}/column/{column_name}")
def column_lineage(
    node_id: str,
    column_name: str,
    max_depth: int = Query(default=10, ge=1, le=25),
) -> dict[str, object]:
    traces = lineage.trace_column_upstream(node_id=node_id, column_name=column_name, max_depth=max_depth)
    return {
        "node": node_id,
        "column": column_name,
        "max_depth": max_depth,
        "trace": traces,
    }


@app.get("/api/v1/impact/{node_id}")
def impact(node_id: str) -> dict[str, object]:
    try:
        return lineage.impact_analysis(node_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/cycles")
def cycles() -> dict[str, object]:
    found = lineage.detect_cycles()
    return {"cycle_count": len(found), "cycles": found}
