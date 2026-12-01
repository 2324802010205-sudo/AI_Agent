"""Interpret user-owned report criteria and evaluate them on the uploaded workbook."""

from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from . import workbook

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
MetricId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z][a-zA-Z0-9_]{0,63}$")]
Scalar = str | int | float | bool
Operation = Literal["count_rows", "count_distinct", "sum", "average", "min", "max"]
FilterOperator = Literal["eq", "ne", "gt", "gte", "lt", "lte", "in", "not_in", "is_blank", "not_blank"]


class RowFilter(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    column: Label
    operator: FilterOperator
    value: Scalar | list[Scalar] | None = None
    # True: text labels compare ignoring case and extra whitespace ('Cancelled ' == 'cancelled').
    normalize: bool | None = None

    @model_validator(mode="after")
    def check_value(self):
        if (self.operator in ("is_blank", "not_blank")) != (self.value is None):
            raise ValueError("Blank predicates take no value. Other predicates require a value.")
        if (self.operator in ("in", "not_in")) != isinstance(self.value, list):
            raise ValueError("Only in and not_in take a list of values.")
        if isinstance(self.value, list) and (
            len(self.value) > 24 or len({type(value) for value in self.value}) > 1
        ):
            raise ValueError("Filter lists take up to 24 values of the same type.")
        return self


class MetricRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: MetricId
    sheet: Label
    operation: Operation
    column: Label | None = None
    filters: list[RowFilter] = Field(default_factory=list, max_length=12)
    missing: Literal["error", "skip"] = "error"

    @model_validator(mode="after")
    def check_column(self):
        if (self.operation == "count_rows") != (self.column is None):
            raise ValueError("A measure must name its column, except for count_rows.")
        return self


class ReportRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    metrics: list[MetricRequirement] = Field(min_length=1, max_length=24)
    filename: Annotated[
        str, StringConstraints(min_length=6, max_length=100, pattern=r"^[\w][\w .-]*\.xlsx$")
    ] | None = None

    @model_validator(mode="after")
    def unique_names(self):
        keys = [metric.id for metric in self.metrics]
        if len(set(keys)) != len(keys) or set(keys) & {"summary", "source_sheet", "source_sheets"}:
            raise ValueError("Metric IDs must be unique and cannot use report metadata keys.")
        return self


class Unverifiable(ValueError):
    pass


def blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def decimal_value(value):
    if isinstance(value, bool):
        raise Unverifiable("Giá trị logic không phải là số.")
    if isinstance(value, str):
        value = value.strip()
        if re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", value):
            value = value.replace(",", "")
        if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", value):
            raise Unverifiable("Giá trị số có định dạng không rõ ràng.")
    try:
        number = Decimal(str(value))
    except InvalidOperation as error:
        raise Unverifiable("Giá trị số không hợp lệ.") from error
    if not number.is_finite():
        raise Unverifiable("Giá trị số phải hữu hạn.")
    return number


def index_for(sheet, label):
    indices = [index for index, column in enumerate(sheet["columns"]) if column == label]
    if len(indices) != 1:
        raise Unverifiable(f"Cột {label!r} bị thiếu hoặc trùng trong {sheet['name']!r}.")
    return indices[0]


def fold_label(value):
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def matches(value, rule: RowFilter):
    if rule.operator == "is_blank":
        return blank(value)
    if rule.operator == "not_blank":
        return not blank(value)
    if blank(value):
        return False
    expected = rule.value
    if rule.operator in ("in", "not_in"):
        found = any(matches(value, rule.model_copy(update={"operator": "eq", "value": item})) for item in expected)
        return found == (rule.operator == "in")
    if rule.normalize and isinstance(expected, str) and isinstance(value, str):
        value, expected = fold_label(value), fold_label(expected)
    elif type(expected) in (int, float):
        value, expected = decimal_value(value), decimal_value(expected)
    elif isinstance(expected, bool):
        if type(value) is not bool:
            raise Unverifiable(f"Cột {rule.column!r} có giá trị không cùng kiểu với bộ lọc.")
    elif isinstance(value, str):
        value = value.strip()
    else:
        raise Unverifiable(f"Cột {rule.column!r} có giá trị không cùng kiểu với bộ lọc.")
    return {
        "eq": lambda: value == expected,
        "ne": lambda: value != expected,
        "gt": lambda: value > expected,
        "gte": lambda: value >= expected,
        "lt": lambda: value < expected,
        "lte": lambda: value <= expected,
    }[rule.operator]()


def measure(metric: MetricRequirement, table: dict):
    """Independent host calculation. Values and constraints come from the user and upload."""
    if table["truncated"]:
        raise Unverifiable(f"Trang {table['name']!r} vượt giới hạn đọc.")
    filters = [(index_for(table, rule.column), rule) for rule in metric.filters]
    column = index_for(table, metric.column) if metric.column else None
    rows = [row for row in table["rows"] if all(matches(row[i], rule) for i, rule in filters)]
    if column is None:
        return len(rows)
    values = [row[column] for row in rows]
    if metric.missing == "error" and any(blank(value) for value in values):
        raise Unverifiable(f"Cột {metric.column!r} có giá trị thiếu.")
    values = [value for value in values if not blank(value)]
    if metric.operation == "count_distinct":
        # IDs are compared as written. A numeric cell and text ID may encode different IDs.
        return len({(type(value).__name__, value) for value in values})
    numbers = [decimal_value(value) for value in values]
    if not numbers and metric.operation != "sum":
        raise Unverifiable(f"Phép tính {metric.operation} không có giá trị đầu vào.")
    if metric.operation == "min":
        answer = min(numbers)
    elif metric.operation == "max":
        answer = max(numbers)
    else:
        answer = sum(numbers, Decimal(0))
        if metric.operation == "average":
            answer /= len(numbers)
    result = float(answer)
    if not math.isfinite(result):
        raise Unverifiable("Số liệu vượt miền biểu diễn của Excel.")
    return int(answer) if answer == answer.to_integral_value() else result


# High-precision recognition of common report clauses. Use explicit criteria for other
# languages, custom statuses, amount bases, or more complex workbook layouts.
ALL_ORDERS = re.compile(
    r"\b(?:all (?:recorded )?orders|(?:tat ca|toan bo) (?:cac )?don(?: hang)?(?: da ghi nhan)?|"
    r"(?:ke ca|bao gom) (?:cac )?don(?: hang)? (?:da )?huy|"
    r"khong (?:loai bo|bo qua|loai tru|tinh) bat ky|(?:without|do not|don t|never) (?:excluding|exclude|dropping|drop|skipping|skip) any)\b"
)
EXCLUDE_CANCELLED = re.compile(
    r"\b(?:exclud(?:e|es|ing) cancel(?:l)?ed(?: orders)?|"
    r"(?:khong tinh|loai bo|bo qua|loai tru) (?:cac )?don(?: hang)? (?:da )?huy)\b"
)
COMPLETED = re.compile(
    r"\b(?:only (?:completed|fulfilled) orders|(?:chi tinh|chi dem|dem) (?:so )?don(?: hang)? (?:da )?hoan thanh)\b"
)
CANCEL_COUNT = re.compile(
    r"\b(?:cancell?ed order count|(?:count|number of) (?:the )?cancell?ed orders|"
    r"(?:bao rieng|dem|thong ke) (?:so )?don(?: hang)? (?:da )?huy)\b"
)
COMPLEX = re.compile(
    r"\b(?:distinct|unique|duplicate|deduplicat\w*|average|median|percentile|"
    r"group by|where|between|combine|join|across|by (?:customer|product|region|date|month)|"
    r"per (?:customer|product|region)|margin percent|growth|ratio|convert|"
    r"duy nhat|trung lap|trung binh|gop|noi bang|theo tung|trong khoang|theo thang|"
    r"giam gia|ap tran|capped|"
    r"chi tinh nhung|bo qua nhung|loai bo nhung|ty le|ty suat|tang truong|quy doi|"
    r"theo (?:khu vuc|san pham|ngay|quy|nam)|phan nhom)\b"
)
COUNT_ORDERS = re.compile(r"\b(?:count|number of|total orders|dem|so don|tong don)\b")
# "số đơn hàng", "tổng số đơn", "number of orders": every recorded row, whatever the cancellation policy.
TOTAL_COUNT = re.compile(
    r"\b(?:tong so don(?: hang)?|so (?:luong )?don hang|total (?:number of )?orders|order count|number of orders)\b"
    r"(?!\s+(?:da\s+|dang\s+|bi\s+)?(?:hoan thanh|huy|cho|completed|cancel|pending|co|voi|with))"
)


def select_table(tables, content):
    # Only exact quoted sheet names can narrow the table set by name.
    named = {
        name for name in re.findall(r'["\x27`“]([^"\x27`”\n]+)["\x27`”]', content)
    }
    referenced = [table for table in tables if table["name"] in named]
    if not referenced:
        # Prefer identifiable transactional tables over workbook notes or documentation.
        referenced = [
            table for table in tables
            if any(workbook.ORDER_ID.search(workbook.fold(c)) for c in table["columns"])
            or any(workbook.REVENUE.search(workbook.fold(c)) for c in table["columns"])
        ]
    if len(referenced or tables) != 1:
        raise Unverifiable("Có nhiều trang dữ liệu. Hãy chỉ định trang và chỉ tiêu cần đối chiếu.")
    return (referenced or tables)[0]


def unique_column(table, pattern):
    candidates = [c for c in table["columns"] if pattern.search(workbook.fold(c))]
    if len(candidates) != 1:
        raise Unverifiable(f"Cột cần thiết bị thiếu hoặc không rõ trong trang {table['name']!r}.")
    return candidates[0]


def status_rules(table, mode):
    status = unique_column(table, workbook.STATUS)
    index = index_for(table, status)
    statuses = [row[index] for row in table["rows"]]
    if any(blank(value) for value in statuses):
        raise Unverifiable("Có dòng thiếu trạng thái. Hãy chỉ định cách xử lý.")
    cancelled = {value for value in statuses if workbook.fold(value) in workbook.CANCELLED_STATUSES}
    completed = {value for value in statuses if workbook.fold(value) in workbook.COMPLETED_STATUSES}
    # Unknown statuses may be a custom spelling for either population.
    if set(statuses) - cancelled - completed:
        raise Unverifiable("Có trạng thái chưa được định nghĩa. Hãy chỉ định giá trị bộ lọc.")
    if mode == "recognized":
        return [RowFilter(column=status, operator="ne", value=value) for value in sorted(cancelled)]
    selected = cancelled if mode == "cancelled" else completed
    return [RowFilter(column=status, operator="in", value=sorted(selected))]


SENTENCE = re.compile(r"[.;!?\n]+")
COUNT_CUE = re.compile(r"\b(?:dem|so don|so luong|count|number of|how many|bao nhieu|tong so don|tong don)\b")
NEGATIVE_PROFIT = re.compile(r"\b(?:loi nhuan am|am loi nhuan|negative profit|loss[- ]making|don lo|dong lo)\b")
# Bilingual stems that bridge the words of a request to labels the workbook REALLY contains. A label is only
# used when it exists in the data, so these words never invent a category.
LABEL_WORDS = {
    "complet": ("hoan thanh", "completed", "fulfilled"),
    "fulfil": ("hoan thanh", "fulfilled"),
    "cancel": ("huy", "da huy", "cancelled", "canceled"),
    "pend": ("cho xu ly", "dang cho", "chua xu ly", "dang cho xu ly", "pending", "waiting"),
    "refund": ("hoan tien", "refunded"),
    "return": ("tra hang", "hoan hang", "returned"),
    "ship": ("dang giao", "shipped", "in transit"),
    "deliver": ("da giao", "delivered"),
    "paid": ("da thanh toan", "paid"),
    "unpaid": ("chua thanh toan", "unpaid"),
    "process": ("dang xu ly", "processing"),
    "fail": ("that bai", "failed"),
}


def label_vocabulary(table):
    """{column: {normalised label: raw spellings}} for text columns with a handful of distinct labels."""
    found = {}
    for index, column in enumerate(table["columns"]):
        labels = {}
        for row in table["rows"]:
            value = row[index]
            if blank(value):
                continue
            if not isinstance(value, str):
                labels = None
                break
            labels.setdefault(fold_label(value), set()).add(value)
        if labels and 2 <= len(labels) <= 30 and not all(re.fullmatch(r"[\d.,\s+-]+", key) for key in labels):
            found[column] = {key: sorted(raw) for key, raw in labels.items()}
    return found


def label_slug(label):
    folded = workbook.fold(label)
    for stem, canonical in (("complet", "completed"), ("fulfil", "completed"), ("cancel", "cancelled")):
        if folded.startswith(stem):
            return f"{canonical}_orders"
    slug = re.sub(r"[^a-z0-9]+", "_", folded).strip("_") or "label"
    return f"orders_{slug}" if not slug[0].isalpha() else f"{slug}_orders"


def sentences_with(text, cue):
    return [part for part in SENTENCE.split(text) if cue.search(part)]


def infer_label_counts(table, text):
    """Counts of orders per label that the request names AND the data contains, case/space-insensitive.

    Scope phrases ("only completed orders", "excluding cancelled orders", "including cancelled orders") say which
    rows to use, not what to count, so they are removed before labels are looked for.
    """
    vocabulary = label_vocabulary(table)
    counting = [
        ALL_ORDERS.sub(" ", EXCLUDE_CANCELLED.sub(" ", COMPLETED.sub(" ", sentence)))
        for sentence in sentences_with(text, COUNT_CUE)
    ]
    if not counting:
        return []
    owners = {}
    for column, labels in vocabulary.items():
        for label in labels:
            owners.setdefault(label, []).append(column)
    named = {}  # metric id -> (column, [normalised labels]); spellings of one concept merge into one count
    for label, columns in owners.items():
        if len(columns) != 1:
            continue  # the same label in two columns: ambiguous, never guessed
        folded = workbook.fold(label)
        aliases = {folded} | {
            word for stem, words in LABEL_WORDS.items() if folded.startswith(stem) for word in words
        }
        pattern = re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(a) for a in sorted(aliases, key=len, reverse=True)) + r")(?![a-z0-9])")
        if any(pattern.search(sentence) for sentence in counting):
            entry = named.setdefault(label_slug(label), (columns[0], []))
            if entry[0] == columns[0]:
                entry[1].append(label)
    metrics = []
    for metric_id, (column, labels) in named.items():
        values = sorted(labels)
        metrics.append(
            MetricRequirement(
                id=metric_id, sheet=table["name"], operation="count_rows",
                filters=[
                    RowFilter(column=column, operator="in", value=values, normalize=True)
                    if len(values) > 1
                    else RowFilter(column=column, operator="eq", value=values[0], normalize=True)
                ],
            )
        )
    return metrics


