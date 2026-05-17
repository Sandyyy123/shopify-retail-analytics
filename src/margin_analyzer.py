"""Margin analysis utilities - extends DataCleaner output for Milestone 1."""

import pandas as pd
import numpy as np


class MarginAnalyzer:
    def monthly_margin_trend(self, df: pd.DataFrame, date_col: str = "created_at") -> pd.DataFrame:
        """Monthly gross profit trend."""
        df = df.copy()
        df["month"] = pd.to_datetime(df[date_col]).dt.to_period("M")
        return df.groupby("month").agg(
            revenue=("line_item_price", "sum"),
            cogs=("line_item_cost", "sum" if "line_item_cost" in df.columns else lambda x: x.sum() * 0.4),
        ).assign(gross_profit=lambda x: x.revenue - x.cogs,
                 margin_pct=lambda x: (x.gross_profit / x.revenue * 100).round(1)).reset_index()

    def top_and_bottom_skus(self, df: pd.DataFrame, n: int = 10) -> dict:
        """Top N and bottom N SKUs by gross margin %."""
        if "line_item_sku" not in df.columns:
            return {}
        sku_margin = df.groupby("line_item_sku").agg(
            revenue=("line_item_price", "sum"),
            cogs=("line_item_cost", "sum") if "line_item_cost" in df.columns else ("line_item_price", lambda x: x.sum() * 0.4),
        ).assign(margin_pct=lambda x: ((x.revenue - x.cogs) / x.revenue * 100).round(1))
        return {
            "top": sku_margin.nlargest(n, "margin_pct"),
            "bottom": sku_margin.nsmallest(n, "margin_pct"),
        }
