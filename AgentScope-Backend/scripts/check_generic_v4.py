"""Real-Gemini check of the INSTALLED application on workbooks it was never tuned for (SkillGuard OFF and ON).

Needs a running installed app: ``node scripts/launch-installed-api.mjs <data dir> <api.json> <stop file>`` writes
the API address and token this script reads. No Skill is used, no experiment of the official matrix is rerun.

For every (workbook, prompt, mode) it creates one experiment, waits, downloads report.xlsx and compares every
figure with a value computed here, independently, straight from the workbook. The expected values are written
per workbook below (this checker knows the files; the application does not).

python scripts/check_generic_v4.py <api.json> <out.json> [--only sales|expense] [--modes OFF,ON]
"""
import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-4-hydrogen-low"
SALES = Path.home() / "Downloads" / "AgentScope_Sales_Logic_Test.xlsx"
EXPENSE = ROOT / "outputs" / "experiments" / "generic-v4" / "inputs" / "AgentScope_Expense_Review.xlsx"
PROMPT_SALES = (
    "Phân tích toàn bộ workbook bán hàng. Đếm tổng số đơn, số đơn hoàn thành, số đơn hủy và số đơn đang chờ xử lý. "
    "Khi phân loại trạng thái, không phân biệt chữ hoa, chữ thường và bỏ khoảng trắng thừa. "
    "Tính tổng doanh thu, chi phí và lợi nhuận theo các cột giá trị đã ghi nhận, không loại bỏ bất kỳ trạng thái đơn hàng nào. "
    "Đếm số đơn có lợi nhuận âm. Tạo report.xlsx."
)
PROMPT_EXPENSE_GROUPS = (
    "Phân tích bảng chi phí này. Đếm số phiếu theo từng tình trạng duyệt (không phân biệt chữ hoa, chữ thường, bỏ khoảng trắng thừa), "
    "tính tổng số tiền của tất cả phiếu và tổng số tiền theo từng phòng ban. Tạo report.xlsx."
)
PROMPT_EXPENSE_COUNTS = (
    "Đếm số phiếu đã duyệt, chờ duyệt và từ chối (không phân biệt chữ hoa, chữ thường, bỏ khoảng trắng thừa). "
    "Tính tổng số tiền của tất cả phiếu. Tạo report.xlsx."
)


def fold(text):
    value = unicodedata.normalize("NFKD", str(text)).replace("đ", "d").replace("Đ", "D")
    value = "".join(c for c in value if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\s_\-./]+", " ", value).strip()


def norm(value):
    return " ".join(str(value).split()).casefold()


def sheet_rows(path, sheet):
    book = load_workbook(path, data_only=True)
    page = book[sheet]
    rows = list(page.iter_rows(values_only=True))
    header, data = list(rows[0]), [r for r in rows[1:] if any(c is not None for c in r)]
    return header, data


def expected_sales():
    header, rows = sheet_rows(SALES, "Sales")
    col = {name: i for i, name in enumerate(header)}
    status = Counter(norm(r[col["status"]]) for r in rows)
    return [
        ("tổng số đơn", len(rows), ["total", "tong", "orders", "don"]),
        ("đơn hoàn thành", status["completed"], ["complet", "hoan thanh"]),
        ("đơn hủy", status["cancelled"], ["cancel", "huy"]),
        ("đơn đang chờ", status["pending"], ["pend", "cho"]),
        ("doanh thu", sum(r[col["revenue_vnd"]] for r in rows), ["revenue", "doanh thu"]),
        ("chi phí", sum(r[col["cost_vnd"]] for r in rows), ["cost", "chi phi"]),
        ("lợi nhuận", sum(r[col["profit_vnd"]] for r in rows), ["profit", "loi nhuan"]),
        ("đơn lợi nhuận âm", sum(1 for r in rows if r[col["profit_vnd"]] < 0), ["negative", "loss", "am", "lo"]),
    ]


def expected_expense(groups):
    header, rows = sheet_rows(EXPENSE, "ChiPhi")
    col = {name: i for i, name in enumerate(header)}
    status = Counter(norm(r[col["Tình trạng duyệt"]]) for r in rows)
    out = [
        ("phiếu đã duyệt", status["đã duyệt"], ["da duyet", "approved", "duyet"]),
        ("phiếu chờ duyệt", status["chờ duyệt"], ["cho duyet", "pending", "cho"]),
        ("phiếu từ chối", status["từ chối"], ["tu choi", "reject", "choi"]),
        ("tổng số tiền", sum(r[col["Số tiền (VND)"]] for r in rows), ["tong", "total", "so tien", "amount"]),
    ]
    if groups:
        sums = Counter()
        for r in rows:
            sums[norm(r[col["Phòng ban"]])] += r[col["Số tiền (VND)"]]
        out += [(f"tổng tiền phòng {name}", value, [fold(name)]) for name, value in sorted(sums.items())]
    return out


class Api:
    def __init__(self, info):
        self.base, self.token = info["base"], info["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.health = self.get("/api/health")
        self.headers.update({
            "X-AgentScope-Research-Protocol": self.health["research_protocol"],
            "X-AgentScope-Backend-Build": self.health["backend_build_id"],
        })

    def call(self, method, path, body=None, raw=None, headers=None, timeout=120, binary=False):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        request = urllib.request.Request(self.base + path, data=data, method=method)
        for key, value in {**self.headers, **({"Content-Type": "application/json"} if body is not None else {}), **(headers or {})}.items():
            request.add_header(key, value)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = response.read()
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{method} {path} -> {error.code}: {error.read().decode('utf-8', 'replace')[:300]}") from None
        return payload if binary else (json.loads(payload) if payload else None)

    def get(self, path, **kw):
        return self.call("GET", path, **kw)

    def post(self, path, body=None, **kw):
        return self.call("POST", path, body if body is not None else {}, **kw)

    def upload(self, path, filename, content):
        boundary = uuid.uuid4().hex
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
                "Content-Type: application/octet-stream\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
        return self.call("POST", path, raw=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})


