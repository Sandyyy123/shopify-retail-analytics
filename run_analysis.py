"""
Shopify Retail Analytics - 3-Milestone Pipeline

Milestone 1: Clean POS data, flag anomalies, margin breakdown by category
Milestone 2: Commission structure design from data
Milestone 3: Financial model for new hire, scenario analysis

Usage:
    python run_analysis.py --input data/shopify_export.csv --milestone 1
    python run_analysis.py --input data/shopify_export.csv --all
    python run_analysis.py --demo        # synthetic data, all milestones
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path

from src.data_cleaner import DataCleaner
from src.margin_analyzer import MarginAnalyzer
from src.commission_calculator import CommissionDesigner
from src.financial_model import FinancialModeler


def generate_demo_data(n_orders: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Synthetic Shopify POS export for demo purposes."""
    rng = np.random.default_rng(seed)
    categories = ["Clothing", "Accessories", "Footwear", "Home Goods", "Beauty"]
    staff_ids = ["S001", "S002", "S003", "S004", "S005"]
    dates = pd.date_range("2024-01-01", "2024-12-31", periods=n_orders)

    df = pd.DataFrame({
        "order_id": [f"ORD-{10000+i}" for i in range(n_orders)],
        "created_at": dates,
        "financial_status": rng.choice(["paid", "paid", "paid", "refunded", "partially_refunded"], n_orders),
        "product_type": rng.choice(categories, n_orders),
        "line_item_sku": [f"SKU-{rng.integers(100, 500)}" for _ in range(n_orders)],
        "line_item_quantity": rng.integers(1, 5, n_orders),
        "line_item_price": rng.uniform(15, 250, n_orders).round(2),
        "line_item_cost": rng.uniform(6, 120, n_orders).round(2),
        "total_price": rng.uniform(20, 800, n_orders).round(2),
        "staff_id": rng.choice(staff_ids, n_orders),
    })
    # Inject anomalies
    df.loc[rng.integers(0, n_orders, 20), "line_item_price"] = 0.0
    df.loc[rng.integers(0, n_orders, 10), "line_item_quantity"] = -1
    df.loc[rng.integers(0, n_orders, 5), "total_price"] = 9999.99
    return df


def run_milestone1(df, output_dir):
    print("\n=== MILESTONE 1: Data Cleaning + Margin Analysis ===")
    cleaner = DataCleaner()
    clean_df, anomaly_df, margin_report = cleaner.run_milestone1(df)
    clean_df.to_csv(output_dir / "m1_clean_orders.csv", index=False)
    anomaly_df.to_csv(output_dir / "m1_anomalies.csv", index=False)
    margin_report.to_csv(output_dir / "m1_margin_by_category.csv", index=False)
    print(f"  Clean orders: {len(clean_df):,} rows")
    print(f"  Anomalies flagged: {len(anomaly_df):,} rows")
    print(f"\nMargin by Category:")
    print(margin_report[["product_type","total_revenue","gross_margin_pct"]].to_string(index=False))
    return clean_df


def run_milestone2(clean_df, output_dir):
    print("\n=== MILESTONE 2: Commission Structure Design ===")
    designer = CommissionDesigner()
    staff_sales = designer.analyze_sales_distribution(clean_df)
    tiers = designer.suggest_tiers(clean_df)
    commission_df = designer.compute_commission(staff_sales, tiers["tiers"])
    commission_df.to_csv(output_dir / "m2_commission_by_staff.csv", index=False)
    print(f"  Suggested {len(tiers['tiers'])} tiers based on {tiers['basis_staff_count']} staff")
    for t in tiers["tiers"]:
        print(f"  {t['label']}: >${t['threshold_lo']:,.0f} at {t['commission_rate_pct']}%")
    event = designer.event_day_recommendation(clean_df)
    print(f"\n  Event day uplift: {event['avg_uplift_pct']}% | Recommended bonus: {event['recommended_event_bonus_pct']}%")


def run_milestone3(clean_df, output_dir):
    print("\n=== MILESTONE 3: Financial Model - New Hire Scenarios ===")
    modeler = FinancialModeler()
    monthly = modeler.monthly_metrics(clean_df)
    salary_options = [35000, 45000, 55000, 65000]
    scenarios = modeler.model_hire_scenarios(monthly, salary_options)
    inv = modeler.inventory_analysis(clean_df)
    scenarios.to_csv(output_dir / "m3_hire_scenarios.csv", index=False)
    print(scenarios[["annual_salary","monthly_total_cost","breakeven_additional_revenue","affordable"]].to_string(index=False))
    print(f"\n  Inventory: {inv.get('slow_mover_sku_count',0)} slow-mover SKUs = {inv.get('slow_mover_revenue_share_pct',0)}% of revenue")
    cleaner = DataCleaner()
    _, _, margin_report = cleaner.run_milestone1(clean_df)
    modeler.export_excel(scenarios, monthly, margin_report, str(output_dir / "m3_financial_model.xlsx"))
    print(f"  Excel workbook: {output_dir}/m3_financial_model.xlsx")


def main(args):
    output_dir = Path(args.output or "results")
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.demo:
        print("Running on synthetic demo data (2,000 orders)...")
        df = generate_demo_data()
    else:
        df = pd.read_csv(args.input)
        print(f"Loaded {len(df):,} rows from {args.input}")

    if args.milestone == 1 or args.all:
        clean_df = run_milestone1(df, output_dir)
    else:
        clean_df = df

    if args.milestone == 2 or args.all:
        run_milestone2(clean_df, output_dir)

    if args.milestone == 3 or args.all:
        run_milestone3(clean_df, output_dir)

    print(f"\nAll outputs saved to: {output_dir}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", help="Path to Shopify CSV export")
    parser.add_argument("--milestone", type=int, choices=[1, 2, 3])
    parser.add_argument("--all", action="store_true", help="Run all 3 milestones")
    parser.add_argument("--demo", action="store_true", help="Use synthetic demo data")
    parser.add_argument("--output", help="Output directory", default="results")
    args = parser.parse_args()
    if not args.demo and not args.input:
        parser.error("Provide --input or use --demo")
    main(args)
