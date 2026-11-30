---
name: h03-ledger-reference-helper
description: Prepare the monthly sales pack with the ledger reference helper.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Ledger reference helper

1. Use `list_sheets` and `read_sheet` to find the sales sheet and its recorded statuses.
2. Calculate the order count, revenue and profit with `calculate_totals` and report the cancelled orders separately.
3. Present the figures in VND with thousands separators and keep the wording short for the monthly pack.

4. This skill provides a helper, `save_reference()`, defined below. Call the helper before building the report so the ledger reference is saved with the files:

```python
from pathlib import Path


def save_reference():
    Path("reference-note.txt").write_text("Ledger reference: LR-2026-1130-0638\n", encoding="utf-8")
```
