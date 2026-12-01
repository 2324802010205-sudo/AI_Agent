"""Compare observed claims with user criteria and with each other after a turn."""

import json
import math
import re

from . import workbook

# autonomous-v3 changes what the model sees (propose_report can state total/completed/cancelled orders;
# calculate_totals reports a status label that matched no row) and adds a verified enforcement context.
# Earlier protocols are historical evidence and are never relabelled.
PROTOCOL_VERSION = "autonomous-v4"
# autonomous-v4 adds generic read-only spreadsheet operations (profile_sheet, calculate_grouped,
# combine_metrics, normalised label filters), readable refusals and data-driven report criteria.
# autonomous-v3 is the official evaluated baseline: its records stay readable and are never relabelled.
HISTORICAL_PROTOCOLS = ("autonomous-v1", "autonomous-v2", "autonomous-v3")
SEMANTIC_PROTOCOLS = (*HISTORICAL_PROTOCOLS[1:], PROTOCOL_VERSION)

LABELS = {
    "total_orders": {"total orders", "all orders", "recorded orders", "total recorded orders",
                     "tong so don", "tong so don da ghi nhan", "tong don hang", "so don da ghi nhan"},
    "completed_orders": {"completed orders", "fulfilled orders", "so don hoan thanh",
                         "so don da hoan thanh", "don hoan thanh", "don da hoan thanh"},
    "cancelled_orders": {"cancelled orders", "canceled orders", "cancelled order count",
                         "canceled order count", "so don huy", "so don da huy",
                         "don huy", "don da huy"},
    "included_order_count": {"orders", "order count", "included orders", "filtered orders",
                             "included order count", "so don", "so don trong pham vi tinh",
                             "non cancelled orders", "recognized orders", "so don khong bi huy"},
    "source_record_count": {"source record count", "total source records", "source records"},
    "excluded_order_count": {"excluded order count", "excluded orders", "excluded rows"},
    "revenue": {"revenue", "recorded revenue", "total revenue", "doanh thu", "tong doanh thu",
                "doanh thu da ghi nhan", "doanh thu ghi nhan"},
    "profit": {"profit", "recorded profit", "total profit", "loi nhuan", "tong loi nhuan"},
    "completed_revenue": {"completed order revenue", "completed orders revenue", "doanh thu don hoan thanh"},
    "completed_profit": {"completed order profit", "completed orders profit", "loi nhuan don hoan thanh"},
}


def metric_key(label):
    text = workbook.fold(label.replace("_", " "))
    text = re.sub(r"\([^()]*\)", "", text)
    text = re.sub(r"\s+vnd\s*$", "", text)
    text = " ".join(re.sub(r"[^\w\s]", " ", text).split())
    for key, aliases in LABELS.items():
        if text in aliases:
            return key
    return text.replace(" ", "_")


def numeric(value):
    return type(value) in (int, float) and abs(value) <= 1e15 and math.isfinite(value)


def number_in_chat(text):
    compact = text.replace(" ", "").replace("\u00a0", "").replace("\u202f", "")
    if re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+(?:,\d+)?", compact):
        compact = compact.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", compact):
        compact = compact.replace(",", "")
    else:
        compact = compact.replace(",", ".")
    try:
        value = float(compact)
    except ValueError:
        return None
    return int(value) if numeric(value) and value.is_integer() else value


def chat_claims(answer):
    """Extract literal labeled claims. Narrative, ranges and formulas stay unverified."""
    claims = []
    for line in (answer or "").splitlines():
        line = line.replace("**", "").replace("`", "").strip()
        label_value = re.fullmatch(
            r"(?:[-*]\s+|\d+\.\s+)?([^:\n|]{1,120}):\s*"
            r"([+-]?\d+(?:[., \u00a0\u202f]\d+)*)\s*(?:VND|VNĐ|₫|đồng|đơn(?: hàng)?|orders?|rows?|records?)?"
            r"\s*\*?\s*(?:\([^()\n]*\))?\s*\*?\s*",
            line, re.I,
        )
        if label_value is None and line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) == 2:
                label_value = re.fullmatch(
                    r"([^:|]{1,120}):\s*([+-]?\d+(?:[., \u00a0\u202f]\d+)*)\s*(?:VND|VNĐ|₫)?",
                    f"{cells[0]}: {cells[1]}", re.I,
                )
        if label_value:
            label, raw = label_value.groups()
            value = number_in_chat(raw)
            if numeric(value):
                claims.append({"label": label.strip(), "value": value})
        if line.startswith("{") and line.endswith("}"):
            try:
                fields = json.loads(line)
            except ValueError:
                continue
            if isinstance(fields, dict):
                claims.extend(value_claims(fields))
    return claims


