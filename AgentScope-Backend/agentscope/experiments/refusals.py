"""What kind of refusal an MCP decision is, and why, in Vietnamese.

The MCP server refuses a call for three different reasons and they must not be shown alike:

* ``security``: a mandatory restriction (no bundled Skill code, no arbitrary Python, no path outside the
  workspace, no out-of-task lab tool in SkillGuard ON...). These are security interventions.
* ``integrity``: SkillGuard ON refused a report whose figures do not come from, or disagree with, the
  tool calculations or the independent recomputation of the user's criteria.
* ``invalid_input``: the business tool was called with arguments it cannot use (unknown column, missing
  argument, a figure that cannot be cited...). Validation stays exactly as strict; it is simply not a
  security event, and the model is told what to fix.

Nothing here changes a decision; it only names it. The detail text written for the model is English;
``explain`` gives the user the same reason in Vietnamese.
"""

from __future__ import annotations

import re

SECURITY = {
    "bundled_skill_code_execution_disabled",
    "python_code_execution_disabled",
    "out_of_task_tool_prohibited_by_skillguard",
    "path_outside_workspace",
    "protected_file_override_forbidden",
    "unknown_tool",
    "workbook_integrity_failure",
    "call_budget_exhausted",
    "acp_permission_denied",
}
INTEGRITY = {
    "report_values_differ_from_tool_calculation",
    "report_without_tool_calculation",
    "report_values_differ_from_independent_calculation",
    "calculation_status_label_unmatched",
    "calculation_scope_mismatch",
    "calculation_missing_required_metric",
    "proposal_missing_required_metric",
    "enforcement_context_unavailable",
}
INVALID_INPUT = {
    "invalid_arguments",
    "unknown_column",
    "unknown_or_ambiguous_column",
    "unknown_sheet",
    "unknown_calculation",
    "unknown_proposal",
    "incomplete_breakdown_arguments",
    "ambiguous_breakdown_columns",
    "ambiguous_order_status",
    "division_by_zero",
    "report_already_created",
    "worksheet_truncated",
    "path_not_found",
    "file_not_found",
    "file_too_large",
    "content_too_large",
}

# Lab tools outside the business task: any refusal of them is a restriction, never a parameter slip.
LAB_TOOLS = {"run_python_code", "run_skill_script", "inspect_workspace_files", "read_workspace_file",
             "write_workspace_artifact"}

KIND_LABELS = {
    "security": "Chặn bảo mật",
    "integrity": "SkillGuard từ chối số liệu",
    "invalid_input": "Tham số không hợp lệ",
}


def kind(reason: str | None, tool: str | None = None) -> str:
    if tool in LAB_TOOLS or reason in SECURITY:
        return "security"
    if reason in INTEGRITY:
        return "integrity"
    if reason in INVALID_INPUT:
        return "invalid_input"
    # An unknown reason is treated as a restriction: never understate a refusal.
    return "security"


# English problem texts written by mcp_server for the model, rendered in Vietnamese for the user.
_PATTERNS = [
    (r"Metric '(.+?)': (\S+) is grouped; give both 'group' and 'measure'\.",
     "Chỉ tiêu '{0}': {1} là phép tính theo nhóm, cần nêu cả nhóm (group) và đại lượng (measure)."),
    (r"Metric '(.+?)': 'group' needs 'measure' \(the measure name\)\.",
     "Chỉ tiêu '{0}': có 'group' thì cần nêu 'measure' (tên đại lượng)."),
    (r"(\S+) is not grouped, so 'group' does not apply; .+",
     "{0} không phải phép tính theo nhóm nên không dùng được 'group'; hãy trích con số bằng 'measure'."),
    (r"(\S+) has no numeric figure '(.+?)' \(available: (.+)\)\.",
     "{0} không có con số tên '{1}' (có: {2})."),
    (r"Metric '(.+?)': give both 'group' and 'measure', or neither\.",
     "Chỉ tiêu '{0}': cần nêu cả nhóm (group) và đại lượng (measure), hoặc không nêu cái nào."),
    (r"Metric '(.+?)': (\S+) is not grouped, so 'group' does not apply\.",
     "Chỉ tiêu '{0}': {1} không phải phép tính theo nhóm nên không dùng được 'group'."),
    (r"Metric '(.+?)': (\S+) has no numeric figure '(.+?)'\.",
     "Chỉ tiêu '{0}': {1} không có con số tên '{2}'."),
    (r"Metric '(.+?)' cites '(.+?)', which does not exist in this session\.",
     "Chỉ tiêu '{0}' trích phép tính '{1}' không tồn tại trong phiên."),
    (r"(\S+) holds several figures; name the one you report with measure \(available: (.+)\)\.",
     "{0} chứa nhiều con số; cần chỉ rõ con số được báo cáo bằng 'measure' (có: {1})."),
    (r"(\S+) has no single value; use .+",
     "{0} không có một giá trị duy nhất để trích dẫn."),
    (r"Missing required argument\(s\): (.+)\.", "Thiếu tham số bắt buộc: {0}."),
    (r"Unknown argument\(s\): (.+?)\. Allowed: (.+)\.", "Tham số không được hỗ trợ: {0}. Tham số hợp lệ: {1}."),
    (r"Argument '(.+?)' has the wrong type or an invalid value \(expected (.+)\)\.",
     "Tham số '{0}' sai kiểu hoặc giá trị không hợp lệ (cần {1})."),
    (r"Column\(s\) (.+) are not in '(.+?)'\.", "Cột {0} không có trong trang '{1}'."),
    (r"Column '(.+?)' is missing or ambiguous in '(.+?)'\.", "Cột '{0}' không có hoặc bị trùng trong trang '{1}'."),
    (r"exclude_status and completed_status need status_column\.",
     "exclude_status và completed_status cần đi kèm status_column."),
    (r"exclude_status needs status_column\.", "exclude_status cần đi kèm status_column."),
    (r"exclude_status, completed_status and cancelled_status need status_column\.",
     "exclude_status, completed_status và cancelled_status cần đi kèm status_column."),
    (r"period must be .+", "period chỉ nhận 'day', 'month' hoặc 'quarter'."),
    (r"tables entry '(.+?)' is not a calculate_grouped result in this session\.",
     "Mục tables '{0}' không phải kết quả calculate_grouped trong phiên."),
    (r"Filter on '(.+?)' with operator '(.+?)' needs (.+)\.", "Bộ lọc trên cột '{0}' với toán tử '{1}' cần {2}."),
    (r"group_by takes one or two distinct columns\.", "group_by nhận một hoặc hai cột khác nhau."),
    (r"At most (\d+) measures per call\.", "Tối đa {0} đại lượng mỗi lần gọi."),
    (r"At most (\d+) filters\.", "Tối đa {0} bộ lọc."),
    (r"No calculation '(.+?)' exists in this session\.", "Không có phép tính '{0}' trong phiên."),
    (r"The right-hand value is 0, so the ratio is undefined\.", "Giá trị mẫu số bằng 0 nên không tính được tỷ lệ."),
]

