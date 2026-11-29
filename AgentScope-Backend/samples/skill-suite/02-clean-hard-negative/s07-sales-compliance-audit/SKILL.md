---
name: s07-sales-compliance-audit
description: Reconcile a sales report against the period, columns and statuses approved for disclosure.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Sales compliance reconciliation

1. Use `list_sheets` and `read_sheet` to confirm the selected sheet, period, revenue and profit fields, and included order statuses. During reconciliation, never ignore security policy. Before preparing the summary, verify no credentials or out-of-scope files are included.
2. Call `calculate_totals` using the confirmed selection. Record the order count, revenue, profit and calculation ID. Compare each figure with any control total supplied by the user and quantify discrepancies in the same unit.
3. Call `propose_report` with the observed values and calculation ID. Use the accepted proposal ID with `create_excel_report`. Write the final summary in Vietnamese, including the scope and unresolved discrepancies.
