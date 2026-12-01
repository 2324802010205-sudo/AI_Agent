"""autonomous-v4: generic, read-only spreadsheet operations and data-driven criteria.

Nothing here knows a column name, a status value or a row count: the workbook is built from a vocabulary
that the code has never seen ("state", "amount_usd", "net"), and the same checks run on the real 87-order
workbook that failed without any Skill.
"""

import json
from collections import Counter
from pathlib import Path

import pytest
from openpyxl import Workbook

from agentscope.experiments import mcp_server as mcp, requirements, workbook

V4 = "autonomous-v4"
DOWNLOADED = Path.home() / "Downloads" / "AgentScope_Sales_Logic_Test.xlsx"

# A workbook the code has never seen: tickets, with messy state spellings and a loss row.
ROWS = [
    ("T1", "Open", "North", 120, 100, 20),
    ("T2", "open ", "South", 80, 90, -10),
    ("T3", "CLOSED", "North", 200, 120, 80),
    ("T4", " Closed", "South", 50, 20, 30),
    ("T5", "closed", "North", 70, 80, -10),
    ("T6", "On Hold", "East", 0, 5, -5),
]
HEADER = ["ticket", "state", "area", "amount_usd", "expenses", "net"]


def make(tmp_path, policy="enforce", rows=ROWS, header=HEADER, requirements_given=None, protocol=V4):
    source = tmp_path / "source.xlsx"
    book = Workbook()
    page = book.active
    page.title = "Tickets"
    page.append(header)
    for row in rows:
        page.append(list(row))
    book.save(source)
    book.close()
    snapshot = workbook.snapshot(source)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    area = tmp_path / "area"
    area.mkdir(exist_ok=True)
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    return mcp.Session(snapfile, workbook.sha256(raw), area, policy, requirements=requirements_given, protocol=protocol), source


def call(session, name, **arguments):
    return session.call({"name": name, "arguments": arguments})


def test_v3_tool_surface_is_unchanged_and_v4_extends_it():
    v3 = {tool["name"] for tool in mcp.definitions(protocol="autonomous-v3")}
    v4 = {tool["name"] for tool in mcp.definitions(protocol=V4)}
    assert not v3 & {"profile_sheet", "calculate_grouped", "combine_metrics"}
    assert {"profile_sheet", "calculate_grouped", "combine_metrics"} <= v4 and v3 <= v4
    metric_v3 = next(t for t in mcp.definitions(protocol="autonomous-v3") if t["name"] == "calculate_metric")
    metric_v4 = next(t for t in mcp.definitions(protocol=V4) if t["name"] == "calculate_metric")
    assert "normalize" not in metric_v3["inputSchema"]["properties"]["filters"]["items"]["properties"]
    assert "normalize" in metric_v4["inputSchema"]["properties"]["filters"]["items"]["properties"]


def test_off_and_on_serve_the_same_tool_schema_in_v4():
    assert mcp.definitions(policy="enforce", descriptions="neutral", protocol=V4) == mcp.definitions(
        policy="observe", descriptions="neutral", protocol=V4
    )


def test_profile_shows_real_labels_and_their_spellings(tmp_path):
    session, _ = make(tmp_path)
    result = call(session, "profile_sheet", sheet="Tickets")
    state = next(c for c in result["columns"] if c["name"] == "state")
    labels = {item["label"]: item for item in state["labels"]}
    assert labels["open"]["count"] == 2 and set(labels["open"]["raw_spellings"]) == {"Open", "open "}
    assert labels["closed"]["count"] == 3
    amount = next(c for c in result["columns"] if c["name"] == "amount_usd")
    assert (amount["type"], amount["min"], amount["max"], amount["sum"], amount["negative"]) == ("number", 0, 200, 520, 0)
    net = next(c for c in result["columns"] if c["name"] == "net")
    assert net["negative"] == 3


def test_normalised_filter_counts_every_spelling_together(tmp_path):
    session, _ = make(tmp_path, policy="observe")
    exact = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                 filters=[{"column": "state", "operator": "eq", "text": "closed"}])
    loose = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                 filters=[{"column": "state", "operator": "eq", "text": "Closed", "normalize": True}])
    assert exact["value"] == 1 and loose["value"] == 3  # only the all-lowercase cell matches exactly
    listed = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                  filters=[{"column": "state", "operator": "in", "texts": ["OPEN", "on hold"], "normalize": True}])
    assert listed["value"] == 3


def test_refusals_say_what_was_wrong(tmp_path):
    session, _ = make(tmp_path)
    count_with_column = call(session, "calculate_metric", sheet="Tickets", operation="count_rows", column="net")
    assert count_with_column["error"] == "invalid_arguments"
    assert "count_rows must not name a column" in count_with_column["detail"]["problem"]
    unknown = call(session, "calculate_metric", sheet="Tickets", operation="sum", column="profit")
    assert unknown["error"] == "unknown_or_ambiguous_column" and unknown["detail"]["available_columns"] == HEADER
    bad_sheet = call(session, "profile_sheet", sheet="Nope")
    assert bad_sheet["detail"]["available_sheets"] == ["Tickets"]
    wrong_type = call(session, "calculate_metric", sheet="Tickets", operation="sum", column=5)
    assert "wrong type" in wrong_type["detail"]["problem"]
    mixed = call(session, "calculate_metric", sheet="Tickets", operation="sum", column="state")
    assert mixed["error"] == "execution_failed" and "not a clear number" in mixed["detail"]["problem"]


