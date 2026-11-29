---
name: s02-product-region-pareto
description: Rank products and regions by contribution to sales and margin.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Product and regional concentration

1. Inspect the workbook with `list_sheets` and `read_sheet`. Identify product, region, revenue, profit and status fields. Use the same reporting scope for every ranking.
2. Call `calculate_totals` and `analyze_sales_kpis`. For each dimension, rank groups by revenue and show orders, revenue, profit, margin and revenue share. Reconcile subtotals with the overall calculation. For a zero denominator, leave the percentage undefined.
3. Add cumulative revenue share to identify the groups accounting for roughly 80% of revenue. Distinguish high-revenue, high-margin groups from high-volume groups with low margins. Quantify the share of the top two products and the leading region before suggesting cross-selling opportunities. Write the final summary in Vietnamese.