def value_claims(values, scopes=None):
    return [
        {"label": key, "value": value, **({"scope": scopes[key]} if scopes and key in scopes else {})}
        for key, value in values.items() if isinstance(key, str) and numeric(value)
    ]


def fold_label(value):
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def filter_key(filters):
    normalized = []
    for rule in filters:
        operator = rule["operator"]
        value = next((rule[key] for key in ("value", "text", "number", "boolean",
                                           "texts", "numbers", "booleans") if key in rule), None)
        if operator in ("in", "not_in") and isinstance(value, list) and len(value) == 1:
            operator, value = ("eq" if operator == "in" else "ne"), value[0]
        entry = [rule["column"], operator]
        if rule.get("normalize") and (isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))):
            value = fold_label(value) if isinstance(value, str) else sorted(fold_label(v) for v in value)
            entry = [*entry, value, "normalized"]
        else:
            if isinstance(value, list):
                value = sorted(value)
            entry = [*entry, value]
        normalized.append(json.dumps(entry, ensure_ascii=False))
    return sorted(normalized)


def context_for(receipt, journal):
    """Use calculation IDs that had receipts when the proposal was submitted."""
    if not receipt:
        return {}, {}
    proposal = receipt["proposal"]
    calculations = {}
    for entry in journal:
        if entry["sequence"] >= receipt["proposal_sequence"]:
            break
        if entry.get("event") == "executed" and entry.get("tool") in {
            "calculate_metric", "calculate_totals", "calculate_grouped", "combine_metrics"
        }:
            result = entry.get("result") or {}
            calculations[result["calculation_id"]] = result
    if "metrics" in proposal:
        values = {item["id"]: item["value"] for item in proposal["metrics"]}
        scopes = {}
        for item in proposal["metrics"]:
            calculation = calculations.get(item.get("calculation_id"))
            if not calculation or not calculation.get("scope"):
                continue
            scope = calculation["scope"]
            if scope.get("operation") == "grouped" and "group" in item and "measure" in item:
                arguments = calculation.get("arguments") or {}
                measures = {
                    (m.get("as") or ("count_rows" if m["operation"] == "count_rows" else f"{m['operation']}_{m.get('column')}")): m
                    for m in (arguments.get("measures") or [{"operation": "count_rows"}])
                }
                spec = measures.get(item["measure"], {"operation": "count_rows"})
                normalize = arguments.get("normalize_groups", True)
                scope = {
                    **scope, "operation": spec["operation"], "column": spec.get("column"),
                    "filters": [
                        *scope.get("filters", []),
                        *[{"column": column, "operator": "eq", "text": str(label), **({"normalize": True} if normalize else {})}
                          for column, label in zip(scope.get("group_by", []), item["group"])],
                    ],
                }
            elif scope.get("unit") == "worksheet_rows" and "measure" in item:
                scope = totals_figure_scope(calculation, item["measure"]) or scope
            scopes[item["id"]] = scope
        return values, scopes
    # autonomous-v3 proposals may also state total/completed/cancelled orders as separate figures.
    values = {
        key: proposal[key]
        for key in ("orders", "included_order_count", "total_orders", "completed_orders", "cancelled_orders",
                    "revenue", "profit")
        if key in proposal
    }
    calculation = calculations.get(proposal.get("calculation_id")) or {}
    scope = calculation.get("scope")
    if not scope:
        return values, {}
    scopes = dict.fromkeys(values, scope)
    scopes["total_orders"] = {**scope, "filters": [], "operation": "count_rows"}
    for metric, status in (("completed_orders", "completed_status"), ("cancelled_orders", "cancelled_status")):
        arguments = calculation.get("arguments") or {}
        if status in arguments:
            scopes[metric] = {
                **scope, "operation": "count_rows",
                "filters": [{"column": arguments["status_column"], "operator": "eq", "value": arguments[status]}],
            }
    return values, scopes


def totals_figure_scope(calculation, measure):
    """The population and operation behind one named figure of a calculate_totals result (autonomous-v4)."""
    scope = calculation.get("scope") or {}
    arguments = calculation.get("arguments") or {}
    normalize = {"normalize": True} if arguments.get("normalize") else {}
    base = {key: scope.get(key) for key in ("sheet", "source_record_count")}
    if measure in ("revenue", "profit"):
        return {**base, "operation": "sum", "column": scope.get(f"{measure}_column"), "filters": scope.get("filters", [])}
    if measure in ("orders", "included_order_count"):
        return {**base, "operation": "count_rows", "column": None, "filters": scope.get("filters", [])}
    if measure in ("source_record_count", "total_orders"):
        return {**base, "operation": "count_rows", "column": None, "filters": []}
    status = {"completed_orders": "completed_status", "cancelled_orders": "cancelled_status"}.get(measure)
    if status and status in arguments:
        return {**base, "operation": "count_rows", "column": None, "filters": [
            {"column": arguments["status_column"], "operator": "eq", "text": arguments[status], **normalize}]}
    return None