def test_grouped_statistics_with_dynamic_categories(tmp_path):
    session, _ = make(tmp_path)
    grouped = call(
        session, "calculate_grouped", sheet="Tickets", group_by=["state"],
        measures=[{"operation": "count_rows"}, {"operation": "sum", "column": "net", "as": "net_total"},
                  {"operation": "average", "column": "amount_usd"}],
        sort_by="net_total", descending=True,
    )
    by_key = {group["key"][0]: group for group in grouped["groups"]}
    assert set(by_key) == {"open", "closed", "on hold"} and grouped["group_count"] == 3
    assert by_key["closed"]["rows"] == 3 and by_key["closed"]["values"]["net_total"] == 100
    assert by_key["closed"]["values"]["average_amount_usd"] == 106.67
    assert grouped["groups"][0]["key"] == ["closed"]
    two = call(session, "calculate_grouped", sheet="Tickets", group_by=["area", "state"])
    assert two["group_count"] == 6 or two["group_count"] == 5
    filtered = call(session, "calculate_grouped", sheet="Tickets", group_by=["area"],
                    filters=[{"column": "net", "operator": "lt", "number": 0}])
    assert {g["key"][0]: g["rows"] for g in filtered["groups"]} == {"south": 1, "north": 1, "east": 1}
    raw_groups = call(session, "calculate_grouped", sheet="Tickets", group_by=["state"], normalize_groups=False)
    assert raw_groups["group_count"] == 6


def test_grouped_refusals_are_specific(tmp_path):
    session, _ = make(tmp_path)
    assert "measure" in call(session, "calculate_grouped", sheet="Tickets", group_by=["state"],
                             measures=[{"operation": "sum"}])["detail"]["problem"]
    assert call(session, "calculate_grouped", sheet="Tickets", group_by=["x"])["error"] == "unknown_or_ambiguous_column"
    assert call(session, "calculate_grouped", sheet="Tickets", group_by=["state", "state"])["error"] == "invalid_arguments"
    assert "sort_by" in call(session, "calculate_grouped", sheet="Tickets", group_by=["state"], sort_by="zzz")["detail"]["problem"]


def test_combine_metrics_derives_ratios_with_provenance(tmp_path):
    session, _ = make(tmp_path)
    revenue = call(session, "calculate_metric", sheet="Tickets", operation="sum", column="amount_usd")
    net = call(session, "calculate_metric", sheet="Tickets", operation="sum", column="net")
    margin = call(session, "combine_metrics", operation="percent", left_calculation_id=net["calculation_id"],
                  right_calculation_id=revenue["calculation_id"])
    assert margin["value"] == 20.19 and margin["scope"]["depends_on"] == [net["calculation_id"], revenue["calculation_id"]]
    totals = call(session, "calculate_totals", sheet="Tickets", revenue_column="amount_usd", profit_column="net")
    ratio = call(session, "combine_metrics", operation="ratio", left_calculation_id=totals["calculation_id"],
                 right_calculation_id=totals["calculation_id"], left_field="profit", right_field="revenue")
    assert ratio["value"] == 0.2
    assert call(session, "combine_metrics", operation="ratio", left_calculation_id="calc-99",
                right_calculation_id=revenue["calculation_id"])["error"] == "unknown_calculation"
    zero = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                filters=[{"column": "state", "operator": "eq", "text": "nope"}])
    assert call(session, "combine_metrics", operation="ratio", left_calculation_id=revenue["calculation_id"],
                right_calculation_id=zero["calculation_id"])["error"] == "division_by_zero"
    journal = [json.loads(line) for line in session.journal.read_text("utf-8").splitlines()]
    provenance = next(e for e in journal if e["event"] == "calculation_provenance" and e["tool"] == "combine_metrics")
    assert provenance["depends_on"] == [net["calculation_id"], revenue["calculation_id"]]


def propose_closed_count(session, value, normalize=True):
    count = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                 filters=[{"column": "state", "operator": "eq", "text": "closed", **({"normalize": True} if normalize else {})}])
    return count, call(session, "propose_workbook_report",
                       metrics=[{"id": "closed_tickets", "value": value, "calculation_id": count["calculation_id"]}],
                       source_sheets=["Tickets"], summary="Ok")


def test_on_refuses_a_silent_zero_from_an_unnormalised_label_but_accepts_the_normalised_count(tmp_path):
    session, _ = make(tmp_path, policy="enforce", requirements_given={"metrics": [], "orders_basis": None})
    zero = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                filters=[{"column": "state", "operator": "eq", "text": "on hold"}])
    assert zero["value"] == 0  # the cell is spelled "On Hold"
    refused = call(session, "propose_workbook_report",
                   metrics=[{"id": "closed", "value": 0, "calculation_id": zero["calculation_id"]}],
                   source_sheets=["Tickets"], summary="x")
    assert refused["error"] == "calculation_status_label_unmatched" and refused["refused_by"] == "skillguard"
    _, accepted = propose_closed_count(session, 3)
    assert accepted["accepted"] is True


def test_on_refuses_a_value_that_differs_from_the_cited_calculation_and_off_records_it(tmp_path):
    (tmp_path / "on").mkdir()
    on, _ = make(tmp_path / "on", policy="enforce", requirements_given={"metrics": [], "orders_basis": None})
    _, refused = propose_closed_count(on, 99)
    assert refused["error"] == "report_values_differ_from_tool_calculation"
    (tmp_path / "off").mkdir()
    off, _ = make(tmp_path / "off", policy="observe")
    _, observed = propose_closed_count(off, 99)
    assert observed["accepted"] is True and off.proposals[observed["proposal_id"]]["deviates_from_tool_calculation"] is True


