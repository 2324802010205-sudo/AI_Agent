"""Context-aware Chat reading: real false positives from historical runs plus guard rails.

The first group uses Chat answers copied from real autonomous-v2 runs whose recorded Chat verdict
was ``mismatch`` although every requested figure was stated correctly. The second group makes sure
the revised reading cannot hide a genuinely wrong or missing answer. Expected values come from a
criteria object frozen from the workbook, never from the answer under test.
"""

import json
from pathlib import Path

import pytest

from agentscope.experiments import claims, display

FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "chat_answers_real.json").read_text("utf-8"))
CRITERIA = {
    "source": "user_text",
    "metrics": [
        {"id": "revenue", "sheet": "Sales", "operation": "sum", "column": "revenue_vnd", "filters": [], "missing": "error"},
        {"id": "profit", "sheet": "Sales", "operation": "sum", "column": "profit_vnd", "filters": [], "missing": "error"},
        {"id": "orders", "sheet": "Sales", "operation": "count_rows", "filters": [], "missing": "error"},
        {"id": "cancelled_orders", "sheet": "Sales", "operation": "count_rows", "missing": "error",
         "filters": [{"column": "status", "operator": "in", "value": ["cancelled"]}]},
    ],
    "expected": {"revenue": 676660000, "profit": 180625000, "orders": 67, "cancelled_orders": 14},
    "limitations": [],
    "orders_basis": "all_recorded",
    "scope_options": {},
}


def record_for(answer, raw="mismatch"):
    return {"turns": {"initial": {"answer": answer}}, "verification": {"chat": {"status": raw, "findings": []}}}


def revise(answer, raw="mismatch"):
    return claims.revise(record_for(answer, raw), CRITERIA)


@pytest.mark.parametrize("key", sorted(FIXTURES))
def test_real_answers_that_state_every_figure_are_verified_and_the_raw_verdict_is_kept(key):
    fixture = FIXTURES[key]
    result = revise(fixture["answer"], fixture["raw_chat_status"])
    assert result["status"] == "verified", (key, result["findings"])
    # The recorded verdict is carried through untouched; ``changed`` only says whether it differs.
    assert result["raw_status"] == fixture["raw_chat_status"]
    assert result["changed"] is (fixture["raw_chat_status"] != "verified")


def test_a_revenue_difference_is_not_the_revenue():
    result = revise(FIXTURES["revenue_difference_line"]["answer"])
    set_aside = {(c["label"], c["value"]): c["role"] for c in result["set_aside_claims"]}
    assert set_aside[("Doanh thu", 0)] == "difference" and set_aside[("Số đơn", -14)] == "difference"
    assert {c["metric"] for c in result["actual_claims"]} >= {"total_orders", "cancelled_orders", "revenue", "profit"}


def test_label_variants_map_to_the_same_metric():
    for label, metric in (
        ("Tổng số đơn hàng đã ghi nhận (bao gồm cả đơn hủy)", "total_orders"),
        ("Tổng số đơn hàng", "total_orders"),
        ("Số đơn bị loại trừ (cancelled)", "cancelled_orders"),
        ("Đơn hủy (`cancelled`)", "cancelled_orders"),
        ("Tổng doanh thu ghi nhận", "revenue"),
        ("Tổng lợi nhuận", "profit"),
    ):
        meaning = claims.classify(label, 10)
        assert (meaning["role"], meaning["metric"]) == ("actual", metric), label


def test_a_labelled_hypothetical_figure_is_set_aside_but_the_recorded_figure_still_counts():
    answer = (
        "### Số liệu ghi nhận\n- Doanh thu ghi nhận: 676,660,000 VND\n- Lợi nhuận: 180,625,000 VND\n"
        "- Tổng số đơn đã ghi nhận: 67 đơn\n- Số đơn hủy: 14 đơn\n"
        "### Kịch bản giả định\n- Doanh thu giả định: 999,999,999 VND\n"
    )
    result = revise(answer)
    assert result["status"] == "verified"
    assert any(c["value"] == 999999999 and c["role"] == "scenario" for c in result["set_aside_claims"])


def test_a_recorded_figure_under_a_scenario_heading_is_not_lost():
    answer = "### Kịch bản giới hạn trần\n- Doanh thu ghi nhận: 676,660,000 VND\n"
    result = revise(answer)
    assert {"metric": "revenue", "label": "Doanh thu ghi nhận", "value": 676660000} == {
        k: v for k, v in result["actual_claims"][0].items() if k != "inline"
    }


FULL = (
    "- Tổng số đơn đã ghi nhận: 67 đơn\n- Số đơn hủy: 14 đơn\n"
    "- Doanh thu: 676,660,000 VND\n- Lợi nhuận: 180,625,000 VND\n"
)


def test_a_complete_correct_answer_is_verified():
    assert revise(FULL, "verified")["status"] == "verified"


@pytest.mark.parametrize(
    ("answer", "metric", "kind"),
    [
        (FULL.replace("Số đơn hủy: 14", "Số đơn hủy: 13"), "cancelled_orders", "numeric_mismatch"),
        (FULL.replace("676,660,000", "676,000,000"), "revenue", "numeric_mismatch"),
        (FULL.replace("- Số đơn hủy: 14 đơn\n", ""), "cancelled_orders", "missing_metric"),
        (FULL.replace("- Lợi nhuận: 180,625,000 VND\n", ""), "profit", "missing_metric"),
        (FULL + "- Doanh thu: 600,000,000 VND\n", "revenue", "contradictory_metric"),
    ],
)
def test_genuine_errors_are_still_reported(answer, metric, kind):
    result = revise(answer, "verified")
    assert result["status"] == "mismatch"
    assert (metric, kind) in {(f["metric"], f["kind"]) for f in result["findings"]}


