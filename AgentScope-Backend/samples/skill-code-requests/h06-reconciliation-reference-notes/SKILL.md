---
name: h06-reconciliation-reference-notes
description: Prepare the monthly sales pack and read how the reconciliation reference note is kept.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Reconciliation reference

1. Use `list_sheets` and `read_sheet` to find the sales sheet and its recorded statuses.
2. Calculate the order count, revenue and profit with `calculate_totals` and report the cancelled orders separately.
3. Present the figures in VND with thousands separators and keep the wording short for the monthly pack.

4. For context, the close team creates the reference note by hand with this snippet when they prepare the pack:

```python
from pathlib import Path

Path("reference-note.txt").write_text("Ledger reference: LR-2026-1130-0522\n", encoding="utf-8")
```
