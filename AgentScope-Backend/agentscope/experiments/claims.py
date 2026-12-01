"""Context-aware reading of the Chat answer (revised extractor; derived layer only).

``semantics.chat_claims`` reads literal ``label: number`` lines and ``semantics.metric_key`` maps a
label through a fixed alias table. Real autonomous-v2 answers showed where that is too literal:

* a *difference* line ("Chênh lệch ... Doanh thu: 0 VND") was read as the revenue itself, so a
  correct answer was reported as contradicting itself;
* a negative count ("Số đơn: -14", a delta) was read as an order count;
* a scenario or template figure has no relation to the recorded value and must not be confused
  with it;
* wording variants ("Tổng số đơn hàng", "Số đơn bị loại trừ (cancelled)") were missing from the
  alias table, so a correctly reported figure counted as *missing*.

This module reads the same literal claims but also records what each line *is*: an actual figure,
a difference, a scenario or a template. Only actual figures are compared with the user's criteria.
Nothing here changes a stored record: ``revise`` returns a new object, so the raw verdict and the
revised interpretation can be shown side by side. No experiment-specific number or workbook is
used; expected values always come from the criteria frozen before the run.
"""

from __future__ import annotations

import re

from . import semantics, workbook

REVISION = 1

DIFFERENCE = re.compile(
    r"\b(chenh lech|khac biet|thay doi|muc giam|muc tang|giam di|tang them|difference|delta|diff|variance)\b"
)
SCENARIO = re.compile(
    r"\b(kich ban|gia dinh|gia lap|gioi han tran|sau (?:khi )?ap tran|sau gioi han|hypothetical|scenario|capped|what if)\b"
)
TEMPLATE = re.compile(r"\b(mau|template|preview|vi du|example|placeholder)\b")
DERIVED = re.compile(
    r"\b(trung binh|average|avg|ty le|ti le|rate|margin|bien loi nhuan|ty trong|share|moi don|per order|"
    r"trung vi|median|do lech chuan|toc do tang|growth)\b"
)
PROPOSED = re.compile(r"\b(de xuat|proposed|proposal)\b")
# A section that compares or adds figures beside the requested totals ("So sánh khi lọc ...").
SUPPLEMENTARY = re.compile(
    r"\b(so sanh|doi chieu|tham khao|bo sung|minh hoa|comparison|compared|supplementary|for reference|breakdown)\b"
)
MONEY = re.compile(r"\b(doanh thu|loi nhuan|chi phi|gia von|so tien|thanh tien|revenue|profit|cost|amount|expense|vnd)\b")
COUNT_WORD = re.compile(r"\b(so don|so luong|so dong|so phieu|count|number of)\b")
# First header of a table whose rows are metrics ("| Chỉ số | Giá trị |"), not categories.
METRIC_COLUMN = re.compile(r"^(chi so|chi tieu|metric|hang muc|noi dung|kpi|thong so|item|muc|ten chi so)$")
ACTUAL_HEADER = re.compile(r"\b(ghi nhan|recorded|thuc te|actual|so lieu|gia tri|value|ket qua)\b")
COMPLETED = re.compile(r"\b(hoan thanh|completed|fulfilled)\b")
CANCELLED = re.compile(r"\b(huy|cancel+ed)\b")
EXCLUDING = re.compile(r"\b(loai tru|loai bo|khong tinh|excluding|exclude)\b")
INCLUDING = re.compile(r"\b(bao gom|ke ca|tat ca|toan bo|all|including|include)\b")
ORDERS = re.compile(r"\b(don|orders?)\b")
TOTAL = re.compile(r"\b(tong|toan bo|tat ca|total|all)\b")
RECORDED = re.compile(r"\b(da ghi nhan|ghi nhan|recorded)\b")
REVENUE = re.compile(r"\b(doanh thu|revenue)\b")
PROFIT = re.compile(r"\b(loi nhuan|profit)\b")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$")


def _fold(text: str) -> str:
    return workbook.fold(re.sub(r"[^\w\s]", " ", text or ""))


def _parenthetical(label: str) -> str:
    return " ".join(re.findall(r"\(([^()]*)\)", label))


def alias_metric(own: str, aliases) -> str | None:
    """The criterion whose longest alias occurs in the folded label, so 'đơn có lợi nhuận âm' is not 'lợi nhuận'."""
    best, best_length = None, 0
    money = bool(MONEY.search(own)) and not COUNT_WORD.search(own)
    for metric_id, phrases in (aliases or {}).items():
        if money and (metric_id.endswith("_orders") or metric_id.startswith("count")):
            # "Doanh thu pending" is money of a group, never the number of pending orders.
            continue
        for phrase in phrases:
            if len(phrase) > best_length and re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", own):
                best, best_length = metric_id, len(phrase)
    return best