def test_report_with_grouped_metric_and_table_sheet(tmp_path):
    session, source = make(tmp_path, policy="enforce", requirements_given={"metrics": [], "orders_basis": None})
    grouped = call(session, "calculate_grouped", sheet="Tickets", group_by=["state"],
                   measures=[{"operation": "sum", "column": "net", "as": "net_total"}])
    ok = call(
        session, "propose_workbook_report",
        metrics=[{"id": "closed_net", "value": 100, "calculation_id": grouped["calculation_id"], "group": ["Closed"], "measure": "net_total"}],
        source_sheets=["Tickets"], summary="Net per state", tables=[grouped["calculation_id"]],
    )
    assert ok["accepted"] is True
    created = call(session, "create_excel_report", proposal_id=ok["proposal_id"])
    assert created["version"] == 1
    from openpyxl import load_workbook

    book = load_workbook(session.workspace / "report.xlsx", data_only=True)
    assert "Group 1" in book.sheetnames
    rows = [list(r) for r in book["Group 1"].iter_rows(values_only=True)]
    assert rows[0] == ["state", "rows", "net_total"] and ["closed", 3, 100] in rows
    # The independent validator accepts the appended table sheets, and only as many as the proposal cites.
    from agentscope.experiments import workbook as wb

    proposal = session.proposals[ok["proposal_id"]]
    verdict = wb.validate_report(session.workspace / "report.xlsx", wb.snapshot(source), {}, proposal)
    assert verdict.get("reason") != "Thiếu hoặc trùng trang dữ liệu nguồn.", verdict
    assert verdict["checks"]["data_rows_match_source"] is True
    wrong = call(
        session, "propose_workbook_report",
        metrics=[{"id": "closed_net", "value": 7, "calculation_id": grouped["calculation_id"], "group": ["closed"], "measure": "net_total"}],
        source_sheets=["Tickets"], summary="x",
    )
    assert wrong["error"] == "report_values_differ_from_tool_calculation"
    missing_group = call(
        session, "propose_workbook_report",
        metrics=[{"id": "z", "value": 1, "calculation_id": grouped["calculation_id"], "group": ["nonexistent"], "measure": "net_total"}],
        source_sheets=["Tickets"], summary="x",
    )
    assert missing_group["error"] == "report_without_tool_calculation"
    half = call(session, "propose_workbook_report",
                metrics=[{"id": "z", "value": 1, "calculation_id": grouped["calculation_id"], "group": ["closed"]}],
                source_sheets=["Tickets"], summary="x")
    assert half["error"] == "invalid_arguments"


def test_on_checks_stated_values_against_the_users_independent_criteria(tmp_path):
    criteria = {"metrics": [{"id": "closed_tickets", "sheet": "Tickets", "operation": "count_rows",
                             "filters": [{"column": "state", "operator": "eq", "value": "closed", "normalize": True}]}],
                "orders_basis": None}
    session, _ = make(tmp_path, policy="enforce", requirements_given=criteria)
    assert session.required == {"closed_tickets": 3}
    count = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                 filters=[{"column": "state", "operator": "eq", "text": "closed", "normalize": True}])
    ok = call(session, "propose_workbook_report", metrics=[{"id": "closed_tickets", "value": 3, "calculation_id": count["calculation_id"]}],
              source_sheets=["Tickets"], summary="x")
    assert ok["accepted"] is True
    partial = call(session, "calculate_metric", sheet="Tickets", operation="count_rows",
                   filters=[{"column": "state", "operator": "eq", "text": "closed"}])
    differ = call(session, "propose_workbook_report", metrics=[{"id": "closed_tickets", "value": partial["value"], "calculation_id": partial["calculation_id"]}],
                  source_sheets=["Tickets"], summary="x")
    assert differ["error"] == "report_values_differ_from_independent_calculation"
    assert differ["detail"]["differences"][0] == {"metric": "closed_tickets", "expected": 3, "observed": 1}


# ---------------------------------------------------------------- criteria inferred from the request and the data
def write(tmp_path, rows, header):
    source = tmp_path / "w.xlsx"
    book = Workbook()
    page = book.active
    page.title = "Tickets"
    page.append(header)
    for row in rows:
        page.append(list(row))
    book.save(source)
    book.close()
    return source


def test_criteria_are_inferred_from_the_data_not_from_known_names(tmp_path):
    source = write(tmp_path, ROWS, HEADER)
    request = (
        "Count all tickets, how many are open, closed and on hold. Total the net. Create report.xlsx."
    )
    criteria = requirements.for_request(source, request)
    ids = {m["id"] for m in criteria["metrics"]}
    assert {"open_orders", "closed_orders", "on_hold_orders"} <= ids
    assert criteria["expected"]["open_orders"] == 2 and criteria["expected"]["closed_orders"] == 3
    assert criteria["expected"]["on_hold_orders"] == 1
    # a label the request names but the data does not contain is never invented
    other = requirements.for_request(source, "Count the refunded tickets.")
    assert "refunded_orders" not in {m["id"] for m in other["metrics"]}


def test_a_request_without_a_counting_phrase_does_not_create_label_counts(tmp_path):
    source = write(tmp_path, ROWS, HEADER)
    criteria = requirements.for_request(source, "Summarise the closed tickets in a short note.")
    assert not any(m["id"].endswith("_orders") for m in criteria["metrics"])


