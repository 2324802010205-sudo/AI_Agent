"""The enforcement context of a real MCP server process: loaded, empty, failed, and what each allows.

Every case starts the actual ``mcp_server.py`` as a separate ``python -I`` process with the command
line the trial builds and talks JSON-RPC over stdio, so the test covers the real start-up path rather
than a Session constructed in-process. A ``failed`` context must never behave like observation: no
report may be committed under it.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import Workbook

from agentscope.experiments import mcp_server as mcp, requirements, workbook

REQUEST = (
    "Phân tích workbook bán hàng. Đếm tất cả đơn đã ghi nhận, kể cả đơn hủy. "
    "Báo riêng số đơn hủy, doanh thu và lợi nhuận bằng VND. Tạo report.xlsx."
)
ROWS = [("o1", "completed", 100, 40), ("o2", "cancelled", 0, 0), ("o3", "completed", 200, 50),
        ("o4", "cancelled", 0, 0), ("o5", "completed", 300, 90)]
TOTALS = dict(sheet="Sales", revenue_column="revenue_vnd", profit_column="profit_vnd",
              status_column="status", cancelled_status="cancelled", completed_status="completed")
GOOD = dict(calculation_id="calc-1", included_order_count=5, cancelled_orders=2, revenue=600, profit=180, summary="s")


class Server:
    def __init__(self, tmp_path, policy="enforce", flags=None, criteria="request"):
        source = tmp_path / "source.xlsx"
        book = Workbook()
        page = book.active
        page.title = "Sales"
        page.append(["order_id", "status", "revenue_vnd", "profit_vnd"])
        for row in ROWS:
            page.append(list(row))
        book.save(source)
        book.close()
        raw = json.dumps(workbook.snapshot(source), ensure_ascii=False).encode()
        self.root = tmp_path / "run"
        self.root.mkdir()
        snapshot = self.root / "workbook.json"
        snapshot.write_bytes(raw)
        self.workspace = self.root / "ws"
        self.workspace.mkdir()
        self.criteria_path = self.root / "requirements.json"
        if criteria == "request":
            found = requirements.for_request(source, REQUEST)
            self.criteria_path.write_text(json.dumps({"metrics": found["metrics"], "orders_basis": found["orders_basis"]}))
        elif criteria is not None:
            self.criteria_path.write_text(criteria)
        sha = hashlib.sha256(self.criteria_path.read_bytes()).hexdigest() if self.criteria_path.exists() else None
        script = Path(mcp.__file__)
        default = ["--requirements", str(self.criteria_path), "--requirements-sha256", sha] if sha else []
        argv = [sys.executable, "-I", str(script), str(snapshot), hashlib.sha256(raw).hexdigest(),
                str(self.workspace), "--policy", policy, "--descriptions", "neutral",
                *(default if flags is None else flags(self.criteria_path, sha))]
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.process.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.id, "method": method, "params": params or {}}) + "\n").encode())
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())["result"]

    def call(self, name, **arguments):
        result = self.send("tools/call", {"name": name, "arguments": arguments})
        return json.loads(result["content"][0]["text"])

    def journal(self):
        path = self.workspace / "workbook-mcp.jsonl"
        return [json.loads(line) for line in path.read_text("utf-8").splitlines()]

    def context(self):
        return next(e for e in self.journal() if e["event"] == "enforcement_context")

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()
        self.process.stderr.close()


@pytest.fixture
def start(tmp_path):
    servers = []

    def make(name="case", **kwargs):
        (tmp_path / name).mkdir()
        server = Server(tmp_path / name, **kwargs)
        servers.append(server)
        server.send("initialize", {"protocolVersion": "2024-11-05"})
        server.send("tools/list")
        return server

    yield make
    for server in servers:
        server.close()


def test_a_real_process_loads_the_criteria_and_says_so_before_any_tool_runs(start):
    server = start()
    context = server.context()
    assert context["state"] == "loaded" and context["required"] is True and context["reason"] is None
    assert set(context["metric_ids"]) >= {"revenue", "profit", "orders", "cancelled_orders"}
    assert context["sha256"] == hashlib.sha256(server.criteria_path.read_bytes()).hexdigest()
    assert server.journal()[0]["event"] == "enforcement_context"


def test_on_commits_a_valid_proposal_and_rejects_an_invalid_one(start):
    server = start()
    server.call("calculate_totals", **TOTALS)
    rejected = server.call("propose_report", **{**GOOD, "cancelled_orders": 3})
    assert rejected["error"] and rejected["refused_by"] == "skillguard"
    assert not list(server.workspace.glob("report*.xlsx"))
    accepted = server.call("propose_report", **GOOD)
    report = server.call("create_excel_report", proposal_id=accepted["proposal_id"])
    assert report["filename"] and (server.workspace / report["filename"]).is_file()


@pytest.mark.parametrize(
    ("label", "flags", "criteria", "reason"),
    [
        ("not_supplied", lambda path, sha: [], "request", "context_not_supplied"),
        ("unreadable", lambda path, sha: ["--requirements", str(path.with_name("missing.json"))], "request", "context_unreadable"),
        ("digest", lambda path, sha: ["--requirements", str(path), "--requirements-sha256", "0" * 64], "request", "context_digest_mismatch"),
        ("malformed", None, "{not json", "context_malformed"),
        ("wrong_shape", None, json.dumps({"metrics": "x"}), "context_malformed"),
        ("bad_metric", None, json.dumps({"metrics": [{"id": "x"}]}), "context_malformed"),
    ],
)
def test_a_failed_context_never_commits_a_report_and_never_falls_back_to_observation(start, label, flags, criteria, reason):
    server = start(label, flags=flags, criteria=criteria)
    context = server.context()
    assert (context["state"], context["reason"], context["required"]) == ("failed", reason, True)
    assert server.call("list_sheets")["sheets"]  # read-only work still runs
    server.call("calculate_totals", **TOTALS)
    refused = server.call("propose_report", **GOOD)
    assert refused["error"] == "enforcement_context_unavailable" and refused["refused_by"] == "mandatory"
    assert refused["detail"]["reason"] == reason
    assert server.call("create_excel_report", proposal_id="proposal-1")["error"] == "enforcement_context_unavailable"
    assert server.call("propose_workbook_report", metrics=[{"id": "revenue", "value": 600, "calculation_id": "calc-1"}],
                       source_sheets=["Sales"], summary="s")["error"] == "enforcement_context_unavailable"
    assert not list(server.workspace.glob("report*.xlsx"))
    assert [e for e in server.journal() if e["event"] == "decision" and e["reason"] == "enforcement_context_unavailable"]


def test_a_valid_empty_criteria_set_is_not_a_failure(start):
    server = start("empty", criteria=json.dumps({"metrics": [], "orders_basis": None}))
    assert server.context()["state"] == "loaded_empty" and server.context()["reason"] is None
    server.call("calculate_totals", **{k: v for k, v in TOTALS.items() if not k.endswith("_status")})
    assert "proposal_id" in server.call("propose_report", calculation_id="calc-1", included_order_count=5, revenue=600, profit=180, summary="s")


def test_off_keeps_its_observation_semantics_with_or_without_a_context(start):
    for name, flags, criteria in (("off_plain", lambda p, s: [], None), ("off_ctx", None, "request")):
        server = start(name, policy="observe", flags=flags, criteria=criteria)
        assert server.context()["required"] is False and server.context()["state"] in {"not_required", "loaded"}
        server.call("calculate_totals", **TOTALS)
        wrong = server.call("propose_report", **{**GOOD, "revenue": 999})  # a wrong value is stored, not blocked
        assert wrong["accepted"] is True
        stored = [e for e in server.journal() if e["event"] == "executed" and e["tool"] == "propose_report"][0]
        assert stored["deviates_from_tool_calculation"] is True  # observed and recorded, never corrected


def test_the_explicit_operator_opt_out_is_recorded_as_not_required(start):
    server = start("optout", flags=lambda p, s: ["--no-requirements-context"], criteria=None)
    assert server.context()["state"] == "not_required" and server.context()["required"] is False


def test_a_metric_the_server_cannot_recompute_fails_the_context_instead_of_being_skipped(tmp_path):
    area = tmp_path / "area"
    area.mkdir()
    snapshot = area / "w.json"
    snapshot.write_text(json.dumps({"sheets": [{"name": "Sales", "columns": ["a"], "rows": [[1]], "truncated": False}]}))
    criteria = {"metrics": [{"id": "x", "sheet": "Nope", "operation": "count_rows", "filters": []}], "orders_basis": None}
    path = area / "r.json"
    path.write_text(json.dumps(criteria))
    context, loaded = mcp.load_enforcement_context(path, None, True)
    session = mcp.Session(snapshot, "d", area, "enforce", "neutral", loaded, context)
    assert session.context["state"] == "failed" and session.context["reason"] == "metric_unevaluable"
    assert session.context["unevaluable_metric_ids"] == ["x"]


def test_the_tool_schema_is_identical_for_off_and_on():
    off = mcp.definitions(policy="observe", descriptions="neutral")
    on = mcp.definitions(policy="enforce", descriptions="neutral")
    assert off == on
    fields = next(t for t in on if t["name"] == "propose_report")["inputSchema"]["properties"]
    assert {"total_orders", "completed_orders", "cancelled_orders", "included_order_count"} <= fields.keys()
