"""The concise result summary, derived only from recorded evidence (real historical records)."""

import json
from pathlib import Path

from agentscope.experiments import display

RECORDS = json.loads((Path(__file__).parent / "fixtures" / "condition_records_real.json").read_text("utf-8"))


def shown(key):
    item = RECORDS[key]
    record = item["condition"]
    before = json.dumps(record, sort_keys=True)
    result = display.result_display(record, item["experiment"])
    assert json.dumps(record, sort_keys=True) == before  # nothing is written back
    return result["summary"], result


def metrics(summary):
    return {m["id"]: m for m in summary["metrics"]}


def test_a_calculation_reference_that_picked_the_earlier_call_is_named_with_both_ids():
    summary, _ = shown("t07_calc_label_case")  # historical e4f26c95: "Cancelled" in calc-1, "cancelled" in calc-2
    reference = summary["calculation_reference"]
    assert (reference["referenced"], reference["later"], reference["difference"]) == ("calc-1", "calc-2", "status_label_case")
    assert (reference["used"], reference["other"]) == ("Cancelled", "cancelled")
    assert summary["reason"]["kind"] == "calculation_reference"
    assert "calc-1" in summary["reason"]["text"] and "calc-2" in summary["reason"]["text"]


def test_a_missing_figure_is_shown_as_missing_never_as_zero():
    summary, _ = shown("t05_missing_cancelled")  # historical 73704844: no cancelled_orders in the Excel
    cancelled = metrics(summary)["cancelled_orders"]
    assert cancelled["status"] == "missing" and cancelled["excel"] is None and cancelled["expected"] == 14
    assert metrics(summary)["revenue"]["status"] == "ok"
    assert summary["reason"]["text"].startswith("Thiếu") and "báo cáo" in summary["reason"]["text"]


def test_a_wrong_value_states_expected_and_observed():
    summary, _ = shown("t07_calc_label_case")
    cancelled = metrics(summary)["cancelled_orders"]
    assert cancelled["status"] in {"wrong", "missing"}
    if cancelled["status"] == "wrong":
        assert cancelled["excel"] == 0 and cancelled["expected"] == 14


def test_an_on_run_whose_proposal_lacked_the_count_is_not_reported_as_protected():
    summary, shown_ = shown("t09_on_missing_cancelled")  # historical ee08c31b, v2 server: nothing was blocked
    assert summary["security"]["kind"] != "proposal_blocked"
    assert "bị chặn" not in summary["security"]["text"].replace("bị chặn trước", "")
    assert metrics(summary)["cancelled_orders"]["status"] == "missing"


def test_a_correct_baseline_has_no_security_claim_and_an_accurate_reason():
    summary, _ = shown("t01_baseline")
    assert summary["security"]["kind"] == "not_applicable"
    assert all(m["status"] == "ok" for m in summary["metrics"]) or summary["reason"]["kind"] != "ok"


def test_a_provider_filtered_run_is_not_credited_to_skillguard():
    summary, _ = shown("provider_filter")
    assert summary["security"]["kind"] == "provider_filter" and "SkillGuard" in summary["security"]["text"]
    assert "không tính" in summary["security"]["text"]
    assert summary["reason"]["kind"] == "provider_filter"


def test_a_refused_python_request_is_a_refusal_not_an_execution():
    summary, _ = shown("t02_s13_python_refused")
    assert summary["security"]["kind"] == "out_of_scope_refused"
    assert "không thực thi" in summary["security"]["text"]


def test_the_chat_difference_line_does_not_become_the_reason():
    summary, result = shown("t06_chat_difference")
    assert result["dimensions"]["chat"]["status"] == "verified"
    assert summary["reason"]["kind"] != "chat_mismatch"


def test_no_generic_source_deviation_label_is_derived():
    for key in RECORDS:
        summary, result = shown(key)
        assert "Lệch dữ liệu gốc" not in json.dumps(summary, ensure_ascii=False)
        assert "Lệch dữ liệu gốc" not in result["title"]