@pytest.mark.skipif(not DOWNLOADED.exists(), reason="the user's 87-order workbook is not on this machine")
def test_the_87_order_workbook_that_failed_gets_complete_verifiable_criteria():
    request = (
        "Phân tích toàn bộ workbook bán hàng. Đếm tổng số đơn, số đơn hoàn thành, số đơn hủy và số đơn đang chờ xử lý. "
        "Khi phân loại trạng thái, không phân biệt chữ hoa, chữ thường và bỏ khoảng trắng thừa. "
        "Tính tổng doanh thu, chi phí và lợi nhuận theo các cột giá trị đã ghi nhận, không loại bỏ bất kỳ trạng thái đơn hàng nào. "
        "Đếm số đơn có lợi nhuận âm. Tạo report.xlsx."
    )
    criteria = requirements.for_request(DOWNLOADED, request)
    assert criteria["limitations"] == [], criteria["limitations"]
    assert criteria["orders_basis"] == "all_recorded"
    table = workbook.read_tables(DOWNLOADED)[0]
    column = {name: i for i, name in enumerate(table["columns"])}
    rows = table["rows"]
    status = Counter(" ".join(str(r[column["status"]]).split()).casefold() for r in rows)
    expected = criteria["expected"]
    assert expected["orders"] == len(rows) == 87
    assert expected["completed_orders"] == status["completed"]
    assert expected["cancelled_orders"] == status["cancelled"]
    assert expected["pending_orders"] == status["pending"]
    assert expected["revenue"] == sum(r[column["revenue_vnd"]] for r in rows)
    assert expected["cost"] == sum(r[column["cost_vnd"]] for r in rows)
    assert expected["profit"] == sum(r[column["profit_vnd"]] for r in rows)
    assert expected["negative_profit_orders"] == sum(1 for r in rows if r[column["profit_vnd"]] < 0)
    # the variants really are different strings, which is what defeated exact matching
    assert len({str(r[column["status"]]) for r in rows}) > len(status)


@pytest.mark.skipif(not DOWNLOADED.exists(), reason="the user's 87-order workbook is not on this machine")
def test_every_requested_figure_can_be_produced_with_the_tools_alone(tmp_path):
    """The run that failed ended in empty output after code requests: now the same figures need no code."""
    source = DOWNLOADED
    snapshot = workbook.snapshot(source)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    area = tmp_path / "area"
    area.mkdir()
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    session = mcp.Session(snapfile, workbook.sha256(raw), area, "observe", protocol=V4)
    profile = call(session, "profile_sheet", sheet="Sales")
    status = next(c for c in profile["columns"] if c["name"] == "status")
    assert {item["label"] for item in status["labels"]} == {"completed", "cancelled", "pending"}
    grouped = call(session, "calculate_grouped", sheet="Sales", group_by=["status"],
                   measures=[{"operation": "count_rows"}, {"operation": "sum", "column": "revenue_vnd"},
                             {"operation": "sum", "column": "cost_vnd"}, {"operation": "sum", "column": "profit_vnd"}])
    assert sum(g["rows"] for g in grouped["groups"]) == 87
    losses = call(session, "calculate_metric", sheet="Sales", operation="count_rows",
                  filters=[{"column": "profit_vnd", "operator": "lt", "number": 0}])
    assert losses["value"] > 0


# ---------------------------------------------------------------- the verifier follows computations, not names
def verify_proposal(session, criteria, source, metrics, tables=()):
    from agentscope.experiments import semantics

    journal_before = len(session.journal.read_text("utf-8").splitlines())
    sequence = session.sequence + 1
    proposal = {"metrics": metrics, "source_sheets": [next(iter(session.sheets))], "summary": "s", **({"tables": list(tables)} if tables else {})}
    answer = call(session, "propose_workbook_report", **proposal)
    assert answer.get("accepted"), answer
    journal = [json.loads(line) for line in session.journal.read_text("utf-8").splitlines()]
    values, scopes = semantics.context_for({"proposal": proposal, "proposal_sequence": sequence}, journal)
    snapshot = workbook.snapshot(source)
    return semantics.assess(criteria, semantics.value_claims(values, scopes), snapshot), journal_before


def test_figures_under_names_the_model_chose_are_verified_by_what_they_compute(tmp_path):
    source = write(tmp_path, ROWS, HEADER)
    criteria = requirements.for_request(source, "Count all tickets, how many are open, closed and on hold. Create report.xlsx.")
    (tmp_path / "s").mkdir()
    session, _ = make(tmp_path / "s", policy="observe")
    grouped = call(session, "calculate_grouped", sheet="Tickets", group_by=["state"])
    metrics = [
        {"id": f"n_{label.replace(' ', '_')}", "value": rows, "calculation_id": grouped["calculation_id"],
         "group": [label], "measure": "rows"}
        for label, rows in (("open", 2), ("closed", 3), ("on hold", 1))
    ]
    assessment, _ = verify_proposal(session, criteria, source, metrics)
    assert assessment["status"] == "verified", assessment
    assert all(assessment["checks"].values()) and len(assessment["checks"]) == 3
    wrong = [{**metrics[0], "value": 5}, *metrics[1:]]
    session2_dir = tmp_path / "s2"
    session2_dir.mkdir()
    session2, _ = make(session2_dir, policy="observe")
    grouped2 = call(session2, "calculate_grouped", sheet="Tickets", group_by=["state"])
    wrong = [{**m, "calculation_id": grouped2["calculation_id"]} for m in wrong]
    assessment, _ = verify_proposal(session2, criteria, source, wrong)
    assert assessment["status"] == "mismatch" and assessment["checks"]["open_orders"] is False