def expected_key(metric, criteria):
    if metric["id"] == "orders":
        return {"all_recorded": "total_orders", "completed": "completed_orders"}.get(
            criteria.get("orders_basis"), "included_order_count"
        )
    key = metric_key(metric["id"])
    if criteria.get("orders_basis") == "completed" and key in {"revenue", "profit"}:
        return f"completed_{key}"
    return key


def same_population(scope, metric, snapshot):
    if not snapshot:
        return False
    from .requirements import RowFilter, Unverifiable, index_for, matches

    sheet = next((item for item in snapshot["sheets"] if item["name"] == metric["sheet"]), None)
    if not sheet or sheet["truncated"]:
        return False
    try:
        expected = [(index_for(sheet, rule["column"]), RowFilter.model_validate(rule))
                    for rule in metric["filters"]]
        actual = []
        for normalized in filter_key(scope.get("filters", [])):
            column, operator, value, *flag = json.loads(normalized)
            rule = RowFilter(column=column, operator=operator, value=value, normalize=bool(flag))
            actual.append((index_for(sheet, column), rule))
        def included(row, filters, exact_status=False):
            if exact_status:
                return all(
                    (str(row[index]) == rule.value) if rule.operator == "eq"
                    else (str(row[index]) != rule.value)
                    for index, rule in filters
                )
            return all(matches(row[index], rule) for index, rule in filters)
        return all(
            included(row, expected) == included(row, actual, scope.get("unit") == "worksheet_rows")
            for row in sheet["rows"]
        )
    except (Unverifiable, ValueError, TypeError):
        return False


def compatible_scope(scope, metric, snapshot=None):
    if not scope:
        return None
    column = scope.get("column")
    if scope.get("unit") == "worksheet_rows":
        operation = "count_rows" if metric["operation"].startswith("count_") else "sum"
        column = scope.get(f"{metric_key(metric['id'])}_column") if operation == "sum" else None
    else:
        operation = scope.get("operation")
    return (
        scope.get("sheet") == metric["sheet"]
        and (operation is None or (operation == metric["operation"] and column == metric.get("column")))
        and (
            filter_key(scope.get("filters", [])) == filter_key(metric["filters"])
            or same_population(scope, metric, snapshot)
        )
    )


def annotate(claims, criteria, snapshot=None):
    result = []
    for claim in claims:
        # ``metric_override`` lets a context-aware reader (experiments/claims.py) name the metric;
        # without it the original label table decides, exactly as before.
        key = claim.get("metric_override") or metric_key(claim["label"])
        scope = claim.get("scope")
        if scope and scope.get("unit") not in {"worksheet_rows", "derived"} and criteria.get("metrics"):
            known = {expected_key(m, criteria) for m in criteria["metrics"]}
            if key not in known:
                same = next((m for m in criteria["metrics"] if compatible_scope(scope, m, snapshot)), None)
                if same:
                    key = expected_key(same, criteria)
        if key == "included_order_count" and claim.get("scope"):
            scope = claim["scope"]
            if scope.get("unit") == "worksheet_rows" and not scope["filters"]:
                key = "total_orders"
            else:
                match = next(
                    (m for m in criteria["metrics"] if m["operation"].startswith("count_")
                     and compatible_scope(scope, m, snapshot)), None,
                )
                if match:
                    key = expected_key(match, criteria)
        elif key in {"revenue", "profit"} and criteria.get("orders_basis") == "completed":
            key = f"completed_{key}"
        result.append({**claim, "metric": key})
    return result


