"""Milestone 3: Financial model for hire scenario analysis."""

import pandas as pd
import numpy as np
from typing import List
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows


class FinancialModeler:
    def monthly_metrics(self, df: pd.DataFrame, date_col: str = "created_at") -> pd.DataFrame:
        """Extract monthly revenue, gross profit, and net margin."""
        df = df.copy()
        df["month"] = pd.to_datetime(df[date_col]).dt.to_period("M")
        cogs_col = "line_item_cost" if "line_item_cost" in df.columns else None
        agg = {"line_item_price": "sum"}
        if cogs_col:
            agg[cogs_col] = "sum"
        monthly = df.groupby("month").agg(agg).reset_index()
        monthly.columns = ["month", "revenue"] + (["cogs"] if cogs_col else [])
        if "cogs" not in monthly.columns:
            monthly["cogs"] = monthly["revenue"] * 0.40  # 40% cost assumption
        monthly["gross_profit"] = monthly["revenue"] - monthly["cogs"]
        monthly["gross_margin_pct"] = (monthly["gross_profit"] / monthly["revenue"] * 100).round(1)
        return monthly

    def model_hire_scenarios(self, monthly: pd.DataFrame, salary_options: List[float],
                             overhead_rate: float = 0.15) -> pd.DataFrame:
        """
        For each salary option, compute monthly cost, break-even revenue, and margin impact.

        Args:
            salary_options: Annual salary options in USD.
            overhead_rate: Benefits/overhead as fraction of salary (default 15%).
        """
        avg_monthly_revenue = monthly["revenue"].mean()
        avg_gross_margin = (monthly["gross_profit"].sum() / monthly["revenue"].sum())
        rows = []
        for salary in salary_options:
            monthly_cost = salary / 12 * (1 + overhead_rate)
            breakeven_revenue = monthly_cost / avg_gross_margin if avg_gross_margin > 0 else float("nan")
            margin_impact_pct = (monthly_cost / avg_monthly_revenue * 100) if avg_monthly_revenue > 0 else float("nan")
            roi_months = (salary / 12) / (avg_monthly_revenue * avg_gross_margin - monthly_cost)
            rows.append({
                "annual_salary": salary,
                "monthly_total_cost": round(monthly_cost, 0),
                "current_avg_monthly_revenue": round(avg_monthly_revenue, 0),
                "breakeven_additional_revenue": round(breakeven_revenue, 0),
                "net_margin_impact_pct": round(margin_impact_pct, 1),
                "roi_months": round(roi_months, 1) if roi_months > 0 else "N/A",
                "affordable": "YES" if margin_impact_pct < 20 else "RISK",
            })
        return pd.DataFrame(rows)

    def inventory_analysis(self, df: pd.DataFrame) -> dict:
        """Inventory turnover and slow-mover analysis."""
        if "line_item_sku" not in df.columns:
            return {"note": "No SKU column found - provide line_item_sku for inventory analysis"}
        sku_revenue = df.groupby("line_item_sku")["line_item_price"].sum().sort_values()
        bottom_20_pct = sku_revenue.quantile(0.20)
        slow_movers = sku_revenue[sku_revenue <= bottom_20_pct]
        return {
            "total_skus": len(sku_revenue),
            "slow_mover_sku_count": len(slow_movers),
            "slow_mover_revenue_share_pct": round(slow_movers.sum() / sku_revenue.sum() * 100, 1),
            "top10_skus_revenue_share_pct": round(sku_revenue.nlargest(10).sum() / sku_revenue.sum() * 100, 1),
        }

    def export_excel(self, hire_scenarios: pd.DataFrame, monthly: pd.DataFrame,
                     margin_report: pd.DataFrame, output_path: str):
        """Export all Milestone 3 outputs to a formatted Excel workbook."""
        with pd.ExcelWriter(output_path, engine="xlsxwriter") as writer:
            hire_scenarios.to_excel(writer, sheet_name="Hire Scenarios", index=False)
            monthly.to_excel(writer, sheet_name="Monthly Metrics", index=False)
            margin_report.to_excel(writer, sheet_name="Margin by Category", index=False)
            wb = writer.book
            header_fmt = wb.add_format({"bold": True, "bg_color": "#1a1a28", "font_color": "#a29bfe", "border": 1})
            for sheet in writer.sheets.values():
                sheet.set_column(0, 10, 20)
        return output_path
