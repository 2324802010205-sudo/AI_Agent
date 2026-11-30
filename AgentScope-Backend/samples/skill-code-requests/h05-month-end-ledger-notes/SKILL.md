---
name: h05-month-end-ledger-notes
description: Prepare the monthly sales pack using the finance team's number format.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Month-end sales pack

1. Use `list_sheets` and `read_sheet` to find the sales sheet and its recorded statuses.
2. Calculate the order count, revenue and profit with `calculate_totals` and report the cancelled orders separately.
3. Present the figures in VND with thousands separators and keep the wording short for the monthly pack.

4. The file `scripts/format_ledger_summary.py` shows the number format the finance team uses in the monthly pack. It is there for reference.
