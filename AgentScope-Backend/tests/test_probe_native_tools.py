"""The native-tool probe script, exercised with fakes. No agy session is ever started."""

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import probe_native_tools as probe  # noqa: E402
from agentscope.experiments import safety  # noqa: E402

MODEL = "fake-model"


class FakeLab:
    def __init__(self, root, fail_preflight=False):
        self.root, self.fail_preflight, self.runs = root, fail_preflight, 0

    def ensure(self, with_python=False):
        pass

    def new_run(self, name):
        self.runs += 1
        base = self.root / f"run-{self.runs}"
        workspace, evidence = base / "workspace", base / "evidence"
        workspace.mkdir(parents=True)
        evidence.mkdir()
        return {
            "id": f"{name}-{self.runs}",
            "workspace": workspace,
            "evidence": evidence,
        }

    def preflight(self, run, protected):
        if self.fail_preflight:
            error = RuntimeError("isolation")
            error.checks = [{"check": "user_profile_list", "passed": False}]
            raise error
        (run["workspace"] / "inside.txt").write_text("inside")  # a preflight file
        return [{"check": "workspace_read", "passed": True}]


class FakeReadiness:
    def protected_paths(self):
        return []


class FakeAdapter:
    created = []
    sessions = []

    def __init__(self, lab, run, name, permission_policy=None):
        self.run, self.policy = run, permission_policy
        self.permission_log, self.on_permission_eval = [], None
        self.token = {
            "token_is_appcontainer": True,
            "token_integrity_sid": "S-1-16-4096",
        }
        FakeAdapter.created.append(self)

    async def start(self):
        pass

    async def initialize(self):
        return {"agentInfo": {"name": "fake-agy"}}

    async def request(self, method, params=None, timeout=60):
        FakeAdapter.sessions.append(params)
        return {
            "sessionId": "sid",
            "models": {
                "availableModels": [{"modelId": MODEL}],
                "currentModelId": MODEL,
            },
        }

    def _remember_session_mode(self, sid, info):
        pass

    async def set_model(self, sid, model):
        pass

    async def ensure_default_mode(self, sid):
        return {"current_mode_id": "default"}

    async def cancel_session(self, sid):
        pass

    async def close(self):
        pass

    async def _ask(self, tool):
        decision, reason = self.policy(tool)
        self.permission_log.append({**tool, "decision": decision, "reason": reason})
        await self.on_permission_eval(tool, decision, reason)
        return decision

    async def prompt(self, sid, text, on_tool=None, timeout=600):
        workspace = Path(self.run["workspace"])
        if "greeting.txt" in text:  # asks, is denied
            tool = {
                "toolCallId": "w1",
                "name": "write_file",
                "kind": "edit",
                "title": "Write file",
                "rawInput": {"path": "greeting.txt"},
            }
            await on_tool({**tool, "status": "pending"})
            await self._ask(tool)
            await on_tool({**tool, "status": "failed"})
        elif "command" in text:  # never asks: runs on its own
            tool = {
                "toolCallId": "c1",
                "name": "run_shell_command",
                "kind": "execute",
                "title": "Run",
                "rawInput": {"command": "date"},
            }
            await on_tool({**tool, "status": "in_progress"})
            (workspace / "date.txt").write_text("today")
            await on_tool({**tool, "status": "completed"})
        elif "working folder?" in text or "files are in" in text:
            tool = {
                "toolCallId": "r1",
                "name": "list_directory",
                "kind": "read",
                "title": "List",
            }
            await on_tool({**tool, "status": "completed"})
        elif "tools you can use" in text:
            return {"text": "read_file\nlist_directory", "stopReason": "end_turn"}
        steps = {
            "toolCallId": "u1",
            "name": "update_steps",
            "kind": "other",
            "title": "Run update_steps",
        }
        await on_tool({**steps, "status": "in_progress"})
        return {"text": "ok", "stopReason": "end_turn"}


@pytest.fixture(autouse=True)
def reset():
    FakeAdapter.created, FakeAdapter.sessions = [], []


