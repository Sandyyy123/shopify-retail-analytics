"""Milestone 2: Staff commission structure design from sales data."""

import pandas as pd
import numpy as np
from typing import List, Dict


class CommissionDesigner:
    def analyze_sales_distribution(self, df: pd.DataFrame, staff_col: str = "staff_id",
                                   revenue_col: str = "total_price") -> pd.DataFrame:
        """Percentile breakdown of per-staff sales."""
        staff_sales = df.groupby(staff_col)[revenue_col].sum().reset_index()
        staff_sales.columns = [staff_col, "total_sales"]
        staff_sales["percentile"] = staff_sales["total_sales"].rank(pct=True) * 100
        return staff_sales.sort_values("total_sales", ascending=False)

    def suggest_tiers(self, df: pd.DataFrame, staff_col: str = "staff_id",
                      revenue_col: str = "total_price", n_tiers: int = 3) -> dict:
        """Data-driven tier thresholds from actual sales distribution."""
        staff_sales = df.groupby(staff_col)[revenue_col].sum()
        percentiles = np.linspace(0, 100, n_tiers + 1)[1:-1]
        thresholds = [float(np.percentile(staff_sales, p)) for p in percentiles]
        rates = [0.03 + i * 0.015 for i in range(n_tiers)]  # 3%, 4.5%, 6%
        tiers = []
        prev = 0
        for i, (thresh, rate) in enumerate(zip(thresholds + [float("inf")], rates)):
            tiers.append({
                "tier": i + 1,
                "threshold_lo": round(prev, 2),
                "threshold_hi": round(thresh, 2) if thresh != float("inf") else None,
                "commission_rate_pct": round(rate * 100, 1),
                "label": ["Base", "Mid", "Top"][i] if i < 3 else f"Tier {i+1}",
            })
            prev = thresh
        return {"tiers": tiers, "basis_staff_count": len(staff_sales)}

    def compute_commission(self, staff_sales: pd.DataFrame, tiers: list,
                           sales_col: str = "total_sales") -> pd.DataFrame:
        """Apply tiered commission to each staff member."""
        def calc(sales):
            commission = 0.0
            for tier in tiers:
                lo = tier["threshold_lo"]
                hi = tier["threshold_hi"] or float("inf")
                rate = tier["commission_rate_pct"] / 100
                eligible = min(sales, hi) - lo
                if eligible > 0:
                    commission += eligible * rate
                sales = max(0, sales - (hi - lo))
            return round(commission, 2)
        result = staff_sales.copy()
        result["commission"] = result[sales_col].apply(calc)
        result["effective_rate_pct"] = (result["commission"] / result[sales_col] * 100).round(2)
        return result

    def event_day_recommendation(self, df: pd.DataFrame, date_col: str = "created_at") -> dict:
        """Analyze event day sales uplift and recommend bonus structure."""
        df = df.copy()
        df["date"] = pd.to_datetime(df[date_col]).dt.date
        daily = df.groupby("date")["total_price"].sum()
        median_day = float(daily.median())
        top_days = daily[daily > daily.quantile(0.90)]
        avg_uplift = float((top_days / median_day - 1).mean()) if len(top_days) else 0
        return {
            "median_daily_revenue": round(median_day, 2),
            "event_day_threshold": round(float(daily.quantile(0.90)), 2),
            "avg_uplift_pct": round(avg_uplift * 100, 1),
            "recommended_event_bonus_pct": min(round(avg_uplift * 50, 1), 25.0),
            "note": "Event bonus triggers when daily revenue exceeds 90th percentile. Recommended at ~50% of uplift to staff."
        }