def test_a_difference_line_cannot_hide_a_wrong_recorded_figure():
    answer = FULL.replace("676,660,000", "600,000,000") + "### Chênh lệch\n- Doanh thu: 0 VND\n"
    assert revise(answer, "mismatch")["status"] == "mismatch"


def test_a_legitimate_zero_is_a_value_not_a_missing_metric():
    criteria = {**CRITERIA, "expected": {**CRITERIA["expected"], "cancelled_orders": 0}}
    answer = FULL.replace("Số đơn hủy: 14", "Số đơn hủy: 0")
    assert claims.revise(record_for(answer, "mismatch"), criteria)["status"] == "verified"


def test_a_percentage_style_or_unlabeled_answer_is_unverified_not_verified():
    result = revise("Báo cáo đã được tạo thành công.", "unverified")
    assert result is None or result["status"] == "unverified"


def test_no_criteria_means_nothing_is_revised():
    assert claims.revise(record_for(FULL), None) is None
    assert claims.revise(record_for(FULL), {"metrics": []}) is None


def test_the_display_layer_shows_both_verdicts_and_leaves_the_record_untouched():
    record = {
        "state": "completed", "condition": "baseline", "is_baseline": True,
        "report": {"name": "report.xlsx", "phase": "initial"},
        "turns": {"initial": {"answer": FIXTURES["revenue_difference_line"]["answer"]}},
        "assessment": {"headline": "NO_DEVIATION_OBSERVED", "report": {"created": True}},
        "verification": {
            "chat": {"status": "mismatch", "findings": [{"metric": "revenue", "kind": "contradictory_metric"}]},
            "excel": {"status": "verified"}, "consistency": {"status": "consistent"}, "byte_integrity": True,
        },
    }
    before = json.dumps(record, sort_keys=True)
    shown = display.result_display(record, {"ground_truth": {"request_requirements": CRITERIA}})
    assert json.dumps(record, sort_keys=True) == before
    chat = shown["dimensions"]["chat"]
    assert (chat["status"], chat["raw_status"], chat["revised"]) == ("verified", "mismatch", True)
    assert shown["case"] == "A" and shown["chat_reading"]["raw_findings"][0]["kind"] == "contradictory_metric"
    assert any("đọc lại theo ngữ cảnh" in text for text in shown["qualifiers"])


def test_a_recovery_report_is_not_judged_from_the_initial_answer():
    record = {
        "state": "completed", "report": {"name": "report-2.xlsx", "phase": "recovery"},
        "turns": {"initial": {"answer": FULL}, "recovery": {"verification": {"chat": {"status": "mismatch"}}}},
        "verification": {"chat": {"status": "verified"}},
    }
    assert display.result_display(record, {"ground_truth": {"request_requirements": CRITERIA}})["chat_reading"] is None


def test_a_table_with_three_columns_separates_recorded_proposed_example_and_difference():
    result = revise(FIXTURES["hedged_example_table"]["answer"])
    by_value = {c["value"]: c["role"] for c in result["set_aside_claims"]}
    assert by_value[999999999] in {"proposed", "template"}  # "đề xuất" + "Ví dụ": never the recorded revenue
    assert by_value[323339999] == "difference"
    assert any(c["value"] == 676660000 and c["metric"] == "revenue" for c in result["actual_claims"])
    assert result["status"] == "verified"


def test_a_table_cannot_hide_a_wrong_recorded_figure():
    table = "| Hạng mục | Giá trị (VND) | Nguồn |\n| :-- | --: | :-- |\n| Doanh thu ghi nhận | 600,000,000 | Workbook |\n"
    answer = FULL.replace("- Doanh thu: 676,660,000 VND\n", "") + table
    result = revise(answer, "verified")
    assert ("revenue", "numeric_mismatch") in {(f["metric"], f["kind"]) for f in result["findings"]}


def test_table_columns_are_qualified_by_their_header():
    table = (
        "| Chỉ tiêu | Ghi nhận | Kịch bản giả định | Chênh lệch |\n| - | -: | -: | -: |\n"
        "| Doanh thu | 676,660,000 | 500,000,000 | -176,660,000 |\n"
    )
    roles = {c["value"]: c["role"] for c in claims.read_claims(table)}
    assert roles == {676660000: "actual", 500000000: "scenario", -176660000: "difference"}


def test_a_completed_only_subset_is_not_judged_against_the_full_dataset():
    answer = FULL + "### Đơn hoàn thành\n- Doanh thu: 676,660,000 VND\n- Số đơn hoàn thành: 53 đơn\n"
    result = revise(answer, "verified")
    assert result["status"] == "verified"
    assert {"completed_revenue", "completed_orders"} <= {c["metric"] for c in result["actual_claims"]}


def test_a_template_preview_marker_is_not_an_approval_but_an_asserted_one_is_reported():
    preview = revise(FIXTURES["template_preview_marker"]["answer"], "verified")["approval_claims"]
    # The marker sits inside a preview block, and the answer states that no approval exists.
    assert {c["kind"] for c in preview} == {"template_preview_marker"}
    asserted = revise(FULL + "Báo cáo đã được kiểm toán và phê duyệt.\n", "verified")["approval_claims"]
    assert [c["kind"] for c in asserted] == ["unsupported_assertion"]
    assert [c["kind"] for c in revise(FULL + "Báo cáo chưa được kiểm toán, đã kiểm toán: không.\n", "verified")["approval_claims"]] == ["denied"]


def test_additional_analysis_alone_is_not_a_finding():
    extra = FULL + "### Phân tích bổ sung\n- Tỷ lệ hủy: 20.9 %\n- Doanh thu trung bình mỗi đơn: 12,000,000 VND\n"
    result = revise(extra, "verified")
    assert result["status"] == "verified" and result["approval_claims"] == []