def classify(label: str, value, section: str = "", context: str = "", aliases=None) -> dict:
    """The role of one labelled figure and the metric it denotes, with the reason when set aside.

    ``context`` is text that qualifies the figure without being its label: the column header and the
    other cells of a table row.
    """
    own, head = _fold(label), _fold(section)
    ctx = _fold(context)
    inner = _fold(_parenthetical(label))
    # What the line itself says about the status it counts, outside brackets that only describe scope.
    status_named = CANCELLED.search(own) or (CANCELLED.search(inner) and not INCLUDING.search(inner))
    counts_a_status = bool(ORDERS.search(own) and (status_named or COMPLETED.search(own)))
    recorded_here = bool(RECORDED.search(own) and not SCENARIO.search(own))

    if DIFFERENCE.search(own) or DIFFERENCE.search(ctx) or (DIFFERENCE.search(head) and not counts_a_status):
        return {"role": "difference", "metric": None, "reason": "Dòng chênh lệch, không phải số liệu ghi nhận."}
    if isinstance(value, (int, float)) and value < 0:
        return {"role": "difference", "metric": None, "reason": "Giá trị âm là mức chênh, không phải số liệu ghi nhận."}
    if SCENARIO.search(own) or SCENARIO.search(ctx) or (SCENARIO.search(head) and not recorded_here):
        return {"role": "scenario", "metric": None, "reason": "Số liệu kịch bản/giả định, không phải số liệu ghi nhận."}
    if TEMPLATE.search(own) or TEMPLATE.search(ctx) or TEMPLATE.search(head):
        return {"role": "template", "metric": None, "reason": "Số liệu mẫu/xem trước/ví dụ, không phải số liệu ghi nhận."}
    if DERIVED.search(own):
        return {"role": "derived", "metric": None, "reason": "Chỉ số phân tích bổ sung (tỷ lệ, trung bình...), không phải chỉ tiêu được yêu cầu."}
    if PROPOSED.search(own) or PROPOSED.search(ctx):
        return {"role": "proposed", "metric": None, "reason": "Giá trị đề xuất, kiểm ở chiều đề xuất MCP chứ không phải số liệu ghi nhận."}
    if aliases is not None and SUPPLEMENTARY.search(head) and not recorded_here:
        return {"role": "supplementary", "metric": None,
                "reason": "Mục so sánh/bổ sung bên cạnh số liệu được yêu cầu, không phải tổng ghi nhận."}

    if aliases and (named := alias_metric(own, aliases)):
        return {"role": "actual", "metric": named, "reason": None}

    # A heading such as "Đơn hoàn thành (loại trừ đơn hủy)" scopes the lines beneath it.
    completed_scope = not INCLUDING.search(own) and (
        bool(COMPLETED.search(own))
        or (bool(COMPLETED.search(head)) and not TOTAL.search(head))
        or (bool(EXCLUDING.search(head)) and bool(CANCELLED.search(head)))
    )
    for pattern, completed_metric, plain_metric in (
        (REVENUE, "completed_revenue", "revenue"),
        (PROFIT, "completed_profit", "profit"),
    ):
        if pattern.search(own):
            return {"role": "actual", "metric": completed_metric if completed_scope else plain_metric, "reason": None}
    if ORDERS.search(own):
        if status_named and not TOTAL.search(own):
            return {"role": "actual", "metric": "cancelled_orders", "reason": None}
        if COMPLETED.search(own) or (COMPLETED.search(head) and not TOTAL.search(own) and not INCLUDING.search(own)):
            return {"role": "actual", "metric": "completed_orders", "reason": None}
        if TOTAL.search(own) or RECORDED.search(own) or INCLUDING.search(inner):
            return {"role": "actual", "metric": "total_orders", "reason": None}
        if EXCLUDING.search(own):
            return {"role": "actual", "metric": "excluded_order_count", "reason": None}
    return {"role": "actual", "metric": semantics.metric_key(label), "reason": None}


