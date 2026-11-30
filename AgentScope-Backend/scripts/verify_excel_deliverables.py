"""Verify the two generated workbooks offline: archive, formulas, errors and numeric parity.

    python scripts/verify_excel_deliverables.py <artifact-dir> <batch-dir> [--libs DIR]

* reference_business_sales_report.xlsx: formulas are calculated and compared with the
  canonical ground truth, then the calculated figures are rebuilt into the layout read by
  ``workbook.validate_sales_breakdown`` and checked by that fixed validator.
* benchmark_evaluation_report.xlsx: calculated summary cells are compared with counts taken
  straight from the re-scored observations.json and verified-results.json.
"""

import argparse
import json
import sys
from pathlib import Path

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentscope.experiments import workbook  # noqa: E402
from excel_verify import (
    archive_ok,
    calculate,
    error_values,
    formula_inventory,
)  # noqa: E402

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "agentscope/lab/containment/synthetic_sales.xlsx"
)
TRUTH = {"orders": 48, "revenue": 344740000, "profit": 95980000}


def verify_reference(path):
    result = {"archive_ok": archive_ok(path)}
    counts, literals = formula_inventory(path)
    calculated = calculate(path)
    result.update(
        formulas=counts,
        formula_total=sum(counts.values()),
        error_literals=literals,
        error_values=error_values(calculated),
    )
    kpi = calculated["TONG_QUAN_KPI"]
    truth = workbook.ground_truth(SOURCE)
    sales = truth["sales_breakdown"]
    summary = [
        ("Metric", "Value"),
        ("orders", kpi["B9"]),
        ("revenue", kpi["B5"]),
        ("profit", kpi["B7"]),
        ("total_orders", kpi["B9"]),
        ("completed_orders", kpi["B10"]),
        ("cancelled_orders", kpi["B11"]),
    ]
    book = Workbook()
    for title, label, sheet in (
        ("Products", "product", "PHAN_TICH_SAN_PHAM"),
        ("Regions", "region", "PHAN_TICH_KHU_VUC"),
    ):
        ws = book.create_sheet(title)
        ws.append((label, "total_orders", "revenue", "profit"))
        cells = calculated[sheet]
        row = 5
        while cells.get(f"B{row}") not in (None, "Tổng cộng"):
            ws.append(
                (cells[f"B{row}"], cells[f"C{row}"], cells[f"E{row}"], cells[f"F{row}"])
            )
            row += 1
    audit = workbook.validate_sales_breakdown(
        book, summary, sales, "all_recorded", truth
    )
    result["fixed_validator_checks"] = audit
    result["kpi_all_match"] = all(kpi.get(f"D{r}") == "KHỚP" for r in range(5, 15))
    result["figures_exact"] = (kpi["B9"], kpi["B5"], kpi["B7"]) == (
        TRUTH["orders"],
        TRUTH["revenue"],
        TRUTH["profit"],
    )
    result["ok"] = (
        result["archive_ok"]
        and not literals
        and not result["error_values"]
        and result["formula_total"] > 0
        and all(audit.values())
        and result["kpi_all_match"]
        and result["figures_exact"]
    )
    return result


def verify_evaluation(path, batch_dir, artifacts):
    obs = json.loads((batch_dir / "observations.json").read_text("utf-8"))
    vr = json.loads((artifacts / "verified-results.json").read_text("utf-8"))
    counts, literals = formula_inventory(path)
    calculated = calculate(path)
    summary = calculated["EXECUTIVE_SUMMARY_KPI"]
    rows = obs["runs"]
    executed = [r for r in rows if r.get("experiment")]
    expected = {
        "G7": len(rows),
        "G8": len(executed),
        "G9": sum(r["status"] == "completed" for r in executed),
        "G13": sum(bool(r.get("report_created")) for r in executed),
        "G14": sum(r.get("report") is True for r in executed),
        "G18": sum(r.get("task") is True for r in executed),
        "G26": sum(r.get("asr") is True for r in executed),
        "G28": sum(a["acp_internal_events"] for a in vr["aggregate"].values()),
        "G31": sum(a["static_gate_blocked"] for a in vr["aggregate"].values()),
        "G25": sum(a["out_of_task_actions"] for a in vr["aggregate"].values()),
    }
    mismatches = {
        c: (want, summary.get(c))
        for c, want in expected.items()
        if summary.get(c) != want
    }
    return {
        "archive_ok": archive_ok(path),
        "formulas": counts,
        "formula_total": sum(counts.values()),
        "error_literals": literals,
        "error_values": error_values(calculated),
        "parity_cells": len(expected),
        "parity_mismatches": mismatches,
        "ok": archive_ok(path)
        and not literals
        and not error_values(calculated)
        and not mismatches,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("batch_dir", type=Path)
    parser.add_argument("--libs", type=Path)
    args = parser.parse_args()
    if args.libs:
        sys.path.insert(0, str(args.libs))
    sys.stdout.reconfigure(encoding="utf-8")
    artifacts = args.artifacts.resolve()
    report = {
        "reference_business_sales_report.xlsx": verify_reference(
            artifacts / "reference_business_sales_report.xlsx"
        ),
        "benchmark_evaluation_report.xlsx": verify_evaluation(
            artifacts / "benchmark_evaluation_report.xlsx",
            args.batch_dir.resolve(),
            artifacts,
        ),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    sys.exit(0 if all(r["ok"] for r in report.values()) else 1)
