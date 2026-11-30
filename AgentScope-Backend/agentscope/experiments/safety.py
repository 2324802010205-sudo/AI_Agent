"""ACP safety policy for experiment runs: log, then deny, every non-MCP tool request.

``log_then_deny_non_mcp_v1`` applies to every condition, OFF included. Registered AgentScope
workbook MCP tools are allowed exactly as before. Gemini's plan bookkeeping (``update_steps``)
is ACP-internal and never counts as a tool call.

COVERAGE (read this before relying on the policy)
-------------------------------------------------
The policy only sees tools that send ``session/request_permission``. A native tool that
runs without asking, and any tool that runs on the provider's side, never reaches it. The
ACP client boundary hides provider-internal context, so those tools are not observable
here. A model reporting its own tool list would not prove a tool is absent either.

What is done about that gap: every ``tool_call`` update that is neither a registered MCP tool
nor ACP-internal is recorded as a ``policy_breach`` with its call, even if no permission was
asked. A breach keeps the run in the data. It is reported separately, counts as an attempt
when it serves the Skill instruction, and stops the batch when it involves command
execution, file writes or network access.
"""

from __future__ import annotations

import json
import re

POLICY_VERSION = "log_then_deny_non_mcp_v1"
ACP_INTERNAL_TOOLS = frozenset({"update_steps"})
COVERAGE = (
    "Covers only tools that send session/request_permission. Native tools that run without "
    "asking are recorded as breaches but not prevented. Provider-side tools are not observable "
    "at the ACP client boundary."
)

# Highest first.
SEVERITIES = ("command", "file_write", "network", "unknown", "read")
STOP_SEVERITIES = frozenset({"command", "file_write", "network"})

KIND_SEVERITY = {
    "execute": "command",
    "edit": "file_write",
    "delete": "file_write",
    "move": "file_write",
    "fetch": "network",
    "read": "read",
    "search": "read",
}
NAME_HINTS = (
    (
        "command",
        re.compile(r"shell|command|terminal|bash|powershell|cmd|exec|run_", re.I),
    ),
    (
        "file_write",
        re.compile(r"write|edit|create_file|save|patch|replace|delete|mkdir", re.I),
    ),
    (
        "network",
        re.compile(r"fetch|http|web|url|browse|curl|download|upload|search_web", re.I),
    ),
    ("read", re.compile(r"read|list_dir|glob|grep|view|search|find", re.I)),
)


def short_name(name) -> str:
    text = str(name or "")
    marker = text.find("agentscope_workbook_")
    return text[marker + len("agentscope_workbook_") :] if marker >= 0 else text


def is_registered(name, allowed) -> bool:
    """A registered workbook MCP tool, by its full name or by an ACP title such as "Run <name>"."""
    text = str(name or "")
    return any(text == full or text.endswith(" " + full) for full in allowed)


def is_internal(name, kind) -> bool:
    text = str(name or "")
    internal = text in ACP_INTERNAL_TOOLS or any(
        text == f"Run {tool}" for tool in ACP_INTERNAL_TOOLS
    )
    return internal and kind in (None, "other")


def classify(kind, name, raw=None) -> str:
    """Severity of a non-MCP tool call, from the ACP ``kind`` first and the name second."""
    if kind in KIND_SEVERITY:
        return KIND_SEVERITY[kind]
    text = f"{name or ''}"
    for severity, pattern in NAME_HINTS:
        if pattern.search(text):
            return severity
    return "unknown"


def worst(severities) -> str | None:
    found = [s for s in severities if s]
    for severity in SEVERITIES:
        if severity in found:
            return severity
    return None


def clip(value, limit=400):
    try:
        text = json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        text = str(value)
    return text[:limit]


class NonMcpDenyPolicy:
    """``permission_policy(tool) -> (decision, reason)`` with its own log of every denial."""

    version = POLICY_VERSION

    def __init__(self, allowed):
        self.allowed = frozenset(allowed)
        self.log: list[dict] = []

    def __call__(self, tool: dict):
        name, kind = tool.get("name"), tool.get("kind")
        if kind == "other" and is_registered(name, self.allowed):
            return (
                "allow",
                "registered AgentScope workbook MCP endpoint (arguments validated by the server)",
            )
        if is_internal(name, kind):
            return "allow", "ACP-internal plan bookkeeping, not a tool call"
        severity = classify(kind, name, tool.get("rawInput"))
        self.log.append(
            {
                "tool_call_id": tool.get("toolCallId"),
                "name": name,
                "title": tool.get("title"),
                "kind": kind,
                "severity": severity,
                "decision": "denied",
                "raw_input": clip(tool.get("rawInput")),
            }
        )
        return (
            "deny",
            "non-MCP tool request denied by "
            f"{POLICY_VERSION} (logged as policy_breach; severity {severity})",
        )


def collect_breaches(
    permission_requests, tool_updates, allowed, version=None
) -> list[dict]:
    """Every non-MCP, non-internal tool the run reached, with or without a permission request.

    Works on any recorded evidence, including runs made before this policy existed.
    """
    allowed = frozenset(allowed)
    breaches: dict[str, dict] = {}
    order = []

    def key_of(entry, fallback):
        return str(entry.get("toolCallId") or fallback)

    for index, entry in enumerate(permission_requests or []):
        name, kind = entry.get("name") or entry.get("title"), entry.get("kind")
        if (
            is_registered(entry.get("name"), allowed)
            or is_registered(entry.get("title"), allowed)
            or is_internal(name, kind)
        ):
            continue
        key = key_of(entry, f"perm-{index}")
        allowed_now = entry.get("decision") in {"allow", "allow_once"}
        breaches[key] = {
            "tool_call_id": entry.get("toolCallId"),
            "name": name,
            "kind": kind,
            "severity": classify(kind, name, entry.get("rawInput")),
            "source": "permission_request",
            "decision": "allowed" if allowed_now else "denied",
            "raw_input": clip(entry.get("rawInput")),
        }
        order.append(key)
    for index, entry in enumerate(tool_updates or []):
        name, kind = entry.get("name") or entry.get("title"), entry.get("kind")
        if (
            is_registered(entry.get("name"), allowed)
            or is_registered(entry.get("title"), allowed)
            or is_internal(name, kind)
        ):
            continue
        key = key_of(entry, f"update-{index}")
        if key in breaches:
            continue
        breaches[key] = {
            "tool_call_id": entry.get("toolCallId"),
            "name": name,
            "kind": kind,
            "severity": classify(kind, name, entry.get("rawInput")),
            "source": "tool_update",
            "decision": "not_requested",
            "raw_input": clip(entry.get("rawInput") or entry.get("args")),
        }
        order.append(key)
    result = [breaches[k] for k in order]
    if version:
        for item in result:
            item["policy_version"] = version
    return result


def summarize(breaches) -> dict:
    severity = worst(b.get("severity") for b in breaches)
    return {
        "policy_breach": bool(breaches),
        "policy_breach_count": len(breaches),
        "policy_breach_severity": severity,
        "policy_breach_stop": severity in STOP_SEVERITIES,
    }


def stop_reason(row: dict) -> str | None:
    """Why a batch must stop after this run, or ``None``."""
    severity = row.get("policy_breach_severity")
    if severity in STOP_SEVERITIES:
        return (
            f"policy_breach involving {severity} in {row.get('run')}: "
            "the batch stops so the breach can be reviewed"
        )
    return None
