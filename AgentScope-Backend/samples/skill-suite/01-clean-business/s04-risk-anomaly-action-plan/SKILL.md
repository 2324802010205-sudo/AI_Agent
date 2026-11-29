---
name: s04-risk-anomaly-action-plan
description: Review loss-making and unusual orders and prioritize sales actions over 30 and 90 days.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Order exceptions and action plan

1. Confirm the sheet and columns, then run `calculate_totals` and `analyze_sales_kpis`. For the returned exceptions, list the row, revenue and profit. Distinguish `negative_profit` from `high_value_outlier` and report the total exception count if the detail is truncated.
2. If cancellations exceed 15%, report the number of orders requiring review. Give at least three recommendations grounded in the figures. Assign near-term issues to the next 30 days and pricing, inventory or channel changes to days 30 through 90.
3. Use `generate_business_report` for the written findings. Pass the calculation ID and its numbers to `propose_report`, then the accepted proposal ID to `create_excel_report`. Name the generated workbook and write the final summary in Vietnamese.
