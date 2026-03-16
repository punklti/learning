# Data Lineage Prototype (Synthetic Data)

This prototype provides table-level and column-level lineage visualization without any warehouse connectivity.

## What is included

- Deterministic synthetic lineage data generator
- Graph lineage engine (upstream/downstream/impact/column trace)
- FastAPI backend with lineage endpoints
- Flask + Cytoscape.js visualization UI
- Pytest validation suite

## Project structure

- `backend/lineage_graph.py`: graph creation and traversal logic
- `backend/api.py`: REST endpoints
- `scripts/generate_lineage_data.py`: synthetic mapping generator
- `data/synthetic_lineage.json`: generated lineage payload
- `frontend/app.py`: visualization web app
- `frontend/templates/index.html`: UI template
- `frontend/static/js/graph.js`: Cytoscape rendering and interactions
- `tests/test_lineage_graph.py`: core lineage tests

## Setup

```powershell
cd prototype
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/generate_lineage_data.py
```

## Run API

```powershell
cd prototype
python -m uvicorn backend.api:app --reload --port 8000
```

Open API docs at `http://127.0.0.1:8000/docs`.

## Run UI

```powershell
cd prototype
python frontend/app.py
```

Open UI at `http://127.0.0.1:8501`.

## Run tests

```powershell
cd prototype
python -m pytest -q
```

## Example API calls

```text
GET /api/v1/graph
GET /api/v1/lineage/mart_exec_dashboard/upstream?depth=4
GET /api/v1/lineage/raw_orders/downstream?depth=3
GET /api/v1/lineage/mart_exec_dashboard/column/total_revenue?max_depth=6
GET /api/v1/impact/raw_customers
GET /api/v1/cycles
```

## Notes

- The graph data is deterministic by design (`seed=20260316`).
- You can scale nodes/edges by extending `scripts/generate_lineage_data.py`.
- To migrate to a real warehouse later, replace only the data ingestion layer and keep graph/UI modules unchanged.
