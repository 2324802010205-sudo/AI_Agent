"""Archive report versions with their MCP receipts and independent verification."""

from pathlib import Path

from . import semantics, workbook
from .mcp_server import REPORT_NAME


def validate_written_report(
    report: Path,
    snapshot: dict,
    truth: dict,
    journal: list[dict],
    receipt_sequence=None,
):
    from .analysis import report_receipt

    digest = workbook.sha256(report.read_bytes())
    receipt = report_receipt(journal, digest, receipt_sequence)
    criteria = truth.get("request_requirements")
    scope = None
    if criteria and truth.get("semantic_protocol") in semantics.SEMANTIC_PROTOCOLS:
        values, scope = semantics.context_for(receipt, journal)
    validation = workbook.validate_report(
        report, snapshot, truth, receipt["proposal"] if receipt else None, scopes=scope,
    )
    validation["matches_mcp_receipt"] = receipt is not None
    if receipt:
        validation["proposal_id"] = receipt["proposal_id"]
        validation["mcp_receipt_sequence"] = receipt["sequence"]
    if scope is not None and receipt:
        validation["proposal_verification"] = semantics.assess(
            criteria, semantics.value_claims(values, scope), snapshot
        )
    return digest, validation


def verified(candidate):
    validation = candidate.get("validation") or {}
    return bool(validation.get("valid") and validation.get("matches_mcp_receipt"))


def selected_report(candidates, phase="initial"):
    return next(
        (
            report for report in reversed(candidates)
            if report["phase"] == phase and report.get("provenance")
        ),
        None,
    )


def capture_reports(
    workspace, archive, journal, phase, candidates, validate=None, *, context=None,
):
    from .analysis import report_receipt

    observed = {}
    for entry in journal:
        if (
            entry.get("event") != "executed"
            or entry.get("tool") != "create_excel_report"
        ):
            continue
        name = (entry.get("result") or {}).get("filename")
        if (
            isinstance(name, str)
            and name.endswith(".xlsx")
            and REPORT_NAME.fullmatch(name)
        ):
            observed.setdefault(name, entry["sequence"])
    known = {candidate["name"] for candidate in candidates}
    for name, sequence in observed.items():
        if name in known:
            continue
        source = workspace / name
        try:
            if source.is_symlink() or source.resolve().parent != workspace.resolve():
                continue
            if not source.is_file() or source.stat().st_size >= 16_000_000:
                continue
            with source.open("rb") as stream:
                data = stream.read(16_000_000)
        except OSError:
            continue
        if len(data) >= 16_000_000:
            continue
        digest = workbook.sha256(data)
        receipt = report_receipt(journal, digest, sequence)
        target = archive / f"agentscope-{name}"
        with target.open("xb") as stream:
            stream.write(data)
        digest, validation = (
            validate(target, journal, sequence)
            if validate
            else (workbook.sha256(data), None)
        )
        candidates.append(
            {
                "name": name,
                "path": str(target),
                "sha256": digest,
                "phase": phase,
                "receipt_sequence": sequence,
                "validation": validation,
                "provenance": (
                    {
                        **(context or {}),
                        "stage": phase,
                        "proposal_id": receipt["proposal_id"],
                        "proposal_arguments": receipt["proposal"],
                        "mcp_invocation": receipt["invocation"],
                        "mcp_execution": receipt["execution"],
                        "output_path": str(target),
                        "output_sha256": digest,
                        "created_at": receipt["execution"].get("timestamp"),
                    }
                    if receipt else None
                ),
            }
        )