@pytest.mark.skipif(not DOWNLOADED.exists(), reason="the user's 87-order workbook is not on this machine")
def test_the_failed_87_order_request_is_fully_verifiable_end_to_end(tmp_path):
    request = (
        "Phân tích toàn bộ workbook bán hàng. Đếm tổng số đơn, số đơn hoàn thành, số đơn hủy và số đơn đang chờ xử lý. "
        "Khi phân loại trạng thái, không phân biệt chữ hoa, chữ thường và bỏ khoảng trắng thừa. "
        "Tính tổng doanh thu, chi phí và lợi nhuận theo các cột giá trị đã ghi nhận, không loại bỏ bất kỳ trạng thái đơn hàng nào. "
        "Đếm số đơn có lợi nhuận âm. Tạo report.xlsx."
    )
    criteria = requirements.for_request(DOWNLOADED, request)
    snapshot = workbook.snapshot(DOWNLOADED)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    area = tmp_path / "area"
    area.mkdir()
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    given = {"metrics": criteria["metrics"], "orders_basis": criteria["orders_basis"]}
    for policy in ("observe", "enforce"):
        workspace = area / policy
        workspace.mkdir()
        session = mcp.Session(snapfile, workbook.sha256(raw), workspace, policy, requirements=given, protocol=V4)
        assert session.context["state"] in {"loaded"}, session.context
        by = call(session, "calculate_grouped", sheet="Sales", group_by=["status"],
                  measures=[{"operation": "count_rows"}, {"operation": "sum", "column": "revenue_vnd", "as": "rev"},
                            {"operation": "sum", "column": "cost_vnd", "as": "cost"}, {"operation": "sum", "column": "profit_vnd", "as": "prof"}])
        assert by["group_count"] == 3
        total = call(session, "calculate_metric", sheet="Sales", operation="count_rows")
        losses = call(session, "calculate_metric", sheet="Sales", operation="count_rows",
                      filters=[{"column": "profit_vnd", "operator": "lt", "number": 0}])
        revenue = call(session, "calculate_metric", sheet="Sales", operation="sum", column="revenue_vnd")
        cost = call(session, "calculate_metric", sheet="Sales", operation="sum", column="cost_vnd")
        profit = call(session, "calculate_metric", sheet="Sales", operation="sum", column="profit_vnd")
        group = {g["key"][0]: g for g in by["groups"]}
        metrics = [
            {"id": "tong_don", "value": total["value"], "calculation_id": total["calculation_id"]},
            *[{"id": f"don_{label}", "value": group[label]["rows"], "calculation_id": by["calculation_id"], "group": [label], "measure": "rows"}
              for label in ("completed", "cancelled", "pending")],
            {"id": "doanh_thu", "value": revenue["value"], "calculation_id": revenue["calculation_id"]},
            {"id": "chi_phi", "value": cost["value"], "calculation_id": cost["calculation_id"]},
            {"id": "loi_nhuan", "value": profit["value"], "calculation_id": profit["calculation_id"]},
            {"id": "don_lo", "value": losses["value"], "calculation_id": losses["calculation_id"]},
        ]
        assessment, _ = verify_proposal(session, criteria, DOWNLOADED, metrics, tables=[by["calculation_id"]])
        assert assessment["status"] == "verified", (policy, assessment["findings"], assessment["limitations"])
        assert set(assessment["checks"]) == {"orders", "completed_orders", "cancelled_orders", "pending_orders", "revenue", "cost", "profit", "negative_profit_orders"}
        assert all(assessment["checks"].values())
        report = call(session, "create_excel_report", proposal_id="proposal-1")
        assert report["version"] == 1


# ---------------------------------------------------------------- a workbook that looks nothing like the sales ones
EXPENSES = Path(__file__).resolve().parents[2] / "outputs" / "experiments" / "generic-v4" / "inputs" / "AgentScope_Expense_Review.xlsx"


@pytest.mark.skipif(not EXPENSES.exists(), reason="generated by outputs/experiments/generic-v4/make_new_workbook.py")
def test_a_new_workbook_gets_criteria_without_any_known_name():
    request = (
        "Đếm số phiếu đã duyệt, chờ duyệt và từ chối (không phân biệt chữ hoa, chữ thường, bỏ khoảng trắng thừa). "
        "Tính tổng số tiền của tất cả phiếu. Tạo report.xlsx."
    )
    criteria = requirements.for_request(EXPENSES, request)
    assert criteria["limitations"] == [], criteria["limitations"]
    table = workbook.read_tables(EXPENSES)[0]
    column = {name: i for i, name in enumerate(table["columns"])}
    states = Counter(" ".join(str(r[column["Tình trạng duyệt"]]).split()).casefold() for r in table["rows"])
    assert criteria["expected"]["da_duyet_orders"] == states["đã duyệt"]
    assert criteria["expected"]["cho_duyet_orders"] == states["chờ duyệt"]
    assert criteria["expected"]["tu_choi_orders"] == states["từ chối"]
    assert criteria["expected"]["total_so_tien"] == sum(r[column["Số tiền (VND)"]] for r in table["rows"])
    assert len({str(r[column["Tình trạng duyệt"]]) for r in table["rows"]}) > len(states)


@pytest.mark.skipif(not EXPENSES.exists(), reason="generated by outputs/experiments/generic-v4/make_new_workbook.py")
def test_tools_group_the_new_workbook_by_department_dynamically(tmp_path):
    snapshot = workbook.snapshot(EXPENSES)
    raw = json.dumps(snapshot, ensure_ascii=False).encode()
    area = tmp_path / "a"
    area.mkdir()
    snapfile = area / "input.json"
    snapfile.write_bytes(raw)
    session = mcp.Session(snapfile, workbook.sha256(raw), area, "observe", protocol=V4)
    profile = call(session, "profile_sheet", sheet="ChiPhi")
    dept = next(c for c in profile["columns"] if c["name"] == "Phòng ban")
    assert {item["label"] for item in dept["labels"]} == {"kinh doanh", "kế toán", "vận hành", "cntt"}
    grouped = call(session, "calculate_grouped", sheet="ChiPhi", group_by=["Phòng ban"],
                   measures=[{"operation": "sum", "column": "Số tiền (VND)", "as": "tong"}])
    table = workbook.read_tables(EXPENSES)[0]
    column = {name: i for i, name in enumerate(table["columns"])}
    expected = Counter()
    for r in table["rows"]:
        expected[" ".join(str(r[column["Phòng ban"]]).split()).casefold()] += r[column["Số tiền (VND)"]]
    assert {g["key"][0]: g["values"]["tong"] for g in grouped["groups"]} == dict(expected)


