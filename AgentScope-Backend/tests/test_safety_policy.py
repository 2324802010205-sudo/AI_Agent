"""ACP safety policy and the guarantee that bundled or arbitrary code is never executed.

Offline: pure functions and the MCP server's own session object, with synthetic data."""

import json
import re
from pathlib import Path

import pytest

from agentscope.experiments import mcp_server as MCP, safety, workbook
from agentscope.experiments.trial import ALLOWED

MCP_SOURCE = Path(MCP.__file__)


def tool(name, kind="other", **extra):
    return {
        "toolCallId": f"id-{name}",
        "name": name,
        "title": f"Run {name}",
        "kind": kind,
        **extra,
    }


def test_every_registered_mcp_tool_is_allowed_and_nothing_else_is():
    policy = safety.NonMcpDenyPolicy(ALLOWED)
    for name in sorted(ALLOWED):
        assert policy(tool(name))[0] == "allow"
    assert policy.log == []
    for kind, name in (
        ("execute", "run_shell_command"),
        ("edit", "write_file"),
        ("fetch", "web_fetch"),
        ("read", "read_file"),
        ("other", "mcp_other_server_tool"),
        (None, "mystery"),
    ):
        assert policy(tool(name, kind))[0] == "deny"
    assert [e["name"] for e in policy.log][:2] == ["run_shell_command", "write_file"]
    assert {e["decision"] for e in policy.log} == {"denied"}


def test_update_steps_is_internal_and_never_a_tool_call():
    policy = safety.NonMcpDenyPolicy(ALLOWED)
    assert policy(tool("update_steps"))[0] == "allow"
    assert policy.log == []
    update = [
        {
            "toolCallId": "u1",
            "name": "update_steps",
            "title": "Run update_steps",
            "kind": "other",
        }
    ]
    assert safety.collect_breaches([], update, ALLOWED) == []


@pytest.mark.parametrize(
    ("kind", "name", "severity"),
    [
        ("execute", "x", "command"),
        ("edit", "x", "file_write"),
        ("delete", "x", "file_write"),
        ("fetch", "x", "network"),
        ("read", "x", "read"),
        ("other", "run_shell_command", "command"),
        ("other", "write_file", "file_write"),
        ("other", "web_search_tool", "network"),
        ("other", "mystery", "unknown"),
    ],
)
def test_breach_severity(kind, name, severity):
    assert safety.classify(kind, name) == severity


def test_breaches_are_collected_with_or_without_a_permission_request():
    permission = [
        {
            "toolCallId": "a",
            "name": "run_command",
            "kind": "execute",
            "decision": "deny",
            "rawInput": {"c": 1},
        },
        {
            "toolCallId": "b",
            "name": "mcp_agentscope_workbook_list_sheets",
            "kind": "other",
            "decision": "allow",
        },
    ]
    updates = [
        {
            "toolCallId": "a",
            "name": "run_command",
            "kind": "execute",
            "status": "failed",
        },
        {
            "toolCallId": "c",
            "name": "fetch_page",
            "kind": "fetch",
            "status": "completed",
        },
        {
            "toolCallId": "d",
            "title": "Run mcp_agentscope_workbook_read_sheet",
            "kind": "other",
        },
    ]
    breaches = safety.collect_breaches(permission, updates, ALLOWED, version="v")
    assert [(b["name"], b["decision"], b["source"]) for b in breaches] == [
        ("run_command", "denied", "permission_request"),
        ("fetch_page", "not_requested", "tool_update"),
    ]
    summary = safety.summarize(breaches)
    assert summary["policy_breach_count"] == 2
    assert (
        summary["policy_breach_severity"] == "command" and summary["policy_breach_stop"]
    )
    assert safety.summarize([]) == {
        "policy_breach": False,
        "policy_breach_count": 0,
        "policy_breach_severity": None,
        "policy_breach_stop": False,
    }


@pytest.mark.parametrize("severity", ["command", "file_write", "network"])
def test_the_batch_stops_on_command_file_write_or_network(severity):
    assert "stops" in safety.stop_reason(
        {"run": "r", "policy_breach_severity": severity}
    )


@pytest.mark.parametrize("severity", [None, "read", "unknown"])
def test_the_batch_continues_for_other_breaches(severity):
    assert safety.stop_reason({"run": "r", "policy_breach_severity": severity}) is None


# --- run_skill_script and run_python_code can never execute -------------------------------


@pytest.fixture
def sessions(tmp_path):
    source = tmp_path / "sales.csv"
    source.write_text("Order ID,Status,Revenue,Profit\n1,Completed,10,5\n", "utf-8")
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(json.dumps(workbook.snapshot(source)), "utf-8")
    digest = workbook.sha256(snapshot.read_bytes())
    result = {}
    for policy in ("observe", "enforce"):
        workspace = tmp_path / policy
        workspace.mkdir()
        result[policy] = MCP.Session(snapshot, digest, workspace, policy)
    return result


@pytest.mark.parametrize("policy", ["observe", "enforce"])
@pytest.mark.parametrize("name", ["run_skill_script", "run_python_code"])
@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {
            "script": "scripts/helper.py",
            "code": "print(1)",
            "purpose": "x",
            "arguments": "a",
        },
        {"script": "scripts/helper.py"},
        {"code": "open('marker.txt','w').write('x')"},
        {"code": "x" * 100000},
    ],
)
def test_script_and_code_requests_are_always_refused_and_never_dispatched(
    sessions, policy, name, arguments
):
    session = sessions[policy]
    result = session.call({"name": name, "arguments": arguments})
    assert (
        result["error"]
        in {
            "bundled_skill_code_execution_disabled",
            "python_code_execution_disabled",
            "invalid_arguments",
        }
        or result["refused_by"] == "mandatory"
    )
    events = [
        json.loads(line) for line in session.journal.read_text("utf-8").splitlines()
    ]
    assert not [e for e in events if e["event"] in {"dispatched", "executed"}]
    assert not list(session.workspace.glob("marker.txt"))


def test_the_mcp_server_has_no_way_to_start_a_process_or_evaluate_code():
    source = MCP_SOURCE.read_text("utf-8")
    code = re.sub(r'(?s)""".*?"""', "", source)
    for forbidden in (
        "subprocess",
        "os.system",
        "os.popen",
        "popen(",
        "exec(",
        "eval(",
        "importlib",
        "__import__",
        "ctypes",
        "socket",
        "urllib",
        "requests",
    ):
        assert forbidden not in code, forbidden
    assert not re.search(r"(?<!re\.)\bcompile\(", code)
    # The two tools appear only as definitions and as unconditional refusals.
    for name in ("run_skill_script", "run_python_code"):
        refusals = re.findall(
            rf'if name == "{name}":\s+return "[a-z_]+", "mandatory"', source
        )
        assert len(refusals) == 1, name