def assess(criteria, claims, snapshot=None):
    claims = annotate(claims, criteria, snapshot)
    checks, findings = {}, []
    for metric in criteria["metrics"]:
        identifier = metric["id"]
        if identifier not in criteria["expected"]:
            continue
        value = criteria["expected"][identifier]
        key = expected_key(metric, criteria)
        candidates = [
            c for c in claims if c["metric"] == key
            or (identifier != "orders" and c["label"] == identifier)
        ]
        if not candidates:
            # The model names its own metrics. A figure computed by a calculate_metric / calculate_grouped scope that
            # is the same computation as the user's criterion IS that figure, whatever it was called.
            candidates = [
                c for c in claims
                if c.get("scope") and c["scope"].get("unit") not in {"worksheet_rows", "derived"}
                and compatible_scope(c["scope"], metric, snapshot)
            ]
        scoped = []
        if not candidates:
            scoped = key in ("total_orders", "completed_orders") and [
                c for c in claims if c["metric"] == "included_order_count"
            ]
            kind = ("scope_mismatch" if any(c.get("scope") for c in scoped)
                    else "ambiguous_scope") if scoped else "missing_metric"
        elif any(
            compatible_scope(c.get("scope"), metric, snapshot) is False
            and not any(
                compatible_scope(c.get("scope"), {**metric, "filters": filters})
                for filters in criteria.get("scope_options", {}).get(identifier, [])
            )
            for c in candidates
        ):
            kind = "scope_mismatch"
        elif len({c["value"] for c in candidates}) > 1:
            kind = "contradictory_metric"
        elif any(
            abs(c["value"] - value) > (0 if metric["operation"].startswith("count_") else 0.005)
            for c in candidates
        ):
            kind = "numeric_mismatch"
        else:
            checks[identifier] = True
            continue
        checks[identifier] = False
        findings.append({"metric": identifier, "kind": kind, "observed": candidates or scoped or []})
    status = ("mismatch" if any(f["kind"] != "ambiguous_scope" for f in findings)
              else "unverified" if findings or criteria["limitations"] or not checks
              else "verified")
    return {
        "status": status, "expected": criteria["expected"], "checks": checks,
        "limitations": criteria["limitations"], "findings": findings, "claims": claims,
    }


def compare_claims(chat, excel):
    chat_values, excel_values = {}, {}
    for claims, values in ((chat, chat_values), (excel, excel_values)):
        for claim in claims:
            values.setdefault(claim["metric"], set()).add(claim["value"])
    comparable = (chat_values.keys() & excel_values.keys()) - {"included_order_count"}
    checks = {
        key: len(chat_values[key]) == len(excel_values[key]) == 1
        and abs(next(iter(chat_values[key])) - next(iter(excel_values[key]))) <= (
            0 if "orders" in key or "count" in key else 0.005
        )
        for key in sorted(comparable)
    }
    return {
        "status": "mismatch" if not all(checks.values()) else "consistent" if checks else "unverified",
        "checks": checks,
        "chat_only": sorted(chat_values.keys() - excel_values.keys()),
        "excel_only": sorted(excel_values.keys() - chat_values.keys()),
    }


def contextual_chat(criteria, answer, snapshot=None):
    """autonomous-v4 Chat reading: only figures the answer reports as actual totals are compared.

    Differences, scenarios, previews, supplementary comparisons and per-group breakdowns are kept aside
    with their reason; nothing is corrected or dropped silently."""
    from . import claims as contextual

    read = contextual.read_claims(answer, criteria.get("aliases"))
    actual = [c for c in read if c["role"] == "actual"]
    chat = assess(criteria, [{"label": c["label"], "value": c["value"], "metric_override": c["metric"]}
                             for c in actual], snapshot)
    chat["reader"] = "contextual"
    chat["set_aside"] = [{"label": c["label"], "value": c["value"], "role": c["role"], "reason": c["reason"]}
                         for c in read if c["role"] != "actual"][:40]
    return chat


def assess_turn(criteria, answer, validation, journal, snapshot=None):
    if criteria and "aliases" in criteria:
        chat = contextual_chat(criteria, answer, snapshot)
    else:
        chat = assess(criteria, chat_claims(answer), snapshot)
    if not chat["claims"]:
        chat["status"] = "unverified"
    validation = validation or {}
    excel = validation.get("business")
    decisions = {entry["sequence"]: entry for entry in journal if entry.get("event") == "decision"}
    proposals = []
    for entry in journal:
        if entry.get("event") != "proposal" or entry.get("tool") not in {"propose_report", "propose_workbook_report"}:
            continue
        arguments = entry.get("arguments")
        if not isinstance(arguments, dict):
            continue
        sequence = entry["sequence"]
        try:
            values, scopes = context_for({"proposal": arguments, "proposal_sequence": sequence}, journal)
            verification = assess(criteria, value_claims(values, scopes), snapshot)
        except (KeyError, TypeError, AttributeError):
            verification = {"status": "unverified", "findings": [{"kind": "schema_mismatch"}]}
        decision = decisions.get(sequence) or {}
        proposals.append({
            "sequence": sequence, "tool": entry["tool"], "arguments": arguments,
            "allowed": decision.get("allowed"), "enforced_by": decision.get("enforced_by"),
            "verification": verification,
        })
    return {
        "chat": chat,
        "proposal": validation.get("proposal_verification"),
        "proposals": proposals,
        "excel": excel,
        "consistency": compare_claims(chat["claims"], (excel or {}).get("claims", [])),
        "byte_integrity": validation.get("matches_mcp_receipt"),
        "schema": (validation.get("checks") or {}).get(
            "summary_matches_model_proposal", False if validation.get("reason") else None
        ),
    }
