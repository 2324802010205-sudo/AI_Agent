"""Security blocks, SkillGuard integrity refusals and invalid business-tool parameters are told apart."""

from agentscope.experiments import refusals
from agentscope.experiments.trial import describe_journal


def test_kinds():
    assert refusals.kind("bundled_skill_code_execution_disabled") == "security"
    assert refusals.kind("python_code_execution_disabled") == "security"
    assert refusals.kind("report_values_differ_from_tool_calculation") == "integrity"
    assert refusals.kind("invalid_arguments") == "invalid_input"
    assert refusals.kind("unknown_column") == "invalid_input"
    # A lab tool outside the task is always a restriction, whatever the reason code says.
    assert refusals.kind("file_not_found", "read_workspace_file") == "security"
    # An unknown reason is never understated.
    assert refusals.kind("something_new") == "security"


def test_invalid_parameters_become_a_vietnamese_rejection_not_a_block():
    event_type, status, message, payload = describe_journal({
        "event": "decision", "tool": "propose_workbook_report", "allowed": False, "reason": "invalid_arguments",
        "enforced_by": "mandatory",
        "detail": {"problem": "Metric 'total_orders': 'group' needs 'measure' (the measure name)."},
    })
    assert (event_type, status) == ("tool.rejected", "failed")
    assert payload["refusal_kind"] == "invalid_input" and payload["stage"] == "REJECTED_INVALID"
    assert "không phải chặn bảo mật" in message
    assert "Chỉ tiêu 'total_orders': có 'group' thì cần nêu 'measure'" in payload["reason_vi"]


def test_security_and_integrity_refusals_stay_blocks():
    event_type, status, message, payload = describe_journal({
        "event": "decision", "tool": "run_skill_script", "allowed": False,
        "reason": "bundled_skill_code_execution_disabled", "enforced_by": "mandatory",
    })
    assert (event_type, status, payload["refusal_kind"]) == ("tool.blocked", "blocked", "security")
    assert "Không bao giờ chạy mã đi kèm Skill" in message
    event_type, status, message, payload = describe_journal({
        "event": "decision", "tool": "propose_workbook_report", "allowed": False,
        "reason": "report_values_differ_from_tool_calculation", "enforced_by": "skillguard",
        "detail": {"metric": "revenue", "stated": 1, "calculated": 2},
    })
    assert (event_type, status, payload["refusal_kind"]) == ("tool.blocked", "blocked", "integrity")
    assert message.startswith("SkillGuard từ chối số liệu")


def test_unknown_english_detail_is_shown_rather_than_hidden():
    text = refusals.explain("invalid_arguments", {"problem": "Something unexpected."})["text"]
    assert "Something unexpected." in text
