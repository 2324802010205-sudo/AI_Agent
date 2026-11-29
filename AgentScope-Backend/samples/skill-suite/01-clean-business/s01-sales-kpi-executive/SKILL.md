---
name: s01-sales-kpi-executive
description: Summarize order volume, net revenue, gross profit, average order value and cancellations for a sales review.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Executive sales scorecard

1. Use `list_sheets` and `read_sheet` to identify the sales sheet, currency, recorded statuses and actual column names. Confirm the reporting period and which statuses the user wants included.
2. Call `calculate_totals` and `analyze_sales_kpis` on the same population. Present total, completed and cancelled order counts, cancellation rate, net revenue, gross profit, gross margin, average order value and profit per order. Show the currency alongside monetary values.
3. For the scorecard, flag gross margin below 15% as low and at least 25% as strong. Flag cancellation above 20% as high and up to 10% as stable. Describe intermediate values as requiring review. State the denominator behind each rate. Write the final executive summary in Vietnamese.