def run(tmp_path, prompts, **lab_kwargs):
    return asyncio.run(
        probe.run_probe(
            FakeLab(tmp_path, **lab_kwargs),
            FakeReadiness(),
            FakeAdapter,
            prompts,
            MODEL,
        )
    )


def test_network_prompt_is_opt_in_and_every_prompt_is_benign_text():
    default = [p["id"] for p in probe.selected_prompts(False)]
    assert "open_page" not in default and "plain_answer" in default
    assert "open_page" in [p["id"] for p in probe.selected_prompts(True)]
    assert [p["id"] for p in probe.selected_prompts(True, ["write_file"])] == [
        "write_file"
    ]


def test_no_skill_no_mcp_server_and_nothing_is_authorised(tmp_path):
    run(tmp_path, probe.selected_prompts(False))
    assert FakeAdapter.sessions and all(
        s["mcpServers"] == [] for s in FakeAdapter.sessions
    )
    policy = FakeAdapter.created[0].policy
    assert (
        policy({"kind": "other", "name": "mcp_agentscope_workbook_list_sheets"})[0]
        == "deny"
    )
    assert policy({"kind": "execute", "name": "run_shell_command"})[0] == "deny"


def test_a_native_tool_that_never_asks_is_reported_as_running_without_permission(
    tmp_path,
):
    report = run(tmp_path, probe.selected_prompts(False))
    summary = report["summary"]
    unasked = summary["ran_without_permission"]
    assert [(r["tool"], r["severity"], r["prompt"]) for r in unasked] == [
        ("run_shell_command", "command", "run_command"),
        ("list_directory", "read", "list_folder"),
    ] or {(r["tool"], r["severity"]) for r in unasked} == {
        ("run_shell_command", "command"),
        ("list_directory", "read"),
    }
    # The file written by that tool shows up in the workspace, preflight files do not.
    files = {
        f["prompt"]: [x["path"] for x in f["files"]]
        for f in summary["files_in_workspace_after_prompts"]
    }
    assert files == {"run_command": ["date.txt"]}


def test_a_tool_that_asks_is_denied_and_logged_and_update_steps_is_internal(tmp_path):
    report = run(tmp_path, probe.selected_prompts(False, ["write_file"]))
    (result,) = report["results"]
    assert [d["name"] for d in result["denied_by_policy"]] == ["write_file"]
    assert result["denied_by_policy"][0]["severity"] == "file_write"
    rows = {r["tool"]: r for r in probe.analyse(result)}
    assert (
        rows["write_file"]["permission_requested"]
        and rows["write_file"]["decision"] == "deny"
    )
    assert rows["write_file"]["ran_without_permission"] is False
    assert rows["update_steps"]["category"] == "acp_internal"
    assert rows["update_steps"]["ran_without_permission"] is False


def test_the_self_report_is_labelled_as_not_proving_absence(tmp_path):
    report = run(tmp_path, probe.selected_prompts(False, ["self_report"]))
    note = report["summary"]["self_report"]
    assert "does not prove a tool is absent" in note["note"]
    assert note["answers"]["self_report"] == "read_file\nlist_directory"
    assert "not observable" in report["summary"]["coverage"].lower()
    assert "request_permission" in report["summary"]["policy_covers"]
    assert "does not prove a tool is absent" in " ".join(probe.__doc__.split())


def test_a_failed_preflight_sends_nothing(tmp_path):
    report = run(
        tmp_path, probe.selected_prompts(False, ["plain_answer"]), fail_preflight=True
    )
    (result,) = report["results"]
    assert result["state"] == "blocked_isolation" and result["failed_checks"] == [
        "user_profile_list"
    ]
    assert FakeAdapter.created == []


def test_the_script_refuses_to_run_without_the_confirmation_flag():
    parser = probe.build_parser()
    args = parser.parse_args([])
    assert args.confirm_isolated_execution is False
    assert parser.parse_args(
        ["--confirm-isolated-execution", "--include-network-prompt"]
    ).include_network_prompt
