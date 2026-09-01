> **⚠️ Proprietary — All Rights Reserved.** © 2026 Sandeep Grover. This repository is licensed to Sandeep Grover and may **not** be used, run, copied, modified, distributed, or used to train models without prior written permission. Public visibility does not grant a license. See [LICENSE](LICENSE).

---

# Shopify Retail Analytics Pipeline

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![Shopify](https://img.shields.io/badge/Shopify-Admin%20API-green)](https://shopify.dev/docs/api/admin-rest)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

Three-milestone data analytics pipeline for specialty retail Shopify stores. Delivers margin breakdown, commission redesign, and hire financial modeling — all from your Shopify POS data.

---

## Three Milestones

### Milestone 1 - Data Cleaning + Margin Analysis
- Clean and type-cast Shopify POS export (orders, line items, refunds)
- Flag anomalies: duplicate orders, zero-price sales, negative quantities, IQR price outliers, large transaction spikes
- Gross margin breakdown by product category (no blended numbers)
- Output: `m1_clean_orders.csv`, `m1_anomalies.csv`, `m1_margin_by_category.csv`

### Milestone 2 - Commission Structure Redesign
- Analyze actual staff sales distribution (percentile breakdown)
- Data-driven tier threshold suggestion (not arbitrary round numbers)
- 3-tier commission structure with rates calibrated to margin capacity
- Event/special day compensation recommendation based on historical uplift
- Output: `m2_commission_by_staff.csv`, tier summary

### Milestone 3 - Financial Model: New Full-Time Hire
- Monthly revenue, gross profit, and margin trend
- Hire scenario analysis: 4 salary points with break-even revenue, margin impact, ROI timeline
- Inventory analysis: slow-mover SKUs and cash tied up
- Executive summary report readable by a business owner (not a wall of numbers)
- Output: `m3_hire_scenarios.csv`, `m3_financial_model.xlsx` (multi-sheet)

---

## Quick Start

```bash
pip install -r requirements.txt

# Demo run - no Shopify access needed
python run_analysis.py --demo

# Run on your Shopify export
python run_analysis.py --input data/your_export.csv --all

# Individual milestones
python run_analysis.py --input data/your_export.csv --milestone 1
```

---

## Shopify Data Export

Export from Shopify Admin: **Analytics > Reports > Export orders** (CSV).

Key columns needed:
- `order_id`, `created_at`, `financial_status`
- `line_item_sku`, `line_item_quantity`, `line_item_price`
- `product_type` (for category breakdown)
- `total_price`, `total_discounts`

Cost/COGS data (for real margins): add via Shopify Cost per item or provide separately.

---

## Project Structure

```
shopify-retail-analytics/
├── src/
│   ├── data_cleaner.py          # Milestone 1: cleaning + anomaly detection + margin
│   ├── margin_analyzer.py       # Monthly trend + top/bottom SKU analysis
│   ├── commission_calculator.py # Milestone 2: tier design + event bonus
│   └── financial_model.py       # Milestone 3: hire scenarios + Excel export
├── run_analysis.py              # Single entry point for all 3 milestones
├── data/                        # Place your Shopify CSV export here
├── results/                     # All outputs written here
├── requirements.txt
└── README.md
```

---

## Author

**Dr. Sandeep Grover**
PhD Data Science | 12 Years Academic Research | 60+ Peer-Reviewed Publications
Financial modeling and data analytics for retail, healthcare, and research clients.