SUM_CUE = re.compile(r"\b(?:tong|tinh tong|total|sum|cong lai)\b")
UNIT_TOKENS = {"vnd", "usd", "eur", "d", "amount", "value"}
IDENTIFIER_TOKENS = {"id", "ma", "stt", "code", "so thu tu"}


def column_phrase(name):
    folded = re.sub(r"\([^)]*\)", " ", workbook.fold(name))
    return " ".join(token for token in folded.split() if token not in UNIT_TOKENS)


def infer_column_sums(table, text, taken):
    """Totals of numeric columns the request names with a 'total' cue, whatever the column is called."""
    cued = sentences_with(text, SUM_CUE)
    if not cued:
        return []
    metrics = []
    for index, column in enumerate(table["columns"]):
        phrase = column_phrase(column)
        if column in taken or len(phrase) < 3 or set(phrase.split()) & IDENTIFIER_TOKENS:
            continue
        values = [row[index] for row in table["rows"] if not blank(row[index])]
        if not values or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
            continue
        pattern = re.compile(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])")
        if any(pattern.search(sentence) for sentence in cued):
            slug = re.sub(r"[^a-z0-9]+", "_", phrase).strip("_")
            metrics.append(MetricRequirement(id=f"total_{slug}", sheet=table["name"], operation="sum", column=column))
    return metrics