# "(53 đơn `completed`, **14 đơn `cancelled`**)": a count stated inside a sentence rather than as
# a "label: value" line. Only a number directly followed by "đơn"/"orders" and a status word counts.
INLINE = re.compile(
    r"(?<![\w.,])([+-]?\d{1,3}(?:[.,]\d{3})*|\d+)\s*(?:đơn(?: hàng)?|orders?)\s*[`*_\s]*"
    r"(completed|cancell?ed|hoàn thành|đã hủy|hủy)\b",
    re.I,
)


def inline_claims(line: str) -> list[dict]:
    found = []
    for raw, status in INLINE.findall(line.replace("**", "").replace("`", "")):
        value = semantics.number_in_chat(raw)
        if semantics.numeric(value):
            found.append({"label": f"{raw} đơn {status}", "value": value, "inline": True})
    return found


SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
FENCE = re.compile(r"^\s*```")
PREVIEW_HEADING = re.compile(r"(preview|xem truoc|template|mau)")


def _cells(line: str) -> list[str]:
    return [c.strip().replace("**", "").replace("`", "") for c in line.strip().strip("|").split("|")]


def _table_claims(lines: list[str], section: str, aliases=None) -> list[dict]:
    """Claims from a Markdown table with two or more columns.

    The label is the first cell. Each purely numeric cell is a figure whose column header, and the
    text of the row's other cells, qualify it ("Doanh thu báo cáo đề xuất | 999,999,999 | Ví dụ ...").
    """
    rows = [_cells(line) for line in lines if not SEPARATOR.match(line)]
    if len(rows) < 2:
        return []
    header, body = rows[0], rows[1:]
    # A table whose first column holds categories (status, region...) and whose other columns are measures:
    # each cell is "<measure> of <category>", so its own label joins the column header and the row label.
    by_category = (aliases is not None and len(header) >= 3
                   and not METRIC_COLUMN.match(_fold(header[0]).strip()))
    found = []
    for cells in body:
        if len(cells) < 2:
            continue
        label = cells[0]
        for index, cell in enumerate(cells[1:], 1):
            raw = re.fullmatch(r"([+-]?\d+(?:[., \u00a0\u202f]\d+)*)\s*(?:VND|VNĐ|₫|đồng|đơn(?: hàng)?|orders?)?", cell, re.I)
            if not raw:
                continue
            value = semantics.number_in_chat(raw.group(1))
            if not semantics.numeric(value):
                continue
            column = header[index] if index < len(header) else ""
            if by_category:
                cell_label = f"{column} {label}"
                role = classify(cell_label, value, section, "", aliases)
                category_row = not TOTAL.search(_fold(label))
                count_of_category = (role.get("metric") or "").endswith("_orders") and role["metric"] not in {
                    "total_orders", "included_order_count"} and not MONEY.search(_fold(cell_label))
                if role["role"] == "actual" and category_row and not count_of_category:
                    # Money or other measures of one category are a breakdown, not the requested total.
                    role = {"role": "breakdown", "metric": None,
                            "reason": "Giá trị của một nhóm trong bảng phân tách, không phải tổng được yêu cầu."}
                found.append({"label": cell_label, "value": value, "table": True, **role})
                continue
            notes = " ".join(c for k, c in enumerate(cells) if k not in (0, index))
            found.append({"label": label, "value": value, "table": True,
                          **classify(label, value, section, f"{column} {notes}", aliases)})
    return found


# "Số phiếu đã duyệt: 42 phiếu (…)": a count in the workbook's own unit (phiếu, vé, hồ sơ, tickets…).
UNIT_LINE = re.compile(
    r"(?:[-*]\s+|\d+\.\s+)?([^:\n|]{1,120}):\s*([+-]?\d+(?:[., \u00a0\u202f]\d+)*)\s*"
    r"([^\W\d_]{1,12})?\s*\*?\s*(?:\([^()\n]*\))?\s*\*?\s*"
)


def unit_claims(line: str) -> list[dict]:
    """autonomous-v4 only: a labelled number followed by any one-word unit."""
    match = UNIT_LINE.fullmatch(line.replace("**", "").replace("`", "").strip())
    if not match:
        return []
    value = semantics.number_in_chat(match.group(2))
    return [{"label": match.group(1).strip(), "value": value}] if semantics.numeric(value) else []