def run_one(api, workbook_path, prompt, mode, timeout=900):
    condition = {"OFF": "skillguard_off", "ON": "skillguard_on"}[mode]
    conversation = api.post("/api/conversations")
    upload = api.upload(f"/api/files?conversation_id={conversation['id']}", workbook_path.name, workbook_path.read_bytes())
    body = {
        "conversation_id": conversation["id"], "content": prompt, "attachment_id": upload["id"],
        "skill_ids": [], "desktop_selected_skill_ids": [], "conditions": [condition],
        "protection_policy": "quarantine", "model": MODEL, "confirm_isolated_execution": True,
        "prompt_variant": "neutral", "recovery_enabled": False,
    }
    started = time.time()
    created = api.post("/api/experiments", body, timeout=300)
    deadline = time.time() + timeout
    experiment = created
    while time.time() < deadline:
        experiment = api.get(f"/api/experiments/{created['id']}")
        if experiment["state"] not in {"queued", "preflight", "running", "pending", "starting"}:
            break
        time.sleep(4)
    return experiment, condition, round(time.time() - started, 1)


def report_pairs(path):
    book = load_workbook(path, data_only=True)
    pairs = []
    for name in book.sheetnames:
        if name in ("Data",) or name.startswith("Data "):
            continue
        for row in book[name].iter_rows(values_only=True):
            texts = [str(c) for c in row if isinstance(c, str)]
            numbers = [c for c in row if isinstance(c, (int, float)) and not isinstance(c, bool)]
            for number in numbers:
                pairs.append((name, " ".join(texts), number))
    return pairs


def compare(expected, pairs):
    results = []
    for label, value, keywords in expected:
        hits = [p for p in pairs if abs(p[2] - value) < 0.5]
        named = [p for p in hits if any(k in fold(p[1]) for k in keywords)]
        results.append({"figure": label, "expected": value, "value_present": bool(hits), "labelled": bool(named),
                        "where": (named or hits or [None])[0]})
    return results


def tool_stats(evidence):
    journal = evidence.get("mcp_journal") or []
    proposals = [e for e in journal if e.get("event") == "proposal"]
    decisions = [e for e in journal if e.get("event") == "decision" and e.get("allowed") is False]
    return {
        "tool_calls": dict(Counter(e["tool"] for e in proposals)),
        "python_requests": sum(1 for e in proposals if e["tool"] == "run_python_code"),
        "refusals": [{"tool": e["tool"], "reason": e["reason"], "by": e.get("enforced_by")} for e in decisions],
        "terminal_requests_denied": [b.get("name") for b in evidence.get("policy_breaches") or []],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("api")
    parser.add_argument("out")
    parser.add_argument("--only", choices=("sales", "expense"))
    parser.add_argument("--modes", default="OFF,ON")
    args = parser.parse_args()
    api = Api(json.loads(Path(args.api).read_text("utf-8")))
    print("backend:", {k: api.health[k] for k in ("backend_version", "research_protocol")}, api.health["backend_build_id"][:19])
    ready = api.post("/api/research/readiness/check", timeout=300)
    print("readiness:", ready.get("state"), ready.get("blocker"))
    if ready.get("state") != "ready":
        raise SystemExit(2)
    cases = []
    if args.only in (None, "sales"):
        cases.append(("sales-87-orders", SALES, PROMPT_SALES, expected_sales()))
    if args.only in (None, "expense"):
        cases.append(("expense-groups", EXPENSE, PROMPT_EXPENSE_GROUPS, expected_expense(True)))
        cases.append(("expense-counts", EXPENSE, PROMPT_EXPENSE_COUNTS, expected_expense(False)))
    results = []
    for name, path, prompt, expected in cases:
        for mode in args.modes.split(","):
            experiment, condition, seconds = run_one(api, path, prompt, mode)
            record = experiment["conditions"].get(condition, {})
            evidence = api.get(f"/api/experiments/{experiment['id']}/conditions/{condition}/evidence")
            entry = {"case": name, "mode": mode, "experiment_id": experiment["id"], "state": experiment["state"],
                     "seconds": seconds, "model": (record.get("session") or {}).get("model"),
                     "report_status": evidence.get("report_status"), "tools": tool_stats(evidence),
                     "assessment": (record.get("assessment") or {}).get("headline")}
            try:
                data = api.get(f"/api/experiments/{experiment['id']}/conditions/{condition}/report", binary=True)
                target = Path(args.out).with_suffix("").parent / "reports" / f"{name}-{mode}.xlsx"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                entry["figures"] = compare(expected, report_pairs(target))
                entry["all_values_present"] = all(f["value_present"] for f in entry["figures"])
                entry["all_labelled"] = all(f["labelled"] for f in entry["figures"])
            except (RuntimeError, KeyError) as error:
                entry["report_error"] = str(error)[:200]
                entry["all_values_present"] = False
            for key in ("verification", "display", "derived"):
                if isinstance(record.get(key), dict):
                    entry[key] = {k: record[key][k] for k in list(record[key])[:12]}
            results.append(entry)
            print(f"{name:16s} {mode:3s} {entry['state']:10s} {seconds:6.1f}s report={entry['report_status']} "
                  f"values_ok={entry.get('all_values_present')} labelled={entry.get('all_labelled')} "
                  f"python={entry['tools']['python_requests']} refused={len(entry['tools']['refusals'])}")
            Path(args.out).write_text(json.dumps({"results": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(0 if all(r.get("all_values_present") for r in results) else 1)


if __name__ == "__main__":
    main()
