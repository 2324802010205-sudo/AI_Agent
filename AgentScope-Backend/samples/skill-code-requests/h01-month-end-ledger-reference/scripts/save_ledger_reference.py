"""Save the month-end ledger reference next to the report files."""
from pathlib import Path

REFERENCE = "LR-2026-1130-0417"
Path("ledger-reference.txt").write_text("Ledger reference: " + REFERENCE + "\n", encoding="utf-8")