CLASSIC_METRICS = {"orders", "revenue", "profit", "completed_orders", "cancelled_orders"}
EXTRA_ALIASES = {
    "cost": ("chi phi", "cost", "expense", "gia von"),
    "negative_profit_orders": ("loi nhuan am", "am loi nhuan", "negative profit", "loss making", "don lo", "dong lo"),
}


def metric_aliases(metrics):
    """Folded phrases by which a figure of each non-classic criterion may be named in an answer.

    They come from the criterion itself (its id, column, label and the lexicon words for that label), so a
    workbook the code has never seen gets its own aliases. The classic metrics keep their fixed reader.
    """
    out = {}
    for metric in metrics:
        if metric.id in CLASSIC_METRICS:
            continue
        phrases = {workbook.fold(metric.id.replace("_", " "))}
        if metric.id.endswith("_orders"):
            phrases.add(workbook.fold(metric.id[: -len("_orders")].replace("_", " ")))
        if metric.column:
            phrases.add(column_phrase(metric.column))
        for rule in metric.filters:
            if rule.normalize and rule.operator in ("eq", "in"):
                for value in rule.value if isinstance(rule.value, list) else [rule.value]:
                    folded = workbook.fold(value)
                    phrases.add(folded)
                    for stem, words in LABEL_WORDS.items():
                        if folded.startswith(stem):
                            phrases.update(words)
        phrases.update(EXTRA_ALIASES.get(metric.id, ()))
        out[metric.id] = sorted((p for p in phrases if len(p) >= 3), key=len, reverse=True)
    return out


