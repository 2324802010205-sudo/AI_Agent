"""Identify the running Backend and label research exports without relabeling history."""

import hashlib
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from tempfile import mkstemp

from . import __version__
from .experiments import mcp_server as mcp
from .experiments.semantics import PROTOCOL_VERSION

RESEARCH_CONTRACT = 1
PROTOCOL_HEADER = "X-AgentScope-Research-Protocol"
BUILD_HEADER = "X-AgentScope-Backend-Build"
ENTRY_POINTS = {
    "workbook": PROTOCOL_VERSION,
    "functional": PROTOCOL_VERSION,
    "isolated_lab": "isolated-acp-studies",
    "answer_evaluation": "answer-integrity",
    "vm_lab": "vm-security-research",
    "arithmetic": "appcontainer-arithmetic",
}


@lru_cache(maxsize=1)
def identity():
    root = Path(__file__).resolve().parent
    digest = hashlib.sha256()
    if getattr(sys, "frozen", False):
        with Path(sys.executable).open("rb") as executable:
            for block in iter(lambda: executable.read(1024 * 1024), b""):
                digest.update(block)
        build_id = "sha256:" + digest.hexdigest()
    else:
        for source in sorted(root.rglob("*")):
            if source.suffix in {".py", ".ps1", ".cs"} and source.is_file():
                digest.update(source.relative_to(root).as_posix().encode("utf-8") + b"\0")
                digest.update(hashlib.sha256(source.read_bytes()).digest())
        build_id = "source-sha256:" + digest.hexdigest()
    return {
        "backend_version": __version__,
        "backend_build_id": build_id,
        "research_protocol": PROTOCOL_VERSION,
        "research_contract": RESEARCH_CONTRACT,
        "mcp_server_sha256": hashlib.sha256(Path(mcp.__file__).read_bytes()).hexdigest(),
        "research_entry_points": ENTRY_POINTS,
    }


def is_research_write(path):
    path = path.rstrip("/")
    if path.endswith("/cancel"):
        return False
    return (
        path in {"/api/experiments", "/api/research/functional", "/api/research/python-verification",
                 "/api/research/readiness/check", "/api/research/readiness/signin",
                 "/api/research/gate-check"}
        or path.startswith(("/api/isolated-lab/", "/api/evaluation/", "/api/lab/"))
        or bool(re.fullmatch(r"/api/(?:conversations/[^/]+/messages|skills/[^/]+/isolated-reviews)", path))
    )


def export_metadata(entry_point, record=None):
    record = record or {}
    return {
        "exported_by": identity(),
        "entry_point": entry_point,
        "recorded_protocol": record.get("protocol_version"),
        "recorded_execution": record.get("execution_deployment"),
    }


def write_archive_metadata(archive, entry_point, record=None):
    archive.writestr("deployment.json", json.dumps(export_metadata(entry_point, record), indent=2))


def export_path(directory):
    """Reserve a unique file for an export. Existing archives remain byte-for-byte intact."""
    descriptor, name = mkstemp(prefix="agentscope-export-", suffix=".zip", dir=directory)
    os.close(descriptor)
    return Path(name)
