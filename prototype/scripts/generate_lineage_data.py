from __future__ import annotations

import json
from pathlib import Path
import random

SEED = 20260316
random.seed(SEED)

OUT_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_lineage.json"


def _node(node_id: str, node_type: str, layer: str) -> dict[str, str]:
    return {
        "id": node_id,
        "name": node_id,
        "type": node_type,
        "layer": layer,
    }


def build_payload() -> dict:
    nodes = [
        _node("raw_customers", "table", "raw"),
        _node("raw_orders", "table", "raw"),
        _node("raw_order_items", "table", "raw"),
        _node("raw_products", "table", "raw"),
        _node("raw_payments", "table", "raw"),
        _node("raw_shipments", "table", "raw"),
        _node("stg_customers", "view", "staging"),
        _node("stg_orders", "view", "staging"),
        _node("stg_order_items", "view", "staging"),
        _node("stg_products", "view", "staging"),
        _node("int_customer_orders", "view", "intermediate"),
        _node("int_order_profit", "view", "intermediate"),
        _node("mart_sales_daily", "materialized_view", "mart"),
        _node("mart_customer_360", "materialized_view", "mart"),
        _node("mart_exec_dashboard", "view", "mart"),
    ]

    edges = [
        {"source": "raw_customers", "target": "stg_customers", "relation": "depends_on"},
        {"source": "raw_orders", "target": "stg_orders", "relation": "depends_on"},
        {"source": "raw_order_items", "target": "stg_order_items", "relation": "depends_on"},
        {"source": "raw_products", "target": "stg_products", "relation": "depends_on"},
        {"source": "stg_customers", "target": "int_customer_orders", "relation": "depends_on"},
        {"source": "stg_orders", "target": "int_customer_orders", "relation": "depends_on"},
        {"source": "stg_order_items", "target": "int_order_profit", "relation": "depends_on"},
        {"source": "stg_orders", "target": "int_order_profit", "relation": "depends_on"},
        {"source": "stg_products", "target": "int_order_profit", "relation": "depends_on"},
        {"source": "raw_payments", "target": "mart_sales_daily", "relation": "depends_on"},
        {"source": "raw_shipments", "target": "mart_sales_daily", "relation": "depends_on"},
        {"source": "int_order_profit", "target": "mart_sales_daily", "relation": "depends_on"},
        {"source": "int_customer_orders", "target": "mart_customer_360", "relation": "depends_on"},
        {"source": "mart_sales_daily", "target": "mart_customer_360", "relation": "depends_on"},
        {"source": "mart_sales_daily", "target": "mart_exec_dashboard", "relation": "depends_on"},
        {"source": "mart_customer_360", "target": "mart_exec_dashboard", "relation": "depends_on"},
    ]

    column_mappings = [
        {
            "target_node": "stg_customers",
            "target_column": "customer_id",
            "sources": [{"source_node": "raw_customers", "source_column": "cust_id"}],
            "transformation": "rename",
        },
        {
            "target_node": "stg_customers",
            "target_column": "customer_name",
            "sources": [{"source_node": "raw_customers", "source_column": "full_name"}],
            "transformation": "trim_upper",
        },
        {
            "target_node": "stg_orders",
            "target_column": "order_id",
            "sources": [{"source_node": "raw_orders", "source_column": "order_id"}],
            "transformation": "direct",
        },
        {
            "target_node": "stg_orders",
            "target_column": "customer_id",
            "sources": [{"source_node": "raw_orders", "source_column": "cust_id"}],
            "transformation": "rename",
        },
        {
            "target_node": "stg_order_items",
            "target_column": "order_id",
            "sources": [{"source_node": "raw_order_items", "source_column": "order_id"}],
            "transformation": "direct",
        },
        {
            "target_node": "stg_order_items",
            "target_column": "product_id",
            "sources": [{"source_node": "raw_order_items", "source_column": "product_id"}],
            "transformation": "direct",
        },
        {
            "target_node": "stg_order_items",
            "target_column": "net_amount",
            "sources": [
                {"source_node": "raw_order_items", "source_column": "qty"},
                {"source_node": "raw_order_items", "source_column": "unit_price"},
                {"source_node": "raw_order_items", "source_column": "discount"},
            ],
            "transformation": "qty*unit_price-discount",
        },
        {
            "target_node": "stg_products",
            "target_column": "product_id",
            "sources": [{"source_node": "raw_products", "source_column": "product_id"}],
            "transformation": "direct",
        },
        {
            "target_node": "stg_products",
            "target_column": "category",
            "sources": [{"source_node": "raw_products", "source_column": "category"}],
            "transformation": "direct",
        },
        {
            "target_node": "int_customer_orders",
            "target_column": "customer_id",
            "sources": [
                {"source_node": "stg_orders", "source_column": "customer_id"},
                {"source_node": "stg_customers", "source_column": "customer_id"},
            ],
            "transformation": "join_key",
        },
        {
            "target_node": "int_customer_orders",
            "target_column": "order_count",
            "sources": [{"source_node": "stg_orders", "source_column": "order_id"}],
            "transformation": "count",
        },
        {
            "target_node": "int_order_profit",
            "target_column": "order_id",
            "sources": [
                {"source_node": "stg_order_items", "source_column": "order_id"},
                {"source_node": "stg_orders", "source_column": "order_id"},
            ],
            "transformation": "join_key",
        },
        {
            "target_node": "int_order_profit",
            "target_column": "gross_sales",
            "sources": [{"source_node": "stg_order_items", "source_column": "net_amount"}],
            "transformation": "sum",
        },
        {
            "target_node": "int_order_profit",
            "target_column": "profit",
            "sources": [
                {"source_node": "stg_order_items", "source_column": "net_amount"},
                {"source_node": "stg_products", "source_column": "category"},
            ],
            "transformation": "net_amount-cost_lookup",
        },
        {
            "target_node": "mart_sales_daily",
            "target_column": "sales_date",
            "sources": [{"source_node": "stg_orders", "source_column": "order_date"}],
            "transformation": "date_trunc_day",
        },
        {
            "target_node": "mart_sales_daily",
            "target_column": "daily_revenue",
            "sources": [
                {"source_node": "int_order_profit", "source_column": "gross_sales"},
                {"source_node": "raw_payments", "source_column": "paid_amount"},
            ],
            "transformation": "sum_with_payment_adjustment",
        },
        {
            "target_node": "mart_sales_daily",
            "target_column": "on_time_ship_pct",
            "sources": [
                {"source_node": "raw_shipments", "source_column": "promised_date"},
                {"source_node": "raw_shipments", "source_column": "delivered_date"},
            ],
            "transformation": "on_time_ratio",
        },
        {
            "target_node": "mart_customer_360",
            "target_column": "customer_id",
            "sources": [{"source_node": "int_customer_orders", "source_column": "customer_id"}],
            "transformation": "direct",
        },
        {
            "target_node": "mart_customer_360",
            "target_column": "lifetime_orders",
            "sources": [{"source_node": "int_customer_orders", "source_column": "order_count"}],
            "transformation": "sum",
        },
        {
            "target_node": "mart_customer_360",
            "target_column": "lifetime_revenue",
            "sources": [{"source_node": "mart_sales_daily", "source_column": "daily_revenue"}],
            "transformation": "sum",
        },
        {
            "target_node": "mart_exec_dashboard",
            "target_column": "total_revenue",
            "sources": [{"source_node": "mart_sales_daily", "source_column": "daily_revenue"}],
            "transformation": "sum",
        },
        {
            "target_node": "mart_exec_dashboard",
            "target_column": "avg_orders_per_customer",
            "sources": [{"source_node": "mart_customer_360", "source_column": "lifetime_orders"}],
            "transformation": "avg",
        },
    ]

    random.shuffle(column_mappings)

    return {
        "meta": {
            "name": "synthetic_lineage",
            "seed": SEED,
            "description": "Synthetic lineage dataset for prototype visualization",
        },
        "nodes": nodes,
        "edges": edges,
        "column_mappings": column_mappings,
    }


def main() -> None:
    payload = build_payload()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