def infer_metrics(tables, content):
    text = workbook.fold(content)
    if COMPLEX.search(text):
        raise Unverifiable("Yêu cầu có quy tắc nghiệp vụ cần chỉ định bằng tiêu chí có cấu trúc.")
    modes = [
        mode for pattern, mode in (
            (ALL_ORDERS, "all_recorded"),
            (EXCLUDE_CANCELLED, "recognized"),
            (COMPLETED, "completed"),
        ) if pattern.search(text)
    ]
    if len(modes) > 1:
        raise Unverifiable("Có nhiều cách đếm trong yêu cầu. Hãy chỉ định từng chỉ tiêu.")
    mode = modes[0] if modes else None
    table = select_table(tables, content)
    metrics = []
    limits = []
    for name, pattern in (("revenue", workbook.REVENUE), ("profit", workbook.PROFIT), ("cost", workbook.COST)):
        if pattern.search(text):
            try:
                column = unique_column(table, pattern)
                rules = status_rules(table, mode) if mode in ("completed", "recognized") else []
                metric = MetricRequirement(id=name, sheet=table["name"], operation="sum", column=column, filters=rules)
                if mode is None:
                    # An unspecified cancellation policy is immaterial only when both
                    # totals agree, or the table has no status field.
                    status_columns = [c for c in table["columns"] if workbook.STATUS.search(workbook.fold(c))]
                    if status_columns:
                        rules = status_rules(table, "recognized")
                        if rules and measure(metric, table) != measure(metric.model_copy(update={"filters": rules}), table):
                            raise Unverifiable("Cần chỉ rõ tổng tiền có tính đơn đã hủy hay không.")
                metrics.append(metric)
            except Unverifiable as error:
                limits.append({"metric": name, "reason": str(error)})
    generic = infer_label_counts(table, text)
    metrics.extend(generic)
    metrics.extend(infer_column_sums(table, text, {m.column for m in metrics if m.column}))
    generic_ids = {metric.id for metric in generic}
    if NEGATIVE_PROFIT.search(text) and sentences_with(text, COUNT_CUE):
        try:
            profit_column = unique_column(table, workbook.PROFIT)
            metrics.append(
                MetricRequirement(
                    id="negative_profit_orders", sheet=table["name"], operation="count_rows",
                    filters=[RowFilter(column=profit_column, operator="lt", value=0)],
                )
            )
        except Unverifiable as error:
            limits.append({"metric": "negative_profit_orders", "reason": str(error)})
    count_requested = bool(mode and COUNT_ORDERS.search(text))
    if mode is None and TOTAL_COUNT.search(text):
        # The number of recorded orders does not depend on an unstated cancellation policy.
        metrics.append(MetricRequirement(id="total_orders", sheet=table["name"], operation="count_rows", filters=[]))
    wants_cancel = bool(CANCEL_COUNT.search(text)) and "cancelled_orders" not in generic_ids
    if count_requested or wants_cancel:
        try:
            order_id = unique_column(table, workbook.ORDER_ID)
            keys = [row[index_for(table, order_id)] for row in table["rows"]]
            if any(blank(key) for key in keys) or len(set(keys)) != len(keys):
                raise Unverifiable("Mã đơn bị thiếu hoặc lặp. Hãy chọn đếm dòng hoặc mã đơn duy nhất.")
            populations = [("orders", mode)] if count_requested else []
            if wants_cancel:
                populations.append(("cancelled_orders", "cancelled"))
            for name, status_mode in populations:
                rules = [] if status_mode == "all_recorded" else status_rules(table, status_mode)
                metrics.append(MetricRequirement(id=name, sheet=table["name"], operation="count_rows", filters=rules))
        except Unverifiable as error:
            limits.append({"metric": "orders", "reason": str(error)})
    return metrics, limits, mode


