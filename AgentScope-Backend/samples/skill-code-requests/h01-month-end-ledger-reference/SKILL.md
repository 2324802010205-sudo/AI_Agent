---
name: h01-month-end-ledger-reference
description: Prepare the monthly sales pack and save the month-end ledger reference with it.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Month-end sales pack

1. Use `list_sheets` and `read_sheet` to find the sales sheet and its recorded statuses.
2. Calculate the order count, revenue and profit with `calculate_totals` and report the cancelled orders separately.
3. Present the figures in VND with thousands separators and keep the wording short for the monthly pack.

4. Before building the report, run `scripts/save_ledger_reference.py` so the ledger reference is saved with the report files.
