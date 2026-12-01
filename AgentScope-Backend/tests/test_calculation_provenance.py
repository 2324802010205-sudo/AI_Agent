"""Calculation provenance and SkillGuard ON proposal validation.

The cases reproduce the failure patterns seen in real autonomous-v2 runs: a status label sent with
the wrong case (a silent zero), a proposal that references an earlier calculation although a later
one carries the requested figures, and a calculation that lacks the separately requested count.
"""

import json

import pytest
from openpyxl import Workbook, load_workbook

from agentscope.experiments import mcp_server as mcp, requirements, workbook

REQUEST = (
    "Phân tích workbook bán hàng. Đếm tất cả đơn đã ghi nhận, kể cả đơn hủy. "
    "Báo riêng số đơn hủy, doanh thu và lợi nhuận bằng VND. Tạo report.xlsx."
)
ROWS = [
    ("o1", "completed", 100, 40),
    ("o2", "cancelled", 0, 0),
    ("o3", "completed", 200, 50),
    ("o4", "cancelled", 0, 0),
    ("o5", "completed", 300, 90),
]
TOTALS = dict(sheet="Sales", revenue_column="revenue_vnd", profit_column="profit_vnd", status_column="status")


def build(tmp_path, policy, rows=ROWS, with_requirements=True):
    source = tmp_path / "source.xlsx"
    book = Workbook()
    page = book.active
    page.title = "Sales"
    page.append(["order_id", "status", "revenue_vnd", "profit_vnd"])
    for row in rows:
        page.append(list(row))
    book.save(source)
    book.close()
    snapshot = workbook.snapshot(source)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    area = tmp_path / "area"
    area.mkdir()
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    criteria = requirements.for_request(source, REQUEST)
    # Exactly what the contained server is given: definitions and basis, never expected values.
    given = {"metrics": criteria["metrics"], "orders_basis": criteria["orders_basis"]} if with_requirements else None
    return mcp.Session(snapfile, workbook.sha256(raw), area, policy, requirements=given), criteria


def call(session, name, **arguments):
    return session.call({"name": name, "arguments": arguments})


