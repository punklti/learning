from __future__ import annotations

from pathlib import Path
import json

from flask import Flask, render_template

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_lineage.json"

app = Flask(__name__, template_folder="templates", static_folder="static")


@app.get("/")
def index() -> str:
    with open(DATA_PATH, "r", encoding="utf-8") as handle:
        graph = json.load(handle)
    return render_template("index.html", graph=graph)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8501, debug=True)