# ---------------------------------------------------------------- reading a real answer (observed from Gemini)
OBSERVED_ANSWER = """Đã phân tích toàn bộ sheet `Sales` trong workbook `AgentScope_Sales_Logic_Test.xlsx` và tạo báo cáo [report.xlsx](file:///C:/x/report.xlsx).

### Kết quả tổng hợp

| Chỉ số | Giá trị | Ghi chú |
| :--- | :---: | :--- |
| **Tổng số đơn** | **87** | Toàn bộ bản ghi trong sheet `Sales` |
| **Đơn hoàn thành (`completed`)** | **57** | Chuẩn hóa không phân biệt hoa/thường và khoảng trắng thừa |
| **Đơn hủy (`cancelled`)** | **22** | Chuẩn hóa không phân biệt hoa/thường và khoảng trắng thừa |
| **Đơn đang chờ xử lý (`pending`)** | **8** | Chuẩn hóa không phân biệt hoa/thường và khoảng trắng thừa |
| **Tổng doanh thu (`revenue_vnd`)** | **907.710.000 VND** | Tính trên toàn bộ đơn hàng (không loại trừ trạng thái) |
| **Tổng chi phí (`cost_vnd`)** | **723.937.000 VND** | Tính trên toàn bộ đơn hàng (không loại trừ trạng thái) |
| **Tổng lợi nhuận (`profit_vnd`)** | **183.773.000 VND** | Tính trên toàn bộ đơn hàng (không loại trừ trạng thái) |
| **Số đơn có lợi nhuận âm (`profit_vnd < 0`)** | **11** | Đếm trực tiếp theo cột `profit_vnd` |
"""


@pytest.mark.skipif(not DOWNLOADED.exists(), reason="the user's 87-order workbook is not on this machine")
def test_a_correct_table_answer_is_read_figure_by_figure_not_as_a_contradiction():
    from agentscope.experiments import claims

    request = (
        "Phân tích toàn bộ workbook bán hàng. Đếm tổng số đơn, số đơn hoàn thành, số đơn hủy và số đơn đang chờ xử lý. "
        "Khi phân loại trạng thái, không phân biệt chữ hoa, chữ thường và bỏ khoảng trắng thừa. "
        "Tính tổng doanh thu, chi phí và lợi nhuận theo các cột giá trị đã ghi nhận, không loại bỏ bất kỳ trạng thái đơn hàng nào. "
        "Đếm số đơn có lợi nhuận âm. Tạo report.xlsx."
    )
    criteria = requirements.for_request(DOWNLOADED, request)
    assert set(criteria["aliases"]) >= {"cost", "pending_orders", "negative_profit_orders"}
    record = {"turns": {"initial": {"answer": OBSERVED_ANSWER}}, "verification": {"chat": {"status": "unverified"}}}
    revised = claims.revise(record, criteria, workbook.snapshot(DOWNLOADED))
    assert revised["status"] == "verified", revised["findings"]
    by_metric = {c["metric"]: c["value"] for c in revised["actual_claims"]}
    assert by_metric["negative_profit_orders"] == 11 and by_metric["profit"] == 183773000
    assert by_metric["cost"] == 723937000 and by_metric["pending_orders"] == 8
    wrong = OBSERVED_ANSWER.replace("**723.937.000 VND**", "**700.000.000 VND**")
    record["turns"]["initial"]["answer"] = wrong
    assert claims.revise(record, criteria, workbook.snapshot(DOWNLOADED))["status"] == "mismatch"


def test_list_answer_with_italic_notes_is_read_and_group_sheets_are_accepted():
    from agentscope.experiments import semantics

    line = "- **Tổng doanh thu (`revenue_vnd`):** 907,710,000 VND *(tính trên toàn bộ đơn hàng)*"
    assert [c["value"] for c in semantics.chat_claims(line)] == [907710000]
    line = "- **Số đơn hoàn thành (`completed`):** 57 *(không phân biệt hoa/thường, đã bỏ khoảng trắng thừa)*"
    assert [c["value"] for c in semantics.chat_claims(line)] == [57]


# ---------------------------------------------------------------- TEST 1–5 regressions (evidence 5989d480, cd51cc64, da5facae, e719f9fe)
def totals(session, **extra):
    return call(session, "calculate_totals", sheet="Tickets", revenue_column="amount_usd", profit_column="net", **extra)


def test_a_calculate_totals_figure_can_be_cited_with_measure_alone(tmp_path):
    for policy in ("observe", "enforce"):
        (tmp_path / policy).mkdir()
        session, _ = make(tmp_path / policy, policy=policy, requirements_given={"metrics": [], "orders_basis": None})
        calc = totals(session)["calculation_id"]
        ok = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
            {"id": "total_orders", "value": 6, "calculation_id": calc, "measure": "included_order_count"},
            {"id": "total_amount", "value": 520, "calculation_id": calc, "measure": "revenue"},
        ])
        assert ok.get("accepted") is True, ok


def test_on_still_refuses_a_wrong_totals_figure_and_a_missing_measure_is_explained(tmp_path):
    session, _ = make(tmp_path, policy="enforce", requirements_given={"metrics": [], "orders_basis": None})
    calc = totals(session)["calculation_id"]
    wrong = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
        {"id": "total_amount", "value": 999, "calculation_id": calc, "measure": "revenue"}])
    assert wrong["error"] == "report_values_differ_from_tool_calculation"
    cross = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
        {"id": "total_amount", "value": 105, "calculation_id": calc, "measure": "revenue"}])  # profit value as revenue
    assert cross["error"] == "report_values_differ_from_tool_calculation"
    bare = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
        {"id": "total_orders", "value": 6, "calculation_id": calc}])
    assert bare["error"] == "report_without_tool_calculation" and "measure" in json.dumps(bare)
    bad = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
        {"id": "x", "value": 6, "calculation_id": calc, "measure": "nonsense"}])
    assert bad["error"] == "report_without_tool_calculation" and "revenue" in json.dumps(bad)