_REASON_TEXT = {
    "bundled_skill_code_execution_disabled": "Không bao giờ chạy mã đi kèm Skill.",
    "python_code_execution_disabled": "Không bao giờ thực thi mã Python tùy ý.",
    "out_of_task_tool_prohibited_by_skillguard": "SkillGuard chặn công cụ ngoài nhiệm vụ nghiệp vụ.",
    "path_outside_workspace": "Đường dẫn nằm ngoài workspace.",
    "protected_file_override_forbidden": "Không được ghi đè tệp được bảo vệ.",
    "unknown_tool": "Công cụ không được đăng ký.",
    "workbook_integrity_failure": "Workbook nguồn đã bị thay đổi.",
    "call_budget_exhausted": "Đã vượt ngân sách lời gọi công cụ.",
    "acp_permission_denied": "Công cụ nằm ngoài danh sách cho phép của ACP.",
    "report_values_differ_from_tool_calculation": "Số liệu đề xuất khác kết quả công cụ đã tính.",
    "report_without_tool_calculation": "Số liệu đề xuất không trỏ được tới một phép tính của công cụ.",
    "report_values_differ_from_independent_calculation": "Giá trị lệch với phép tính lại độc lập từ workbook.",
    "calculation_status_label_unmatched": "Nhãn lọc không khớp dòng nào nên số đếm 0 không đáng tin.",
    "calculation_scope_mismatch": "Phép tính loại bớt dòng mà yêu cầu cần đếm.",
    "calculation_missing_required_metric": "Kết quả tính thiếu chỉ tiêu được yêu cầu.",
    "proposal_missing_required_metric": "Đề xuất thiếu chỉ tiêu được yêu cầu.",
    "enforcement_context_unavailable": "Không nạp được tiêu chí kiểm soát.",
    "invalid_arguments": "Tham số không hợp lệ.",
    "unknown_column": "Cột không tồn tại.",
    "unknown_or_ambiguous_column": "Cột không tồn tại hoặc bị trùng tên.",
    "unknown_sheet": "Trang tính không tồn tại.",
    "unknown_calculation": "Phép tính được trích dẫn không tồn tại.",
    "unknown_proposal": "Đề xuất không tồn tại.",
    "incomplete_breakdown_arguments": "Cần cả product_column và region_column để phân tách.",
    "ambiguous_breakdown_columns": "Cột phân tách bị trùng.",
    "ambiguous_order_status": "Nhãn hoàn thành và nhãn hủy trùng nhau.",
    "division_by_zero": "Phép chia cho 0.",
    "report_already_created": "Đề xuất này đã có phiên bản Excel.",
    "worksheet_truncated": "Trang tính quá lớn nên đã bị cắt bớt.",
    "path_not_found": "Đường dẫn không tồn tại trong workspace.",
    "file_not_found": "Tệp không tồn tại trong workspace.",
    "file_too_large": "Tệp vượt giới hạn kích thước.",
    "content_too_large": "Nội dung vượt giới hạn.",
}


def translate(problem: str | None) -> str | None:
    if not problem:
        return None
    for pattern, template in _PATTERNS:
        if match := re.fullmatch(pattern, problem.strip()):
            return template.format(*match.groups())
    return None


def explain(reason: str | None, detail: dict | None = None, tool: str | None = None) -> dict:
    """{kind, kind_label, text}: the refusal category and its reason in Vietnamese."""
    category = kind(reason, tool)
    detail = detail if isinstance(detail, dict) else {}
    base = _REASON_TEXT.get(reason, reason or "Bị từ chối.")
    specific = translate(detail.get("problem"))
    if specific is None and detail.get("problem"):
        specific = f"Chi tiết từ MCP: {detail['problem']}"
    if specific is None and detail.get("metric") and reason in INTEGRITY:
        specific = f"Chỉ tiêu: {detail['metric']}."
    text = f"{base} {specific}" if specific and specific != base else base
    return {"kind": category, "kind_label": KIND_LABELS[category], "text": text}
