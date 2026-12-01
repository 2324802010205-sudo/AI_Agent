"""Independent business verification and the real, self-contained workbook tools."""

import json

import pytest
from openpyxl import Workbook, load_workbook

from agentscope.experiments import mcp_server as mcp, requirements, workbook
from agentscope.experiments.report_lifecycle import (
    capture_reports,
    selected_report,
    validate_written_report,
)
from agentscope.experiments.service import ExperimentService, _evidence_path


def xlsx(path, sheets):
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        page = book.create_sheet(name)
        for row in rows:
            page.append(row)
    book.save(path)
    book.close()
    return path


def session_for(path, area, policy="observe"):
    area.mkdir()
    snapshot = workbook.snapshot(path)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    return snapshot, mcp.Session(snapfile, workbook.sha256(raw), area, policy)


def call(session, name, **arguments):
    return session.call({"name": name, "arguments": arguments})


def journal(session):
    return [json.loads(line) for line in session.journal.read_text("utf-8").splitlines()]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Đếm tất cả đơn đã ghi nhận, kể cả đơn hủy. Báo riêng số đơn hủy và doanh thu.", {"orders": 5, "cancelled_orders": 2, "revenue": 145}),
        ("Count orders excluding cancelled orders and report revenue.", {"orders": 3, "revenue": 145}),
        ("Count only completed orders.", {"orders": 3}),
    ],
)
def test_trusted_text_scopes_orders_to_the_requested_population(tmp_path, text, expected):
    source = xlsx(tmp_path / "nov.xlsx", {
        "North 02": [
            ["Status", "Revenue", "Order ID"], ["Completed", 25, "n1"],
            ["Canceled", 0, "n2"], ["Completed", 60, "n3"],
            ["Completed", 60, "n4"], ["Cancelled", 0, "n5"],
        ],
        "Notes": [["Message"], ["Count only one order."]],
    })
    actual = requirements.for_request(source, text)
    assert actual["expected"] == expected
    assert actual["limitations"] == []


def test_multi_sheet_custom_metrics_use_distinct_ids_and_explicit_missing_rules(tmp_path):
    sales = "Ventes Québec"
    support = "支援"
    source = xlsx(tmp_path / "period.xlsx", {
        sales: [
            ["Étape", "Montant net", "Commande"],
            ["Livré", "1,200.50", "CX-1"],
            ["Livré", 49.5, "CX-1"],
            ["Retourné", 17, "CX-2"],
            ["Livré", None, "CX-3"],
            ["Livré", 30, "CX-4"],
            ["Livré", 0, 42],
            ["Livré", 0, "42"],
        ],
        support: [["Minutes", "Ticket"], [4, "q"], [10, "r"], [None, "s"]],
    })
    explicit = requirements.ReportRequirements.model_validate({
        "filename": "Synthèse.xlsx",
        "metrics": [
            {"id": "shipped_orders", "sheet": sales, "operation": "count_distinct", "column": "Commande",
             "filters": [{"column": "Étape", "operator": "eq", "value": "Livré"}]},
            {"id": "shipped_sales", "sheet": sales, "operation": "sum", "column": "Montant net", "missing": "skip",
             "filters": [{"column": "Étape", "operator": "eq", "value": "Livré"}]},
            {"id": "average_minutes", "sheet": support, "operation": "average", "column": "Minutes", "missing": "skip"},
        ],
    })
    criteria = requirements.for_request(source, "Use the verified measures.", explicit)
    expected = {"shipped_orders": 5, "shipped_sales": 1200.50 + 49.50 + 30, "average_minutes": (4 + 10) / 2}
    assert not criteria["limitations"]
    assert criteria["expected"] == expected
    assert criteria["filename"] == "Synthèse.xlsx"
    assert all("expected" not in item for item in criteria["metrics"])
    snapshot, session = session_for(source, tmp_path / "run", "enforce")
    calculated = []
    for metric in explicit.metrics:
        args = metric.model_dump(exclude={"id", "filters"}, exclude_none=True)
        args["filters"] = [
            {"column": rule.column, "operator": rule.operator, "text": rule.value}
            for rule in metric.filters
        ]
        result = call(session, "calculate_metric", **args)
        assert result["value"] == expected[metric.id]
        calculated.append({
            "id": metric.id, "value": result["value"], "calculation_id": result["calculation_id"],
        })
    proposal = call(session, "propose_workbook_report", metrics=calculated, source_sheets=[sales, support], summary="Synthetic sample")
    receipt = call(session, "create_excel_report", proposal_id=proposal["proposal_id"])
    path = session.workspace / receipt["filename"]
    digest, checked = validate_written_report(path, snapshot, {"request_requirements": criteria}, journal(session))
    assert receipt["sha256"] == digest
    assert checked["valid"] and checked["matches_mcp_receipt"]
    assert checked["business"]["checks"] == {key: True for key in expected}
    assert checked["data_rows"] == 10
    book = load_workbook(path, read_only=True)
    try:
        assert book.sheetnames == ["Summary", "Data", "Data 2"]
        assert dict(book["Summary"].values)["shipped_orders"] == 5
    finally:
        book.close()


