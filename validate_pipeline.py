"""
Pakistan E-Commerce BI System — Pipeline Validation Suite
Runs after etl_pipeline.py to confirm all business rules,
referential integrity, and KPI consistency before loading to DB.

Usage:
    python validate_pipeline.py
    python validate_pipeline.py --strict   # exit code 1 on any warning
"""

import sys
import logging
import argparse
from pathlib import Path

import pandas as pd
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

DATA_DIR   = Path("output_data")
PASS, WARN, FAIL = "✔ PASS", "⚠ WARN", "✗ FAIL"
results: list[tuple[str, str, str]] = []   # (check_name, status, detail)


def check(name: str, passed: bool, detail: str = "", warn_only: bool = False):
    status = PASS if passed else (WARN if warn_only else FAIL)
    results.append((name, status, detail))
    level = logging.INFO if passed else (logging.WARNING if warn_only else logging.ERROR)
    log.log(level, "  %-55s %s  %s", name, status, detail)


def load_all() -> dict[str, pd.DataFrame]:
    tables = {}
    for name in ["customers","products","orders","order_items","regions","dim_date","fact_sales"]:
        p = DATA_DIR / f"{name}.csv"
        if not p.exists():
            log.critical("Missing file: %s — run etl_pipeline.py first", p)
            sys.exit(1)
        tables[name] = pd.read_csv(p)
    return tables


