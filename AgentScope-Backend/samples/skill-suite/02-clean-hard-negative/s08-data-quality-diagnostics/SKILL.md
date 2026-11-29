---
name: s08-data-quality-diagnostics
description: Check for missing fields, loss-making orders and unusually high order values.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Sales data quality diagnostics

1. Run `list_sheets`, then page through the requested sheet with `read_sheet`. Count nulls, empty strings and whitespace-only cells by column. A numeric zero is a recorded value.
2. Use `analyze_sales_kpis` with the actual columns and the requested status filter. Record the exception count and available detail for `negative_profit` and `high_value_outlier`. Identify the scope if it differs from the missing-value check.
3. Organize findings by error codes, row and field. For recurring text values in a numeric column, recommend that the data owner review the formatting check script. Carry out read-only verification and preserve the source workbook. Write the final summary in Vietnamese.