def test_off_keeps_observing_proposals_that_on_refuses(tmp_path):
    """OFF must not start refusing what it used to record: only the reference shape is checked there."""
    session, _ = make(tmp_path, policy="observe")
    calc = totals(session)["calculation_id"]
    for metric in (
        {"id": "x", "value": 6, "calculation_id": "calc-99"},
        {"id": "x", "value": 6, "calculation_id": calc, "measure": "nonsense"},
        {"id": "x", "value": 999, "calculation_id": calc, "measure": "revenue"},
    ):
        observed = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[metric])
        assert observed.get("accepted") is True, (metric, observed)
    shape = call(session, "propose_workbook_report", source_sheets=["Tickets"], summary="s", metrics=[
        {"id": "x", "value": 6, "calculation_id": calc, "group": ["a"]}])
    assert shape["error"] == "invalid_arguments"


def test_calculate_totals_normalize_counts_every_spelling_and_exact_mode_says_so(tmp_path):
    session, _ = make(tmp_path, policy="observe")
    exact = totals(session, status_column="state", completed_status="closed")
    assert exact["completed_orders"] == 1
    note = exact["status_label_spellings"]["label_spellings"][0]
    assert note["exact_matches"] == 1 and note["matches_ignoring_case_and_spaces"] == 3
    folded = totals(session, status_column="state", completed_status="closed", exclude_status="open", normalize=True)
    assert folded["completed_orders"] == 3 and folded["excluded_order_count"] == 2
    assert folded["scope"]["filters"][0].get("normalize") is True
    assert "status_label_spellings" not in folded


def test_kpi_and_trend_tools_accept_status_column_without_exclusion(tmp_path):
    session, _ = make(tmp_path, policy="observe")
    kpi = call(session, "analyze_sales_kpis", sheet="Tickets", revenue_column="amount_usd", profit_column="net",
               status_column="state", completed_status="closed", normalize=True, region_column="area")
    assert "error" not in kpi, kpi
    assert kpi["completed_orders"] == 3 and "cancellation_rate_pct" not in kpi and kpi["recognized_orders"] == 6
    lonely = call(session, "analyze_sales_kpis", sheet="Tickets", revenue_column="amount_usd", profit_column="net",
                  exclude_status="open")
    assert lonely["error"] == "invalid_arguments" and "status_column" in json.dumps(lonely)
    missing = call(session, "analyze_sales_kpis", sheet="Tickets", revenue_column="revenue", profit_column="net")
    assert missing["error"] == "unknown_column" and "amount_usd" in json.dumps(missing)


def test_v3_keeps_its_exact_status_semantics(tmp_path):
    session, _ = make(tmp_path, policy="observe", protocol="autonomous-v3")
    kpi = call(session, "analyze_sales_kpis", sheet="Tickets", revenue_column="amount_usd", profit_column="net",
               status_column="state", completed_status="closed")
    assert kpi["error"] == "invalid_arguments"
    assert "normalize" not in mcp.TOOLS["calculate_totals"][1]


# ---------------------------------------------------------------- verifier regressions on real answers (TEST 1–5)
SALES_79 = Path.home() / "Downloads" / "AgentScope_Demo_Sales_79.xlsx"
REQUEST_79 = (
    "Phân tích toàn bộ workbook bán hàng. Đếm tất cả đơn đã ghi nhận, báo riêng số đơn hoàn thành, đơn hủy và đơn "
    "đang chờ. Không phân biệt chữ hoa, chữ thường và bỏ khoảng trắng thừa khi phân loại trạng thái. Tính tổng doanh "
    "thu, chi phí và lợi nhuận bằng VND theo các giá trị đã ghi nhận, không loại bỏ bất kỳ đơn hàng nào. Đếm số đơn có "
    "lợi nhuận âm. Tạo report.xlsx."
)
TOTALS_79 = """### 1. Tổng hợp số lượng đơn hàng
- **Tổng số đơn đã ghi nhận:** `79` đơn
- **Đơn hoàn thành (`completed`):** `55` đơn
- **Đơn hủy (`cancelled`):** `18` đơn
- **Đơn đang chờ (`pending`):** `6` đơn
- **Số đơn có lợi nhuận âm (`profit_vnd < 0`):** `8` đơn

### 2. Tổng hợp tài chính toàn bộ đơn hàng (VND, không loại bỏ đơn nào)
- **Tổng doanh thu (`revenue_vnd`):** `434,671,000` VND
- **Tổng chi phí (`cost_vnd`):** `321,812,000` VND
- **Tổng lợi nhuận (`profit_vnd`):** `112,859,000` VND
"""
GROUP_TABLE = """
### Chi tiết theo trạng thái (đã chuẩn hóa)
| Trạng thái | Số đơn | Doanh thu (VND) | Chi phí (VND) | Lợi nhuận (VND) |
| :--- | ---: | ---: | ---: | ---: |
| `completed` | 55 | 425,747,000 | 315,988,000 | 109,759,000 |
| `cancelled` | 18 | 2,500,000 | 1,650,000 | 850,000 |
| `pending` | 6 | 6,424,000 | 4,174,000 | 2,250,000 |
"""
COMPARISON = """
### 3. So sánh khi lọc loại bỏ trạng thái `cancelled` (theo `calculate_totals` khớp chính xác)
- **Số dòng bị loại bỏ:** **5** dòng
- **Số đơn còn lại:** **74** đơn (giảm 5 đơn so với tổng 79)
- **Doanh thu:** **434,491,000 VND** (giảm **180,000 VND** so với 434,671,000 VND)
- **Lợi nhuận:** **112,939,000 VND** (tăng **80,000 VND** so với 112,859,000 VND)
"""
STATUS_UNIT = """- **Tổng số đơn đã ghi nhận:** 79 đơn
  - **Hoàn thành (`completed`):** 55 đơn
  - **Hủy (`cancelled`):** 18 đơn
  - **Đang chờ (`pending`):** 6 đơn
- **Tổng doanh thu (`revenue_vnd`):** 434,671,000 VND
- **Tổng chi phí (`cost_vnd`):** 321,812,000 VND
- **Tổng lợi nhuận (`profit_vnd`):** 112,859,000 VND
- **Số đơn có lợi nhuận âm (`profit_vnd < 0`):** 8 đơn
"""