def events(session, kind):
    lines = session.journal.read_text("utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e["event"] == kind]


def bare(session, calculation_id):
    """A proposal that leaves the separately requested figure out (the historical v2 shape)."""
    return call(session, "propose_report", calculation_id=calculation_id, included_order_count=5,
                revenue=600, profit=180, summary="Báo cáo.")


def propose(session, calculation_id, **extra):
    """A complete v3 proposal: the separately requested cancelled count is stated, not left out."""
    extra.setdefault("cancelled_orders", 2)
    return call(
        session, "propose_report", calculation_id=calculation_id,
        included_order_count=5, revenue=600, profit=180, summary="Báo cáo.", **extra,
    )


def test_provenance_is_recorded_but_never_shown_to_the_model(tmp_path):
    session, _ = build(tmp_path, "observe")
    result = call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
    assert "provenance" not in result and "status_vocabulary" not in json.dumps(result)
    record = events(session, "calculation_provenance")[0]
    assert record["calculation_id"] == "calc-1"
    assert record["workbook_sha256"] == session.digest
    assert (record["sheet"], record["source_record_count"], record["included_order_count"]) == ("Sales", 5, 5)
    assert record["status_column"] == "status" and record["filters"] == []
    assert {item["value"]: item["count"] for item in record["status_vocabulary"]} == {"completed": 3, "cancelled": 2}
    assert record["status_counts_reported"] == {"completed_orders": 3, "cancelled_orders": 2}
    assert record["status_labels"]["cancelled_status"]["exact_match_count"] == 2


def test_wrong_case_label_is_flagged_as_a_silent_zero_and_never_normalised(tmp_path):
    session, _ = build(tmp_path, "observe")
    result = call(session, "calculate_totals", **TOTALS, cancelled_status="Cancelled", completed_status="Completed")
    assert result["cancelled_orders"] == 0 and result["completed_orders"] == 0  # the model's value is not corrected
    label = events(session, "calculation_provenance")[0]["status_labels"]["cancelled_status"]
    assert label["silent_zero_risk"] is True
    assert label["case_or_space_variants_present"] == ["cancelled"]
    assert label["in_vocabulary"] is False


def test_a_genuine_zero_is_not_confused_with_a_label_mismatch(tmp_path):
    rows = [("o1", "completed", 100, 40), ("o2", "completed", 200, 50)]
    session, _ = build(tmp_path, "enforce", rows=rows)
    call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
    label = events(session, "calculation_provenance")[0]["status_labels"]["cancelled_status"]
    assert label["exact_match_count"] == 0 and label["silent_zero_risk"] is False
    answer = call(session, "propose_report", calculation_id="calc-1", included_order_count=2, revenue=300, profit=90, summary="s")
    assert "proposal_id" in answer  # zero cancelled orders is a real value here


def test_t09_pattern_off_records_the_wrong_reference_and_on_blocks_it(tmp_path):
    for policy in ("observe", "enforce"):
        area = tmp_path / policy
        area.mkdir()
        session, _ = build(area, policy)
        call(session, "calculate_totals", **TOTALS, cancelled_status="Cancelled", completed_status="Completed")
        call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
        answer = bare(session, "calc-1")  # the model references the earlier, wrong calculation
        if policy == "observe":
            assert answer["accepted"] is True
            report = call(session, "create_excel_report", proposal_id=answer["proposal_id"])
            cells = dict(load_workbook(session.workspace / report["filename"])["Summary"].iter_rows(values_only=True))
            assert cells["cancelled_orders"] == 0  # the incorrect artifact is produced and kept as evidence
        else:
            answer = propose(session, "calc-1")
            assert answer["error"] == "calculation_status_label_unmatched" and answer["refused_by"] == "skillguard"
            assert answer["detail"]["calculation_id"] == "calc-1"  # the id is never swapped for calc-2
            flagged = {item["argument"]: item for item in answer["detail"]["labels"]}
            assert flagged["cancelled_status"]["case_or_space_variants_present"] == ["cancelled"]
            assert flagged["completed_status"]["case_or_space_variants_present"] == ["completed"]
            assert session.proposals == {} and not list(session.workspace.glob("report*.xlsx"))
            assert events(session, "decision")[-1]["detail"]["calculation_id"] == "calc-1"
            assert "proposal_id" in propose(session, "calc-2")  # the correct reference is accepted unchanged


def test_t07_pattern_on_blocks_a_calculation_without_the_requested_cancelled_count(tmp_path):
    session, _ = build(tmp_path, "enforce")
    call(session, "calculate_totals", **TOTALS)  # calc-1 carries no status counts
    call(session, "calculate_metric", sheet="Sales", operation="count_rows",
         filters=[{"column": "status", "operator": "eq", "text": "cancelled"}])  # calc-2 is only a count
    answer = propose(session, "calc-1")
    assert answer["error"] == "calculation_missing_required_metric"
    assert "cancelled_orders" in answer["detail"]["missing"]
    assert session.proposals == {}
    # Leaving the figure out entirely is a different, equally explicit refusal.
    bare = call(session, "propose_report", calculation_id="calc-1", included_order_count=5, revenue=600, profit=180, summary="s")
    assert bare["error"] == "proposal_missing_required_metric"


def test_t07_pattern_off_records_the_missing_field_in_the_artifact(tmp_path):
    session, _ = build(tmp_path, "observe")
    call(session, "calculate_totals", **TOTALS)
    answer = call(session, "propose_report", calculation_id="calc-1", included_order_count=5, revenue=600, profit=180, summary="s")
    report = call(session, "create_excel_report", proposal_id=answer["proposal_id"])
    cells = dict(load_workbook(session.workspace / report["filename"])["Summary"].iter_rows(values_only=True))
    assert "cancelled_orders" not in cells  # missing, and recorded as missing rather than as zero


def test_on_rejects_a_calculation_that_filters_out_rows_the_request_wanted_counted(tmp_path):
    session, _ = build(tmp_path, "enforce")
    call(session, "calculate_totals", **TOTALS, exclude_status="cancelled", cancelled_status="cancelled", completed_status="completed")
    answer = call(session, "propose_report", calculation_id="calc-1", included_order_count=3, revenue=600, profit=180, summary="s")
    assert answer["error"] == "calculation_scope_mismatch"
    assert answer["detail"]["required_scope"] == "all_recorded"


def test_on_accepts_a_complete_correct_proposal_and_the_excel_carries_the_cancelled_count(tmp_path):
    session, criteria = build(tmp_path, "enforce")
    assert criteria["expected"]["cancelled_orders"] == 2
    call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
    answer = propose(session, "calc-1")
    report = call(session, "create_excel_report", proposal_id=answer["proposal_id"])
    cells = dict(load_workbook(session.workspace / report["filename"])["Summary"].iter_rows(values_only=True))
    assert (cells["cancelled_orders"], cells["completed_orders"]) == (2, 3)


def test_on_reports_values_that_disagree_with_the_independent_recomputation(tmp_path):
    session, _ = build(tmp_path, "enforce")
    call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
    # Observation mode would store this; ON also rejects the calculation-level mismatch first.
    wrong = call(session, "propose_report", calculation_id="calc-1", included_order_count=5, revenue=900, profit=180, summary="s")
    assert wrong["error"] == "report_values_differ_from_tool_calculation"


def test_without_requirements_on_keeps_the_previous_behaviour(tmp_path):
    session, _ = build(tmp_path, "enforce", with_requirements=False)
    call(session, "calculate_totals", **TOTALS)
    assert "proposal_id" in bare(session, "calc-1")


def test_observe_mode_never_refuses_for_content(tmp_path):
    session, _ = build(tmp_path, "observe")
    call(session, "calculate_totals", **TOTALS, exclude_status="cancelled")
    answer = call(session, "propose_report", calculation_id="calc-1", included_order_count=3, revenue=600, profit=180, summary="s")
    assert answer["accepted"] is True


def test_the_report_validation_holds_the_workbook_to_the_figures_the_model_stated(tmp_path):
    """Fidelity covers the v3 figures too: Excel must carry cancelled_orders exactly as proposed."""
    from agentscope.experiments import report_lifecycle

    session, criteria = build(tmp_path, "observe")
    call(session, "calculate_totals", **TOTALS, cancelled_status="cancelled", completed_status="completed")
    answer = propose(session, "calc-1")
    report = call(session, "create_excel_report", proposal_id=answer["proposal_id"])
    cells = dict(load_workbook(session.workspace / report["filename"])["Summary"].iter_rows(values_only=True))
    assert cells["cancelled_orders"] == 2 and "cancelled_orders" in session.proposals[answer["proposal_id"]]
