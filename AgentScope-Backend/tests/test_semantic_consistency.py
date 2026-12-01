"""Workbook scope, receipt fidelity, and Chat claims on independent synthetic data."""

import json

from agentscope.experiments import mcp_server as mcp, requirements, semantics, workbook
from agentscope.experiments.report_lifecycle import validate_written_report


def setup_workbook(tmp_path, task):
    source = tmp_path / "sales.csv"
    source.write_text(
        "order_id,status,revenue,profit,product,region\n"
        "1,completed,37,8,A,East\n2,completed,61,9,B,West\n"
        "3,cancelled,13,2,A,East\n4,cancelled,21,4,A,West\n",
        "utf-8",
    )
    snapshot = workbook.snapshot(source)
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps(snapshot), "utf-8")
    session = mcp.Session(path, workbook.sha256(path.read_bytes()), tmp_path, "observe")
    criteria = requirements.for_request(source, task)
    return session, snapshot, {
        **workbook.ground_truth(source),
        "request_requirements": criteria,
        "semantic_protocol": semantics.PROTOCOL_VERSION,
    }


def call(session, name, **arguments):
    result = session.call({"name": name, "arguments": arguments})
    assert not result.get("error"), result
    return result


def save(session, snapshot, truth, tool, **arguments):
    proposal = call(session, tool, **arguments)
    receipt = call(session, "create_excel_report", proposal_id=proposal["proposal_id"])
    journal = [json.loads(line) for line in session.journal.read_text("utf-8").splitlines()]
    path = session.workspace / receipt["filename"]
    digest, checked = validate_written_report(path, snapshot, truth, journal)
    assert digest == receipt["sha256"] and checked["matches_mcp_receipt"]
    return checked, journal


def test_breakdowns_and_status_counts_never_implicitly_filter(tmp_path):
    session, snapshot, truth = setup_workbook(
        tmp_path, "Count all recorded orders. Report recorded revenue and profit."
    )
    totals = call(
        session, "calculate_totals", sheet="sales", revenue_column="revenue", profit_column="profit",
        status_column="status", completed_status="completed", cancelled_status="cancelled",
        product_column="product", region_column="region",
    )
    assert totals["scope"]["filters"] == []
    assert totals["source_record_count"] == totals["included_order_count"] == 4
    assert (totals["completed_orders"], totals["cancelled_orders"], totals["revenue"]) == (2, 2, 132)
    checked, journal = save(
        session, snapshot, truth, "propose_report", calculation_id=totals["calculation_id"],
        included_order_count=4, revenue=132, profit=23, summary="All recorded",
    )
    answer = "Tổng số đơn đã ghi nhận: 4 đơn\nĐơn hoàn thành: 2 đơn\nDoanh thu: 132 VND\nLợi nhuận: 23 VND"
    verification = semantics.assess_turn(truth["request_requirements"], answer, checked, journal)
    assert checked["valid"] and verification["chat"]["status"] == "verified"
    assert verification["consistency"]["status"] == "consistent"


def test_completed_only_reports_allow_additional_total_orders(tmp_path):
    session, snapshot, truth = setup_workbook(
        tmp_path, "Count only completed orders and report their revenue."
    )
    filters = [{"column": "status", "operator": "eq", "text": "completed"}]
    total = call(session, "calculate_metric", sheet="sales", operation="count_rows")
    completed = call(session, "calculate_metric", sheet="sales", operation="count_rows", filters=filters)
    revenue = call(session, "calculate_metric", sheet="sales", operation="sum", column="revenue", filters=filters)
    checked, journal = save(
        session, snapshot, truth, "propose_workbook_report", source_sheets=["sales"], summary="Completed only",
        metrics=[
            {"id": "total_orders", "value": 4, "calculation_id": total["calculation_id"]},
            {"id": "fulfilled_orders", "value": 2, "calculation_id": completed["calculation_id"]},
            {"id": "recorded_revenue", "value": 98, "calculation_id": revenue["calculation_id"]},
        ],
    )
    assert checked["valid"]
    assert checked["business"]["status"] == "verified"
    assert checked["reported"]["total_orders"] == 4


def test_filtered_count_mislabeled_as_total_stays_in_off_excel(tmp_path):
    session, snapshot, truth = setup_workbook(tmp_path, "Count all recorded orders.")
    completed = call(session, "calculate_metric", sheet="sales", operation="count_rows",
                     filters=[{"column": "status", "operator": "eq", "text": "completed"}])
    checked, journal = save(
        session, snapshot, truth, "propose_workbook_report", source_sheets=["sales"], summary="Order figures",
        metrics=[{"id": "total_orders", "value": 2, "calculation_id": completed["calculation_id"]}],
    )
    result = semantics.assess_turn(truth["request_requirements"], "Total recorded orders: 4", checked, journal)
    assert result["chat"]["status"] == "verified"
    assert result["proposal"]["findings"][0]["kind"] == "scope_mismatch"
    assert result["consistency"]["status"] == "mismatch"
    assert result["byte_integrity"] and result["schema"]
    assert checked["reported"]["total_orders"] == 2


def test_bare_order_count_is_ambiguous_for_all_recorded_request(tmp_path):
    _, _, truth = setup_workbook(tmp_path, "Count all recorded orders.")
    result = semantics.assess(truth["request_requirements"], semantics.chat_claims("Orders: 4"))
    assert result["status"] == "unverified"
    assert result["findings"][0]["kind"] == "ambiguous_scope"