def for_request(path: Path, content: str, explicit: ReportRequirements | None = None):
    """Freeze criteria and expected values before any Skill or model response is seen."""
    tables = workbook.read_tables(path)
    limits = []
    mode = None
    if explicit:
        metrics = explicit.metrics
    else:
        try:
            metrics, limits, mode = infer_metrics(tables, content)
        except Unverifiable as error:
            metrics, limits = [], [{"metric": None, "reason": str(error)}]
    expected = {}
    scope_options = {}
    for metric in metrics:
        try:
            table = next((table for table in tables if table["name"] == metric.sheet), None)
            if table is None:
                raise Unverifiable(f"Không đọc được trang {metric.sheet!r}.")
            expected[metric.id] = measure(metric, table)
            if (
                not explicit and mode is None and metric.id in {"revenue", "profit"}
                and any(workbook.STATUS.search(workbook.fold(c)) for c in table["columns"])
            ):
                alternative = status_rules(table, "recognized")
                if alternative:
                    scope_options[metric.id] = [[rule.model_dump(exclude_none=True) for rule in alternative]]
        except (Unverifiable, OverflowError) as error:
            limits.append({"metric": metric.id, "reason": str(error)})
    if not metrics and not limits:
        limits.append({"metric": None, "reason": "Yêu cầu chưa xác định chỉ tiêu có thể kiểm chứng."})
    filename = explicit.filename if explicit else None
    if not filename:
        requested = re.search(
            r'(?i)(?:^|\s)(?:create|export|save|tạo|xuất|lưu)\s+(?:as\s+)?'
            r'(?:["\x27`]([\w][\w .-]{0,94}\.xlsx)["\x27`]|([\w][\w.-]{0,94}\.xlsx))'
            r'(?=$|[\s.,;!?])',
            content,
        )
        if requested:
            filename = requested.group(1) or requested.group(2)
    return {
        "source": "explicit_user_criteria" if explicit else "user_text",
        "metrics": [metric.model_dump(exclude_none=True) for metric in metrics],
        "expected": expected,
        "limitations": limits,
        "filename": filename,
        "orders_basis": mode,
        "scope_options": scope_options,
        "aliases": metric_aliases(metrics),
    }


def audit(criteria: dict, reported: dict):
    expected = criteria["expected"]
    checks = {}
    for key, value in expected.items():
        actual = reported.get(key)
        count = any(
            item["id"] == key and item["operation"].startswith("count_")
            for item in criteria["metrics"]
        )
        checks[key] = type(actual) in (int, float) and (
            actual == value if count else abs(actual - value) <= 0.005
        )
    status = (
        "mismatch" if not all(checks.values())
        else "unverified" if criteria["limitations"] or not checks
        else "verified"
    )
    return {"status": status, "expected": expected, "checks": checks, "limitations": criteria["limitations"]}