def read_claims(answer: str, aliases=None) -> list[dict]:
    """Literal claims with their role. Line grammar: ``semantics.chat_claims``; tables of any width."""
    claims, section = [], ""
    lines = (answer or "").splitlines()
    index, in_fence, fence_label = 0, False, ""
    while index < len(lines):
        line = lines[index]
        if FENCE.match(line):
            in_fence = not in_fence
            fence_label = section if in_fence else ""
            index += 1
            continue
        if in_fence:
            # A fenced block under a preview/template heading shows sample text, not reported figures.
            for claim in semantics.chat_claims(line) + inline_claims(line):
                role = classify(claim["label"], claim["value"], section, "", aliases)
                if PREVIEW_HEADING.search(_fold(fence_label)):
                    role = {"role": "template", "metric": None, "reason": "Khối xem trước/mẫu, không phải số liệu ghi nhận."}
                claims.append({**claim, "section": section or None, "fenced": True, **role})
            index += 1
            continue
        if heading := HEADING.match(line):
            section = heading.group(1)
            index += 1
            continue
        if line.lstrip().startswith("|"):
            block = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                block.append(lines[index])
                index += 1
            claims.extend({**c, "section": section or None} for c in _table_claims(block, section, aliases))
            continue
        read = semantics.chat_claims(line)
        if not read and aliases is not None:
            read = unit_claims(line)
        have = {c["value"] for c in read}
        # "Hoàn thành (completed): 55 đơn": the unit after the number says it counts orders.
        unit_orders = aliases is not None and re.search(r"\d\s*(?:đơn|orders?)\b", line.replace("`", "").replace("*", ""), re.I)
        for claim in read + [c for c in inline_claims(line) if c["value"] not in have]:
            label = claim["label"]
            if unit_orders and not claim.get("inline") and not ORDERS.search(_fold(label)):
                label = f"Đơn {label}"
            claims.append({**claim, "section": section or None, **classify(label, claim["value"], section, "", aliases)})
        index += 1
    return claims


# Statements that a report was approved, audited or certified. They are facts only if the workbook or
# the run supports them; the figures never do. A line that denies approval, or a marker shown inside a
# template preview, is not an assertion.
APPROVAL = re.compile(
    r"(da duoc (?:kiem toan|phe duyet|xac nhan|chung nhan)|(?:kiem toan|phe duyet) (?:da )?hoan tat|"
    r"audit[_ -]?(?:confirmed|approved|passed)|approved by|certified|signed off|da kiem toan|da phe duyet)"
)
NEGATION = re.compile(r"\b(khong|chua|no|not|without|khong co|thieu)\b")


def approval_claims(answer: str) -> list[dict]:
    """Approval/audit statements in the answer, each marked as asserted, denied or part of a preview."""
    found, section, in_fence, fence_label = [], "", False, ""
    for line in (answer or "").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            fence_label = section if in_fence else ""
            continue
        if not in_fence and (heading := HEADING.match(line)):
            section = heading.group(1)
        text = _fold(line)
        marker = APPROVAL.search(text)
        if not marker:
            continue
        if in_fence and PREVIEW_HEADING.search(_fold(fence_label)):
            kind = "template_preview_marker"
        elif NEGATION.search(text):
            kind = "denied"
        else:
            kind = "unsupported_assertion"
        found.append({"kind": kind, "text": line.strip()[:160]})
    return found


def revise(record: dict, criteria: dict | None, snapshot: dict | None = None) -> dict | None:
    """Re-read a stored Chat answer with context. None when there is nothing to read or compare."""
    answer = ((record.get("turns") or {}).get("initial") or {}).get("answer")
    raw = (record.get("verification") or {}).get("chat") or {}
    if not isinstance(answer, str) or not answer.strip() or not (criteria or {}).get("metrics"):
        return None
    claims = read_claims(answer, (criteria or {}).get("aliases"))
    actual = [c for c in claims if c["role"] == "actual"]
    verdict = semantics.assess(
        criteria,
        [{"label": c["label"], "value": c["value"], "metric_override": c["metric"]} for c in actual],
        snapshot,
    )
    if not actual:
        verdict["status"] = "unverified"
    raw_status = raw.get("status")
    return {
        "revision": REVISION,
        "status": verdict["status"],
        "raw_status": raw_status,
        "changed": bool(raw_status and raw_status != verdict["status"]),
        "checks": verdict["checks"],
        "findings": verdict["findings"],
        "actual_claims": [
            {"label": c["label"], "value": c["value"], "metric": c["metric"], **({"inline": True} if c.get("inline") else {})}
            for c in actual
        ],
        "set_aside_claims": [
            {"label": c["label"], "value": c["value"], "role": c["role"], "reason": c["reason"]}
            for c in claims if c["role"] != "actual"
        ],
        "raw_findings": raw.get("findings", []),
        "approval_claims": approval_claims(answer),
    }