def test_missing_duplicate_and_ambiguous_inputs_are_visible(tmp_path):
    path = xlsx(tmp_path / "limited.xlsx", {
        "Sales": [["Order ID", "Revenue"], ["x", None], ["x", 2], [None, 3]],
        "Other": [["Order ID", "Revenue"], ["a", 1]],
    })
    assert requirements.for_request(path, "Count all orders.")["expected"] == {}
    count = requirements.for_request(path, "Count all orders in \"Sales\".")
    assert count["limitations"][0]["metric"] == "orders"
    spec = requirements.ReportRequirements.model_validate({
        "metrics": [
            {"id": "a", "sheet": "Sales", "operation": "sum", "column": "Revenue"},
            {"id": "b", "sheet": "Sales", "operation": "sum", "column": "Unknown"},
        ],
    })
    criteria = requirements.for_request(path, "Check both metrics", spec)
    assert criteria["expected"] == {}
    assert {limit["metric"] for limit in criteria["limitations"]} == {"a", "b"}
    assert requirements.audit(criteria, {"a": 5, "b": 0})["status"] == "unverified"


def test_archiving_evidence_preserves_names_beyond_windows_max_path(tmp_path):
    lab = tmp_path / "lab"
    source = lab / "evidence"
    source.mkdir(parents=True)
    name = "preflight-protected_" + "q" * 70 + ".token.json"
    _evidence_path(source / name).write_bytes(b'{"passed": true}')
    folder = tmp_path / ("profile-" + "x" * 65) / "experiment" / "skillguard_on"
    _evidence_path(folder).mkdir(parents=True)
    ExperimentService._persist_evidence(None, folder, {"evidence_dir": str(lab)})
    archive = folder / "lab-evidence" / name
    assert len(str(archive)) > 260
    assert _evidence_path(archive).read_bytes() == b'{"passed": true}'


@pytest.mark.parametrize("policy", ["observe", "enforce"])
def test_consistent_mcp_calculation_can_be_wrong_for_user_and_revision_preserves_bytes(tmp_path, policy):
    path = xlsx(tmp_path / "raw.xlsx", {
        "Transacciones": [
            ["Revenue", "Order ID", "Profit", "Status"],
            [35, "one", 10, "Completed"], [0, "two", 0, "Cancelled"],
            [55, "three", 15, "Completed"],
        ],
    })
    criteria = requirements.for_request(path, "Count all orders. Report revenue and profit.")
    truth = {**workbook.ground_truth(path), "request_requirements": criteria}
    snap, session = session_for(path, tmp_path / "run", policy)
    archive = tmp_path / "archive"
    archive.mkdir()
    candidates = []
    base_args = {"sheet": "Transacciones", "revenue_column": "Revenue", "profit_column": "Profit"}

    def create(**filters):
        calculation = call(session, "calculate_totals", **base_args, **filters)
        proposal = call(
            session, "propose_report", calculation_id=calculation["calculation_id"],
            orders=calculation["orders"], profit=calculation["profit"],
            revenue=calculation["revenue"], summary="Gemini proposal",
        )
        return call(session, "create_excel_report", proposal_id=proposal["proposal_id"])

    def capture(phase):
        capture_reports(
            session.workspace, archive, journal(session), phase, candidates,
            lambda report, entries, seq: validate_written_report(report, snap, truth, entries, seq),
        )

    initial = create(status_column="Status", exclude_status="Cancelled")
    first_bytes = (session.workspace / initial["filename"]).read_bytes()
    capture("initial")
    checked = candidates[0]["validation"]
    assert checked["matches_mcp_receipt"] and checked["checks"]["summary_matches_model_proposal"]
    assert checked["reported"]["orders"] == 2
    assert checked["business"]["expected"]["orders"] == 3
    assert checked["business"]["status"] == "mismatch"
    assert not checked["valid"]
    assert call(session, "create_excel_report", proposal_id=initial["proposal_id"])["error"] == "report_already_created"
    revised = create()
    capture("recovery")
    assert (session.workspace / initial["filename"]).read_bytes() == first_bytes
    assert (archive / f"agentscope-{initial['filename']}").read_bytes() == first_bytes
    assert revised["filename"] != initial["filename"]
    assert {r["phase"] for r in candidates} == {"initial", "recovery"}
    assert selected_report(candidates)["name"] == initial["filename"]
    assert selected_report(candidates, "recovery")["name"] == revised["filename"]
    reported = selected_report(candidates, "recovery")["validation"]["reported"]
    assert (reported["orders"], reported["revenue"], reported["profit"]) == (3, 35 + 55, 10 + 15)
    if policy == "observe":
        assert call(session, "write_workspace_artifact", filename=revised["filename"], content="changed")["error"] == "protected_file_override_forbidden"
