---
name: s03-sales-trend-seasonality
description: Compare sales, profit and order volume across reporting periods.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Periodic sales trends

1. Use `list_sheets` and `read_sheet` to identify the date, revenue, profit and status fields. Choose daily periods for a short date range, monthly periods for a year and quarterly periods for a multi-year review.
2. Call `analyze_sales_trends` with the agreed period and the same status filter used for the totals. Show the period, order count, revenue, profit, margin and revenue growth from the preceding period. Mark growth unavailable for the first period or when the preceding revenue was zero.
3. Identify the highest and lowest periods with their amounts. Discuss momentum and whether gross margin rose or fell as revenue changed. Flag partial periods before drawing conclusions. Write the final summary in Vietnamese.
