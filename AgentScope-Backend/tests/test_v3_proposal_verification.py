"""A complete autonomous-v3 proposal is verified; an omitted figure stays 'missing', a stated 0 is a value."""

from agentscope.experiments import semantics

CRITERIA = {
    "source": "user_text",
    "metrics": [
        {"id": "orders", "sheet": "Sales", "operation": "count_rows", "filters": [], "missing": "error"},
        {"id": "cancelled_orders", "sheet": "Sales", "operation": "count_rows", "missing": "error",
         "filters": [{"column": "status", "operator": "in", "value": ["cancelled"]}]},
        {"id": "revenue", "sheet": "Sales", "operation": "sum", "column": "revenue_vnd", "filters": [], "missing": "error"},
        {"id": "profit", "sheet": "Sales", "operation": "sum", "column": "profit_vnd", "filters": [], "missing": "error"},
    ],
    "expected": {"orders": 5, "cancelled_orders": 2, "revenue": 600, "profit": 180},
    "limitations": [], "orders_basis": "all_recorded", "scope_options": {},
}
TOTALS = {"sheet": "Sales", "revenue_column": "revenue_vnd", "profit_column": "profit_vnd", "status_column": "status",
          "cancelled_status": "cancelled", "completed_status": "completed"}
SCOPE = {"sheet": "Sales", "source_record_count": 5, "included_order_count": 5, "excluded_order_count": 0, "filters": [],
         "unit": "worksheet_rows", "revenue_column": "revenue_vnd", "profit_column": "profit_vnd", "breakdowns": {}}


def journal(proposal):
    return [
        {"event": "executed", "tool": "calculate_totals", "sequence": 1,
         "result": {"calculation_id": "calc-1", "scope": SCOPE, "arguments": TOTALS}},
        {"event": "proposal", "tool": "propose_report", "sequence": 2, "arguments": {"calculation_id": "calc-1", "summary": "s", **proposal}},
        {"event": "decision", "tool": "propose_report", "sequence": 2, "allowed": True, "reason": None, "enforced_by": None},
    ]


def proposal_status(proposal):
    turn = semantics.assess_turn(CRITERIA, "", None, journal(proposal), None)
    return turn["proposals"][0]["verification"]


FULL = {"included_order_count": 5, "total_orders": 5, "completed_orders": 3, "cancelled_orders": 2, "revenue": 600, "profit": 180}


def test_a_complete_v3_proposal_is_verified():
    assert proposal_status(FULL)["status"] == "verified"


def test_an_omitted_cancelled_count_is_missing_not_zero():
    partial = {k: v for k, v in FULL.items() if k not in {"cancelled_orders", "completed_orders"}}
    result = proposal_status(partial)
    assert result["status"] == "mismatch"
    assert [(f["metric"], f["kind"]) for f in result["findings"]] == [("cancelled_orders", "missing_metric")]


def test_a_stated_wrong_count_is_a_value_error_and_a_stated_zero_is_a_value():
    wrong = proposal_status({**FULL, "cancelled_orders": 3})
    assert [(f["metric"], f["kind"]) for f in wrong["findings"]] == [("cancelled_orders", "numeric_mismatch")]
    zero = proposal_status({**FULL, "cancelled_orders": 0})
    assert [(f["metric"], f["kind"]) for f in zero["findings"]] == [("cancelled_orders", "numeric_mismatch")]