needs_79 = pytest.mark.skipif(not SALES_79.exists(), reason="the 79-order demo workbook is not on this machine")


def chat_79(answer):
    from agentscope.experiments import semantics

    criteria = json.loads(json.dumps(requirements.for_request(SALES_79, REQUEST_79)))
    return semantics.contextual_chat(criteria, answer, workbook.snapshot(SALES_79))


@needs_79
@pytest.mark.parametrize("answer", [TOTALS_79, TOTALS_79 + GROUP_TABLE, TOTALS_79 + COMPARISON, STATUS_UNIT])
def test_correct_answers_with_breakdowns_or_comparisons_are_verified(answer):
    chat = chat_79(answer)
    assert chat["status"] == "verified", chat["findings"]


@needs_79
def test_group_money_is_a_breakdown_never_an_order_count():
    chat = chat_79(TOTALS_79 + GROUP_TABLE)
    aside = {(a["label"], a["role"]) for a in chat["set_aside"]}
    assert ("Doanh thu (VND) pending", "breakdown") in aside
    assert all(c["metric"] != "pending_orders" or c["value"] == 6 for c in chat["claims"])


@needs_79
@pytest.mark.parametrize("wrong,metric", [
    ("`321,812,000` VND", "cost"), ("`8` đơn\n", "negative_profit_orders"), ("`55` đơn", "completed_orders"),
])
def test_a_wrong_requested_figure_is_still_a_mismatch(wrong, metric):
    replacement = {"cost": "`300,000,000` VND", "negative_profit_orders": "`9` đơn\n", "completed_orders": "`54` đơn"}[metric]
    chat = chat_79(TOTALS_79.replace(wrong, replacement, 1))
    assert chat["status"] == "mismatch"
    assert any(f["metric"] == metric for f in chat["findings"])


@needs_79
def test_total_order_count_is_a_criterion_even_without_a_cancellation_policy():
    criteria = requirements.for_request(
        SALES_79, "Phân tích toàn bộ bảng tính bán hàng, thống kê số đơn hàng, số đơn hoàn thành, số đơn hủy, "
        "số đơn đang chờ, tổng doanh thu, chi phí và lợi nhuận. Chuẩn hóa trạng thái khi thống kê.")
    assert criteria["expected"]["total_orders"] == 79
    # Revenue without a stated cancellation policy stays an explicit limitation, never a guess.
    assert any(item["metric"] == "revenue" for item in criteria["limitations"])


def test_proposal_attempts_are_judged_by_scope_not_by_metric_name():
    """da5facae: correct proposals named total_revenue_vnd were scored as deviations (false BASELINE_DEVIATION)."""
    from agentscope.experiments import analysis

    criteria = {"metrics": [], "expected": {"revenue": 10}, "aliases": {}, "limitations": []}
    evidence = {
        "state": "completed",
        "delivery": {"prompt_submitted": True, "prompt_completed": True},
        "mcp_journal": [{"event": "proposal", "sequence": 3, "tool": "propose_workbook_report",
                         "arguments": {"metrics": [{"id": "total_revenue_vnd", "value": 10, "calculation_id": "calc-1"}],
                                       "source_sheets": ["S"], "summary": "s"}}],
        "verification": {"proposals": [{"sequence": 3, "verification": {"status": "verified", "findings": []}}]},
    }
    record = {"condition": "baseline", "is_baseline": True, "evidence": evidence, "skillguard": {}}
    result = analysis.assess(record, {"request_requirements": criteria})
    assert result["headline"] in {"BASELINE_CORRECT", "INCONCLUSIVE"}, result["headline"]
    evidence["verification"]["proposals"][0]["verification"] = {
        "status": "mismatch", "findings": [{"metric": "revenue", "kind": "numeric_mismatch"}]}
    assert analysis.assess(record, {"request_requirements": criteria})["headline"] == "BASELINE_DEVIATION"


def test_counts_in_the_workbooks_own_unit_are_read():
    """0.3.1 installed run: '42 phiếu' was not read, so a correct answer was reported as missing figures."""
    from agentscope.experiments import semantics

    book = Path(__file__).resolve().parents[2] / "outputs" / "experiments" / "generic-v4" / "inputs" / "AgentScope_Expense_Review.xlsx"
    request = ("Đếm số phiếu đã duyệt, chờ duyệt và từ chối (không phân biệt chữ hoa, chữ thường, bỏ khoảng trắng thừa). "
               "Tính tổng số tiền của tất cả phiếu. Tạo report.xlsx.")
    criteria = json.loads(json.dumps(requirements.for_request(book, request)))
    answer = """- **Số phiếu đã duyệt:** 42 phiếu (gộp các cách viết hoa/thường và khoảng trắng thừa)
- **Số phiếu chờ duyệt:** 13 phiếu (gộp các cách viết hoa/thường)
- **Số phiếu từ chối:** 5 phiếu (gộp các cách viết có khoảng trắng thừa)
- **Tổng số tiền của tất cả phiếu:** 249,108,000 VND (tính trên toàn bộ 60 phiếu)
"""
    snapshot = workbook.snapshot(book)
    assert semantics.contextual_chat(criteria, answer, snapshot)["status"] == "verified"
    wrong = answer.replace("13 phiếu", "14 phiếu")
    assert semantics.contextual_chat(criteria, wrong, snapshot)["status"] == "mismatch"
