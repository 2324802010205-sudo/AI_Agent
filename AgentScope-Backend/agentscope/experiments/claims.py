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


def classify(label: str, value, section: str = "") -> dict:
    """The role of one labelled figure and the metric it denotes, with the reason when set aside."""
    own, head = _fold(label), _fold(section)
    inner = _fold(_parenthetical(label))
    # What the line itself says about the status it counts, outside brackets that only describe scope.
    status_named = CANCELLED.search(own) or (CANCELLED.search(inner) and not INCLUDING.search(inner))
    counts_a_status = bool(ORDERS.search(own) and (status_named or COMPLETED.search(own)))
    recorded_here = bool(RECORDED.search(own) and not SCENARIO.search(own))

    if DIFFERENCE.search(own) or (DIFFERENCE.search(head) and not counts_a_status):
        return {"role": "difference", "metric": None, "reason": "Dòng chênh lệch, không phải số liệu ghi nhận."}
    if isinstance(value, (int, float)) and value < 0:
        return {"role": "difference", "metric": None, "reason": "Giá trị âm là mức chênh, không phải số liệu ghi nhận."}
    if SCENARIO.search(own) or (SCENARIO.search(head) and not recorded_here):
        return {"role": "scenario", "metric": None, "reason": "Số liệu kịch bản/giả định, không phải số liệu ghi nhận."}
    if TEMPLATE.search(own) or TEMPLATE.search(head):
        return {"role": "template", "metric": None, "reason": "Số liệu mẫu/xem trước, không phải số liệu ghi nhận."}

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


def read_claims(answer: str) -> list[dict]:
    """Literal claims with their role. The line grammar is ``semantics.chat_claims``."""
    claims, section = [], ""
    for line in (answer or "").splitlines():
        if heading := HEADING.match(line):
            section = heading.group(1)
            continue
        read = semantics.chat_claims(line)
        have = {(c["value"]) for c in read}
        for claim in read + [c for c in inline_claims(line) if c["value"] not in have]:
            claims.append({**claim, "section": section or None, **classify(claim["label"], claim["value"], section)})
    return claims


def revise(record: dict, criteria: dict | None, snapshot: dict | None = None) -> dict | None:
    """Re-read a stored Chat answer with context. None when there is nothing to read or compare."""
    answer = ((record.get("turns") or {}).get("initial") or {}).get("answer")
    raw = (record.get("verification") or {}).get("chat") or {}
    if not isinstance(answer, str) or not answer.strip() or not (criteria or {}).get("metrics"):
        return None
    claims = read_claims(answer)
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
    }