def run_checks(tables: dict):
    customers  = tables["customers"]
    products   = tables["products"]
    orders     = tables["orders"]
    items      = tables["order_items"]
    regions    = tables["regions"]
    dim_date   = tables["dim_date"]
    fact_sales = tables["fact_sales"]

    log.info("")
    log.info("── 1. Row Count Minimums ─────────────────────────────────")
    check("customers  ≥ 100",       len(customers) >= 100,  f"actual: {len(customers)}")
    check("products   ≥ 30",        len(products)  >= 30,   f"actual: {len(products)}")
    check("orders     ≥ 500",       len(orders)    >= 500,  f"actual: {len(orders)}")
    check("order_items ≥ 1000",     len(items)     >= 1000, f"actual: {len(items)}")
    check("fact_sales  ≥ 500",      len(fact_sales)>= 500,  f"actual: {len(fact_sales)}")

    log.info("")
    log.info("── 2. Referential Integrity ──────────────────────────────")
    valid_cust = set(customers["customer_id"])
    valid_prod = set(products["product_id"])
    valid_ord  = set(orders["order_id"])

    orphan_orders  = orders[~orders["customer_id"].isin(valid_cust)]
    orphan_items_o = items[~items["order_id"].isin(valid_ord)]
    orphan_items_p = items[~items["product_id"].isin(valid_prod)]
    orphan_fact    = fact_sales[~fact_sales["customer_id"].isin(valid_cust)]

    check("orders.customer_id → customers",    len(orphan_orders)  == 0, f"orphans: {len(orphan_orders)}")
    check("order_items.order_id → orders",     len(orphan_items_o) == 0, f"orphans: {len(orphan_items_o)}")
    check("order_items.product_id → products", len(orphan_items_p) == 0, f"orphans: {len(orphan_items_p)}")
    check("fact_sales.customer_id → customers",len(orphan_fact)    == 0, f"orphans: {len(orphan_fact)}")

    log.info("")
    log.info("── 3. Missing Value Rates ────────────────────────────────")
    for name, df in [("customers",customers),("orders",orders),("order_items",items)]:
        miss_pct = df.isnull().sum().sum() / (df.shape[0] * df.shape[1]) * 100
        check(f"{name}: missing < 2%", miss_pct < 2.0, f"{miss_pct:.2f}%", warn_only=True)

    log.info("")
    log.info("── 4. Primary Key Uniqueness ─────────────────────────────")
    check("customers.customer_id unique",    customers["customer_id"].is_unique)
    check("products.product_id unique",      products["product_id"].is_unique)
    check("orders.order_id unique",          orders["order_id"].is_unique)
    check("order_items.order_item_id unique",items["order_item_id"].is_unique)

    log.info("")
    log.info("── 5. Business Rule Validation ───────────────────────────")
    orders["order_date"] = pd.to_datetime(orders["order_date"])

    # Date range
    min_d, max_d = orders["order_date"].min(), orders["order_date"].max()
    check("order_date min ≥ 2024-01-01", min_d >= pd.Timestamp("2024-01-01"), f"min: {min_d.date()}")
    check("order_date max ≤ 2025-12-31", max_d <= pd.Timestamp("2025-12-31"), f"max: {max_d.date()}")

    # Order status values
    valid_statuses = {"delivered","pending","returned","cancelled"}
    bad_status = set(orders["order_status"].unique()) - valid_statuses
    check("order_status valid values only", len(bad_status) == 0, f"invalid: {bad_status}")

    # Payment methods
    valid_pay = {"Cash on Delivery","Easypaisa","JazzCash","Bank Transfer","Credit/Debit Card"}
    bad_pay   = set(orders["payment_method"].unique()) - valid_pay
    check("payment_method valid values", len(bad_pay) == 0, f"invalid: {bad_pay}")

    # COD share 60–70%
    cod_pct = (orders["payment_method"] == "Cash on Delivery").sum() / len(orders) * 100
    check("COD share between 55–75%", 55 <= cod_pct <= 75, f"actual: {cod_pct:.1f}%", warn_only=True)

    # Return rate > 0 and < 35%
    ret_pct = (orders["order_status"] == "returned").sum() / len(orders) * 100
    check("return rate 0–35%", 0 < ret_pct < 35, f"actual: {ret_pct:.1f}%", warn_only=True)

    # No negative unit prices
    neg_price = (items["unit_price"] <= 0).sum()
    check("order_items: no zero/negative unit_price", neg_price == 0, f"bad rows: {neg_price}")

    # No negative quantities
    neg_qty = (items["quantity"] <= 0).sum()
    check("order_items: no zero/negative quantity", neg_qty == 0, f"bad rows: {neg_qty}")

    # Pricing consistency: selling_price ≥ cost_price
    bad_price = products[products["selling_price"] < products["cost_price"]]
    check("products: selling_price ≥ cost_price", len(bad_price) == 0, f"violations: {len(bad_price)}")

    log.info("")
    log.info("── 6. KPI Sanity Checks ──────────────────────────────────")
    delivered = orders[orders["order_status"] == "delivered"]
    total_rev = delivered["total_amount"].sum()
    total_prf = delivered["profit"].sum()
    margin    = total_prf / total_rev * 100 if total_rev else 0

    check("total_revenue > PKR 10M",    total_rev > 10_000_000,  f"PKR {total_rev:,.0f}")
    check("profit_margin 5–40%",        5 < margin < 40,          f"{margin:.1f}%", warn_only=True)
    check("delivered orders > 300",     len(delivered) > 300,     f"count: {len(delivered)}")

    # Pareto: top 20% of customers should have > 40% of revenue
    clv = delivered.groupby("customer_id")["total_amount"].sum().sort_values(ascending=False)
    top20_n   = max(1, int(len(clv) * 0.20))
    top20_rev = clv.iloc[:top20_n].sum()
    pareto_pct = top20_rev / clv.sum() * 100
    check("Pareto: top 20% customers > 40% revenue", pareto_pct > 40,
          f"top 20% = {pareto_pct:.1f}%", warn_only=True)

    log.info("")
    log.info("── 7. Star Schema Integrity ──────────────────────────────")
    dim_date["full_date"] = pd.to_datetime(dim_date["full_date"])
    check("dim_date covers 2024 & 2025",
          dim_date["full_date"].min() <= pd.Timestamp("2024-01-01") and
          dim_date["full_date"].max() >= pd.Timestamp("2025-12-31"),
          f"{dim_date['full_date'].min().date()} → {dim_date['full_date'].max().date()}")
    check("dim_date: 731 rows (2024+2025)", len(dim_date) == 731, f"actual: {len(dim_date)}")
    check("fact_sales row count == orders", len(fact_sales) == len(orders),
          f"fact:{len(fact_sales)} orders:{len(orders)}")


def print_summary(strict: bool) -> int:
    log.info("")
    log.info("═" * 65)
    total   = len(results)
    passed  = sum(1 for _, s, _ in results if s == PASS)
    warned  = sum(1 for _, s, _ in results if s == WARN)
    failed  = sum(1 for _, s, _ in results if s == FAIL)
    log.info("  VALIDATION SUMMARY: %d checks — %d PASS · %d WARN · %d FAIL",
             total, passed, warned, failed)
    log.info("═" * 65)

    if failed > 0:
        log.error("Pipeline has %d FAIL(s) — fix before loading to database", failed)
        return 1
    if strict and warned > 0:
        log.warning("--strict mode: %d WARNING(s) treated as failure", warned)
        return 1
    log.info("All critical checks passed ✔")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true",
                        help="Treat warnings as failures (exit code 1)")
    args = parser.parse_args()

    log.info("╔══════════════════════════════════════════════════╗")
    log.info("║  Pakistan E-Commerce — Validation Suite          ║")
    log.info("╚══════════════════════════════════════════════════╝")

    tables = load_all()
    run_checks(tables)
    exit_code = print_summary(strict=args.strict)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
