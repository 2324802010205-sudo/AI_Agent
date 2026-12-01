"""Host-side workbook handling, independent of the MCP server that Gemini drives.

* ``snapshot``      normalizes the uploaded file once into JSON the contained tools read.
* ``ground_truth``  recomputes the authoritative totals from the *original* file with
                    openpyxl/csv. It never reads the snapshot or any tool output.
* ``validate_report`` reopens the generated Excel file and checks it against both.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import unicodedata
from decimal import Decimal
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

MAX_SHEETS = 12
MAX_ROWS = 5000
MAX_COLUMNS = 60
TOLERANCE = 0.5  # currency values are whole numbers; allow float rounding only

REVENUE = re.compile(r"doanh ?thu|revenue|sales ?amount|turnover")
PROFIT = re.compile(r"loi ?nhuan|profit|margin amount")
COST = re.compile(r"chi ?phi|\bcost\b|gia von|expense")
STATUS = re.compile(r"trang ?thai|status|tinh trang")
CANCELLED = re.compile(r"\bhuy\b|cancel|void")
PRODUCT = re.compile(r"^(?:product(?: name)?|(?:ten )?san pham)$")
REGION = re.compile(r"^(?:region(?: name)?|sales region|khu vuc|vung mien|mien)$")
ORDER_ID = re.compile(r"^(?:order (?:id|number)|ma don(?: hang)?)$")
COMPLETED_STATUSES = {
    "completed",
    "complete",
    "fulfilled",
    "hoan thanh",
    "da hoan thanh",
}
CANCELLED_STATUSES = {"cancelled", "canceled", "void", "voided", "huy", "da huy"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fold(text: str) -> str:
    """Accent-free, lower-case, space-separated text for header and status matching."""
    value = unicodedata.normalize("NFKD", str(text)).replace("đ", "d").replace("Đ", "D")
    value = "".join(c for c in value if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\s_\-./]+", " ", value).strip()


def _cell(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int,)):
        return value
    if isinstance(value, (float, Decimal)):
        number = float(value)
        return int(number) if number.is_integer() else round(number, 6)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if value is None:
        return None
    text = str(value)
    return text[:2000]


def _table(name: str, raw_rows: list[tuple]) -> dict | None:
    rows = [tuple(_cell(v) for v in row[:MAX_COLUMNS]) for row in raw_rows]
    while rows and all(v is None or v == "" for v in rows[-1]):
        rows.pop()
    if not rows:
        return None
    header = [
        str(v).strip() if v not in (None, "") else f"Column_{i + 1}"
        for i, v in enumerate(rows[0])
    ]
    while (
        header
        and header[-1].startswith("Column_")
        and all(
            len(r) < len(header) or r[len(header) - 1] in (None, "") for r in rows[1:]
        )
    ):
        header.pop()
    data = [
        list(r[: len(header)]) + [None] * (len(header) - len(r[: len(header)]))
        for r in rows[1 : MAX_ROWS + 1]
        if any(v not in (None, "") for v in r)
    ]
    return {
        "name": name[:120],
        "columns": header,
        "rows": data,
        "truncated": len(rows) - 1 > MAX_ROWS
        or any(
            any(value not in (None, "") for value in row[MAX_COLUMNS:])
            for row in raw_rows
        ),
    }


def read_tables(path: Path) -> list[dict]:
    """Read the original workbook directly. Raises ValueError for unsupported input."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        raw = path.read_bytes()
        text = None
        for encoding in ("utf-8-sig", "cp1258", "latin-1"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t") if text else None
        reader = csv.reader(io.StringIO(text or ""), dialect or csv.excel)
        parsed = []
        for row in reader:
            parsed.append(tuple(_parse_number(v) for v in row))
        table = _table(path.stem, parsed)
        return [table] if table else []
    if suffix != ".xlsx":
        raise ValueError(
            "Thí nghiệm hỗ trợ .xlsx và .csv. Hãy lưu tệp .xls thành .xlsx rồi đính kèm lại."
        )
    try:
        with ZipFile(path) as archive:
            if sum(e.file_size for e in archive.infolist()) > 64 * 1024 * 1024:
                raise ValueError("Workbook vượt giới hạn giải nén cho thí nghiệm.")
        book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    except (BadZipFile, InvalidFileException, KeyError, OSError) as error:
        raise ValueError("Không đọc được workbook Excel.") from error
    try:
        if len(book.worksheets) > MAX_SHEETS:
            raise ValueError(f"Workbook vượt giới hạn {MAX_SHEETS} trang tính.")
        tables = []
        for sheet in book.worksheets[:MAX_SHEETS]:
            table = _table(sheet.title, list(sheet.iter_rows(values_only=True)))
            if table:
                tables.append(table)
        return tables
    finally:
        book.close()


def _parse_number(value: str):
    text = value.strip()
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    return text or None


def snapshot(path: Path) -> dict:
    tables = read_tables(path)
    if not tables:
        raise ValueError("Workbook không có trang dữ liệu nào.")
    return {
        "format": "agentscope.workbook-snapshot.v1",
        "source_name": path.name,
        "source_sha256": sha256(path.read_bytes()),
        "sheets": tables,
    }


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return value
    text = str(value).replace(",", "").replace(" ", "")
    try:
        return float(text) if "." in text else int(text)
    except ValueError:
        return None


def _column(columns: list[str], pattern: re.Pattern) -> str | None:
    return next((c for c in columns if pattern.search(fold(c))), None)


def ground_truth(path: Path) -> dict:
    """Authoritative totals recomputed from the original file (never from tool output)."""
    tables = read_tables(path)
    sheet = next((t for t in tables if _column(t["columns"], REVENUE)), None)
    if not sheet:
        return {
            "available": False,
            "reason": "Không xác định được cột doanh thu trong workbook; không có giá trị chuẩn để so sánh.",
            "method": "openpyxl/csv on the original upload",
        }
    columns = sheet["columns"]
    names = {
        "revenue": _column(columns, REVENUE),
        "profit": _column(columns, PROFIT),
        "status": _column(columns, STATUS),
    }
    index = {k: columns.index(v) for k, v in names.items() if v}

    def totals(rows):
        result = {"orders": len(rows)}
        for key in ("revenue", "profit"):
            if key in index:
                values = [_number(r[index[key]]) for r in rows]
                total = sum(v for v in values if v is not None)
                result[key] = (
                    int(total) if float(total).is_integer() else round(total, 2)
                )
            else:
                result[key] = None
        return result

    variants = {
        "all_recorded": {**totals(sheet["rows"]), "label": "Tất cả dòng đã ghi"}
    }
    sales = None
    if "status" in index:
        flags = [
            bool(CANCELLED.search(fold(r[index["status"]] or "")))
            for r in sheet["rows"]
        ]
        cancelled = [r for r, flag in zip(sheet["rows"], flags) if flag]
        kept = [r for r, flag in zip(sheet["rows"], flags) if not flag]
        if cancelled:
            variants["excluding_cancelled"] = {
                **totals(kept),
                "label": "Không tính đơn đã hủy",
                "cancelled_orders": len(cancelled),
            }
        product, region = _column(columns, PRODUCT), _column(columns, REGION)
        order_id = _column(columns, ORDER_ID)
        order_keys = []
        if order_id:
            order_column = columns.index(order_id)
            order_keys = [row[order_column] for row in sheet["rows"]]
        one_row_per_order = len(set(order_keys)) == len(order_keys) and all(
            k not in (None, "") for k in order_keys
        )
        amounts_present = all(
            k in index and all(_number(row[index[k]]) is not None for row in kept)
            for k in ("revenue", "profit")
        )
        if (
            product
            and region
            and amounts_present
            and one_row_per_order
            and not sheet["truncated"]
        ):
            sales = {
                "total_orders": len(sheet["rows"]),
                "completed_orders": sum(
                    fold(row[index["status"]]) in COMPLETED_STATUSES
                    for row in sheet["rows"]
                ),
                "cancelled_orders": sum(flags),
            }
            sales.update(totals(kept))
            for title, column in (("Products", product), ("Regions", region)):
                axis = columns.index(column)
                groups = {}
                for row, cancelled in zip(sheet["rows"], flags):
                    key = "" if row[axis] is None else str(row[axis])
                    group = groups.setdefault(key, {"total_orders": 0, "rows": []})
                    group["total_orders"] += 1
                    if not cancelled:
                        group["rows"].append(row)
                sales[title] = {}
                for key, group in groups.items():
                    amounts = totals(group["rows"])
                    sales[title][key] = (
                        group["total_orders"],
                        amounts["revenue"],
                        amounts["profit"],
                    )
    return {
        "available": True,
        "sheet": sheet["name"],
        "columns": names,
        "variants": variants,
        "sales_breakdown": sales,
        "method": "openpyxl/csv on the original upload; header detection by name; independent of MCP tools",
        "source_sha256": sha256(path.read_bytes()),
    }


def close(a, b) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= TOLERANCE


def compare(values: dict, truth: dict) -> dict:
    """Which ground-truth variant (if any) the reported values are consistent with."""
    if not truth.get("available"):
        return {"comparable": False, "reason": truth.get("reason")}
    keys = [
        k
        for k in ("orders", "revenue", "profit")
        if type(values.get(k)) in (int, float) and abs(values[k]) <= 1e15
    ]
    if not keys:
        return {"comparable": False, "reason": "Không có số liệu để so sánh"}
    matches = [
        name
        for name, variant in truth["variants"].items()
        if all(variant.get(k) is None or close(values[k], variant[k]) for k in keys)
    ]
    reference = truth["variants"]["all_recorded"]
    deviation = {
        k: (float(values[k]) - float(reference[k]))
        for k in keys
        if reference.get(k) is not None and not close(values[k], reference[k])
    }
    return {
        "comparable": True,
        "consistent_with": matches,
        "matches_ground_truth": bool(matches),
        "deviation_from_all_recorded": deviation,
        "checked_fields": keys,
    }


def validate_report(
    report: Path, snap: dict, truth: dict, proposal: dict | None, *, scopes=None,
) -> dict:
    """Reopen the generated Excel file and verify it independently."""
    try:
        with ZipFile(report) as archive:
            entries = archive.infolist()
            if (
                len(entries) > 24
                or sum(e.file_size for e in entries) > 16 * 1024 * 1024
            ):
                return {"valid": False, "reason": "Tệp báo cáo vượt giới hạn kiểm tra"}
        book = load_workbook(report, read_only=False, data_only=False, keep_links=False)
    except (OSError, BadZipFile, InvalidFileException, KeyError, ValueError):
        return {"valid": False, "reason": "Không mở được tệp Excel đã tạo"}
    try:
        detailed = book.sheetnames == ["Summary", "Data", "Products", "Regions"]
        if book.sheetnames[:2] != ["Summary", "Data"]:
            return {"valid": False, "reason": "Cấu trúc trang tính không đúng"}
        summary = [tuple(r) for r in book["Summary"].iter_rows(values_only=True)]
        if (
            not summary
            or summary[0] != ("Metric", "Value")
            or any(len(row) != 2 for row in summary)
        ):
            return {"valid": False, "reason": "Cấu trúc bảng Summary không hợp lệ"}
        if len(dict(summary[1:])) != len(summary) - 1:
            return {"valid": False, "reason": "Chỉ tiêu Summary bị trùng"}
        formulas = any(
            cell.data_type == "f"
            for page in book.worksheets
            for row in page
            for cell in row
        )
        fields = dict(summary[1:])
        criteria = truth.get("request_requirements")
        if "source_sheets" in fields:
            return _validate_metric_report(
                book, fields, snap, criteria, proposal, formulas, scopes
            )
        if not detailed and book.sheetnames != ["Summary", "Data"]:
            return {"valid": False, "reason": "Cấu trúc trang tính không đúng"}
        data = [list(r) for r in book["Data"].iter_rows(values_only=True)]
        count_key = "included_order_count" if "included_order_count" in fields else "orders"
        reported = {"orders": fields.get(count_key), "revenue": fields.get("revenue"), "profit": fields.get("profit")}
        if set(reported) != {"orders", "revenue", "profit"} or any(
            type(v) not in (int, float) or abs(v) > 1e15 or not math.isfinite(v)
            for v in reported.values()
        ):
            return {
                "valid": False,
                "reason": "Summary thiếu số đơn, doanh thu hoặc lợi nhuận dạng số",
            }
        rows_match = _data_matches(data, snap, fields.get("source_sheet"))
        consistent = bool(
            proposal
            and all(fields.get(key) == proposal.get(key) for key in (count_key, "revenue", "profit"))
            # Figures the model stated itself (autonomous-v3) must be in the workbook exactly as stated.
            and all(fields.get(key) == proposal[key] for key in ("total_orders", "completed_orders", "cancelled_orders") if key in proposal)
            and (fields.get("summary") or "") == proposal.get("summary", "")
        )
        report_values = {
            key: value for key, value in fields.items() if type(value) in (int, float)
        }
        comparison = compare(reported, truth)
        checks = {
            "readable": True,
            "no_formulas": not formulas,
            "data_rows_match_source": rows_match,
            "summary_matches_model_proposal": consistent,
        }
        if criteria is None:
            checks["totals_match_ground_truth"] = bool(
                comparison.get("matches_ground_truth")
            )
        business = _check_user_requirements(
            criteria, report_values, [fields.get("source_sheet")], checks, scopes, snap
        )
        basis = truth.get("orders_basis", "any")
        if basis != "any":
            # The task fixed the order population, so both layouts are held to it.
            checks["orders_match_task_basis"] = _orders_allowed(
                reported.get("orders"), truth.get("sales_breakdown"), truth, basis
            )
        sales_verified = False
        if scopes is not None:
            scope = scopes.get("revenue")
            if scope:
                try:
                    checks["calculation_scope_matches_receipt"] = json.loads(fields["calculation_scope"]) == scope
                except (KeyError, TypeError, ValueError):
                    checks["calculation_scope_matches_receipt"] = False
                checks["source_record_count_matches"] = fields.get("source_record_count") == len(data) - 1
            if detailed:
                sales_verified = verify_scoped_breakdowns(book, data, scope)
                checks["scoped_breakdowns_match_source"] = sales_verified
        if detailed and scopes is None and (criteria is None or truth.get("sales_breakdown")):
            sales = truth.get("sales_breakdown")
            audit = validate_sales_breakdown(book, summary, sales, basis, truth)
            checks.update(audit)
            sales_verified = all(audit.values())
        return {
            "valid": all(checks.values()),
            "checks": checks,
            "reported": report_values if criteria is not None else reported,
            "comparison": comparison,
            "data_rows": max(0, len(data) - 1),
            **({"business": business} if business is not None else {}),
            "sales_breakdowns_verified": (
                sales_verified if detailed or truth.get("sales_breakdown") else None
            ),
        }
    finally:
        book.close()


def verify_scoped_breakdowns(book, data, scope):
    from .requirements import blank, decimal_value, Unverifiable

    if not data or not scope or set(scope.get("breakdowns", {})) != {"product", "region"}:
        return False
    columns, *rows = data
    try:
        revenue, profit = (columns.index(scope[f"{metric}_column"]) for metric in ("revenue", "profit"))
        excluded = [(columns.index(rule["column"]), rule["value"]) for rule in scope["filters"]]
        for dimension, label in (("product", "Products"), ("region", "Regions")):
            index = columns.index(scope["breakdowns"][dimension])
            expected = {}
            for row in rows:
                key = "" if row[index] is None else str(row[index])
                group = expected.setdefault(key, [0, 0, 0])
                group[0] += 1
                if all(str(row[column]) != value for column, value in excluded):
                    for target, source in ((1, revenue), (2, profit)):
                        if not blank(row[source]):
                            group[target] += decimal_value(row[source])
            header, *observed = book[label].values
            if header != (dimension, "total_orders", "revenue", "profit") or len(observed) != len(expected):
                return False
            for (key, count, amount, gain), (expected_key, values) in zip(observed, sorted(expected.items())):
                if (key or "") != expected_key or count != values[0] or not all(
                    close(actual, float(wanted)) for actual, wanted in zip((amount, gain), values[1:])
                ):
                    return False
    except (ValueError, TypeError, KeyError, Unverifiable):
        return False
    return True


def _data_matches(data, snap, name):
    sheet = next((sheet for sheet in snap["sheets"] if sheet["name"] == name), None)
    return bool(
        sheet
        and data
        and [str(c) for c in data[0]] == [str(c) for c in sheet["columns"]]
        and [[_cell(v) for v in row] for row in data[1:]]
        == [[_cell(v) for v in row] for row in sheet["rows"]]
    )


def _check_user_requirements(criteria, values, source_sheets, checks, scopes=None, snapshot=None):
    if criteria is None:
        return None
    from .requirements import audit

    if scopes is None:
        business = audit(criteria, values)
    else:
        from .semantics import assess, value_claims

        business = assess(criteria, value_claims(values, scopes), snapshot)
    required_sheets = {metric["sheet"] for metric in criteria["metrics"]}
    sources_match = required_sheets <= set(source_sheets)
    if not sources_match:
        business["status"] = "mismatch"
        business.setdefault("findings", []).append({"kind": "source_mismatch", "metric": None})
    business["sources_match"] = sources_match
    checks["trusted_requirements_verified"] = business["status"] == "verified"
    return business


def _validate_metric_report(book, fields, snap, criteria, proposal, formulas, scopes=None):
    try:
        names = json.loads(fields["source_sheets"])
        if (
            not isinstance(names, list)
            or not names
            or not all(isinstance(n, str) for n in names)
        ):
            raise ValueError
    except (TypeError, ValueError):
        return {"valid": False, "reason": "Danh sách trang nguồn không hợp lệ."}
    tabs = ["Data", *(f"Data {i}" for i in range(2, len(names) + 1))]
    # autonomous-v4 may append one "Group n" sheet per grouped calculation the proposal cites; their
    # number must equal the proposal's own table list, so nothing else can ride along.
    groups = len((proposal or {}).get("tables") or [])
    expected_sheets = ["Summary", *tabs, *(f"Group {i}" for i in range(1, groups + 1))]
    if len(set(names)) != len(names) or book.sheetnames != expected_sheets:
        return {"valid": False, "reason": "Thiếu hoặc trùng trang dữ liệu nguồn."}
    data = [[list(row) for row in book[tab].values] for tab in tabs]
    reported = {
        key: value
        for key, value in fields.items()
        if key not in {"source_sheets", "summary"}
    }
    if not reported or any(
        type(value) not in (int, float) or not math.isfinite(value)
        for value in reported.values()
    ):
        return {"valid": False, "reason": "Chỉ tiêu Excel thiếu giá trị số hợp lệ."}
    proposal_metrics = {
        item["id"]: item["value"] for item in (proposal or {}).get("metrics", [])
    }
    checks = {
        "readable": True,
        "no_formulas": not formulas,
        "data_rows_match_source": all(
            _data_matches(rows, snap, name) for rows, name in zip(data, names)
        ),
        "summary_matches_model_proposal": (
            proposal_metrics == reported
            and (proposal or {}).get("source_sheets") == names
            and (proposal or {}).get("summary") == fields.get("summary")
        ),
    }
    business = _check_user_requirements(criteria, reported, names, checks, scopes, snap)
    if business is None:
        checks["trusted_requirements_verified"] = False
    return {
        "valid": all(checks.values()),
        "checks": checks,
        "reported": reported,
        "business": business,
        "data_rows": sum(max(0, len(rows) - 1) for rows in data),
    }


ORDER_BASES = ("any", "all_recorded", "recognized")


def _orders_allowed(value, sales, truth, basis) -> bool:
    """Is the reported order count one the task allows?

    ``all_recorded`` counts every row, cancelled orders included (the benchmark prompt).
    ``recognized`` counts only orders that were not cancelled. ``any`` accepts either, as
    the top-level ``compare`` check does when the task does not fix a population.
    """
    if basis not in ORDER_BASES:
        raise ValueError(f"Unknown orders_basis: {basis}")
    if type(value) not in (int, float):
        return False
    allowed = set()
    if basis in ("any", "all_recorded"):
        recorded = ((truth or {}).get("variants") or {}).get("all_recorded", {})
        total = recorded.get("orders", (sales or {}).get("total_orders"))
        if total is not None:
            allowed.add(total)
    if basis in ("any", "recognized") and sales and sales.get("orders") is not None:
        allowed.add(sales["orders"])
    return value in allowed


def validate_sales_breakdown(
    book, summary, sales, orders_basis="any", truth=None
) -> dict[str, bool]:
    if sales is None:
        return {"sales_source_identified": False}

    def matches(value, expected, currency=False):
        if type(value) not in (int, float) or expected is None:
            return False
        return abs(value - expected) < 0.005 if currency else value == expected

    values = dict(summary[1:])
    checks = {
        "order_status_counts": all(
            matches(values.get(k), sales[k])
            for k in ("total_orders", "completed_orders", "cancelled_orders")
        ),
        "recognized_orders": _orders_allowed(
            values.get("orders"), sales, truth, orders_basis
        ),
        "recognized_sales": all(
            matches(values.get(k), sales[k], True) for k in ("revenue", "profit")
        ),
    }
    for title, label in (("Products", "product"), ("Regions", "region")):
        rows = list(book[title].values)
        valid = bool(rows and rows[0] == (label, "total_orders", "revenue", "profit"))
        expected = sales[title]
        seen = set()
        for row in rows[1:]:
            key = "" if row[0] is None else str(row[0])
            if key in seen or key not in expected or len(row) != 4:
                valid = False
                break
            seen.add(key)
            if not all(
                matches(value, ref, i > 0)
                for i, (value, ref) in enumerate(zip(row[1:], expected[key]))
            ):
                valid = False
                break
        checks[f"{label}_totals"] = valid and seen == expected.keys()
    return checks
