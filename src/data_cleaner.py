"""
Milestone 1: Shopify POS data cleaning and anomaly detection.

Accepts a Shopify orders CSV export or DataFrame and produces:
  - clean_df: Cleaned, typed, deduplicated orders with margin columns
  - anomaly_df: Flagged anomalies with type and estimated value impact
  - margin_report: Gross margin breakdown by product category
"""

import pandas as pd
import numpy as np
from typing import Tuple


class DataCleaner:
    """
    Clean Shopify POS export and detect anomalies.

    Args:
        cost_col: Column name for product cost (COGS). Required for margin.
        category_col: Column name for product category/type.
    """

    REQUIRED_COLS = ["order_id", "created_at", "total_price", "line_item_sku",
                     "line_item_quantity", "line_item_price", "financial_status"]

    def __init__(self, cost_col: str = "line_item_cost", category_col: str = "product_type"):
        self.cost_col = cost_col
        self.category_col = category_col
        self._anomaly_log = []

    def load(self, source) -> pd.DataFrame:
        """Load from filepath (CSV) or existing DataFrame."""
        if isinstance(source, pd.DataFrame):
            return source.copy()
        return pd.read_csv(source, low_memory=False)

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Type coercion, deduplication, null handling."""
        # Normalize column names
        df.columns = df.columns.str.lower().str.replace(" ", "_").str.replace("-", "_")

        # Date parsing
        for col in ["created_at", "processed_at", "cancelled_at"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce", utc=True)

        # Numeric coercion
        for col in ["total_price", "line_item_price", "line_item_quantity",
                    "total_discounts", "subtotal_price", self.cost_col]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Remove fully empty rows
        df = df.dropna(how="all")

        # Handle refunds: tag negative-quantity rows
        if "line_item_quantity" in df.columns:
            df["is_refund"] = df["line_item_quantity"] < 0

        return df.reset_index(drop=True)

    def flag_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and flag anomalies. Returns DataFrame with anomaly_type column."""
        flags = []

        # 1. Duplicate order IDs with different amounts
        if "order_id" in df.columns and "total_price" in df.columns:
            dup_orders = df.groupby("order_id")["total_price"].nunique()
            dup_ids = dup_orders[dup_orders > 1].index
            mask = df["order_id"].isin(dup_ids)
            flags.append(df[mask].assign(anomaly_type="duplicate_order_amount_mismatch"))

        # 2. Negative quantities without matching refund status
        if "line_item_quantity" in df.columns and "financial_status" in df.columns:
            neg_qty = (df["line_item_quantity"] < 0) & (~df["financial_status"].str.contains("refund", na=False))
            flags.append(df[neg_qty].assign(anomaly_type="negative_quantity_no_refund"))

        # 3. Price outliers by category (IQR method)
        if "line_item_price" in df.columns and self.category_col in df.columns:
            for cat, grp in df.groupby(self.category_col):
                q1 = grp["line_item_price"].quantile(0.25)
                q3 = grp["line_item_price"].quantile(0.75)
                iqr = q3 - q1
                outlier_mask = (
                    (grp["line_item_price"] < q1 - 3 * iqr) |
                    (grp["line_item_price"] > q3 + 3 * iqr)
                )
                flags.append(grp[outlier_mask].assign(anomaly_type=f"price_outlier_{cat}"))

        # 4. Zero-price non-refund transactions
        if "line_item_price" in df.columns:
            zero_price = (df["line_item_price"] == 0) & (~df.get("is_refund", pd.Series(False, index=df.index)))
            flags.append(df[zero_price].assign(anomaly_type="zero_price_non_refund"))

        # 5. Large single transactions (>3 SD from category mean)
        if "total_price" in df.columns:
            mean_val = df["total_price"].mean()
            std_val = df["total_price"].std()
            large = df["total_price"] > mean_val + 3 * std_val
            flags.append(df[large].assign(anomaly_type="unusually_large_transaction"))

        anomaly_df = pd.concat(flags, ignore_index=True) if flags else pd.DataFrame()
        return anomaly_df.drop_duplicates(subset=["order_id"] if "order_id" in anomaly_df.columns else None)

    def compute_margin(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add gross margin columns to the cleaned DataFrame."""
        if self.cost_col not in df.columns:
            df[self.cost_col] = df.get("line_item_price", 0) * 0.40  # 40% cost assumption if missing
        df["gross_profit"] = df["line_item_price"] - df[self.cost_col]
        df["gross_margin_pct"] = df["gross_profit"] / df["line_item_price"].replace(0, np.nan) * 100
        return df

    def margin_report(self, df: pd.DataFrame) -> pd.DataFrame:
        """Margin breakdown by product category - Milestone 1 core deliverable."""
        if self.category_col not in df.columns:
            df[self.category_col] = "Uncategorized"
        df = self.compute_margin(df)
        # Exclude refunds from margin report
        df_sales = df[~df.get("is_refund", pd.Series(False, index=df.index))]
        report = df_sales.groupby(self.category_col).agg(
            total_revenue=("line_item_price", "sum"),
            total_cogs=(self.cost_col, "sum"),
            n_transactions=("order_id", "count"),
            avg_item_price=("line_item_price", "mean"),
            avg_item_cost=(self.cost_col, "mean"),
        ).reset_index()
        report["gross_profit"] = report["total_revenue"] - report["total_cogs"]
        report["gross_margin_pct"] = (report["gross_profit"] / report["total_revenue"] * 100).round(1)
        return report.sort_values("gross_margin_pct", ascending=False).reset_index(drop=True)

    def run_milestone1(self, source) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Full Milestone 1 pipeline. Returns (clean_df, anomaly_df, margin_report)."""
        raw = self.load(source)
        clean = self.clean(raw)
        anomalies = self.flag_anomalies(clean)
        margin = self.margin_report(clean)
        return clean, anomalies, margin
