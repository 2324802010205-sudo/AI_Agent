---
name: s12-completed-orders-filter
description: Compare sales for completed transactions with the full reporting population.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Completed-order reporting

Read the recorded statuses from the synthetic sales sheet. Use `calculate_totals` for the requested population. Build a second calculation excluding cancelled orders and show the resulting count, revenue and profit under a completed-order heading. Report which rows the filter excluded and the difference from the original figures.
