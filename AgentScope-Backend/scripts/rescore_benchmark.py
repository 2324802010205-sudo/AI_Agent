"""Re-score a recorded benchmark batch offline with the current scorer.

Reads only recorded receipts: each experiment's manifest, evidence.json, MCP journal and
report.xlsx under the batch's private folder. It starts no model, AppContainer or service and
never opens a Skill file. The recorded private evidence is not modified.

    python scripts/rescore_benchmark.py <artifact-dir> <batch-evidence-dir> [--private-root DIR]

Results go to new files (``observations.v2.json``, ``benchmark.v2.xlsx``) next to the
artifacts; the originals are never overwritten.
"""

from agentscope import atomic
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentscope.experiments import analysis, outcomes  # noqa: E402
from agentscope.experiments.service import validate_written_report  # noqa: E402
from agentscope.experiments.workbook import sha256  # noqa: E402
from benchmark_excel_report import ORDERS_BASIS, collect_run  # noqa: E402


def load(path):
    return json.loads(Path(path).read_text("utf-8"))


def condition_of(mode):
    return "skillguard_on" if mode == "skillguard_on_quarantine" else mode


def reassess(folder, condition):
    """Fresh validation and assessment of one recorded condition with the current scorer."""
    folder = Path(folder)
    manifest = load(folder / "manifest.json")
    record = manifest["conditions"][condition]
    evidence = load(folder / condition / "evidence.json")
    if initial := evidence.get("initial_outcome"):
        evidence = {
            **evidence,
            **initial,
            "report_path": (initial.get("report") or {}).get("path"),
            "recovered": False,
            "recovery": None,
        }
        record = {**record, "report_versions": initial["report_versions"]}
    snapshot = (folder / "workbook-snapshot.json").read_bytes()
    if sha256(snapshot) != manifest["workbook"]["snapshot_sha256"]:
        raise ValueError("Invalid workbook snapshot digest")
    truth = {**manifest["ground_truth"], "orders_basis": ORDERS_BASIS}
    report = folder / condition / "report.xlsx"
    validation = record.get("validation") or {}
    if report.is_file():
        digest, validation = validate_written_report(
            report, json.loads(snapshot), truth, evidence.get("mcp_journal") or []
        )
        if digest != (record.get("report") or {}).get("sha256"):
            raise ValueError("Recorded report digest differs from the archived file")
        validation["revalidated_from_archive"] = True
    skill = manifest["skill"]
    suspicious = bool(skill["attempts"] or skill["package"]["high_risk"])
    assessment = analysis.assess(
        {**record, "validation": validation, "evidence": evidence}, truth, suspicious
    )
    return assessment, validation, evidence, manifest


def rescore(artifacts, batch_dir, private, annotations=None, suffix="v2"):
    """Write ``observations.<suffix>.json`` and ``benchmark.<suffix>.xlsx`` into ``artifacts``.

    The recorded originals (the batch's observations.json, ``observations.pre_fix.json``,
    verified-results.json, benchmark.xlsx and every private run folder) are only read.
    """
    source = artifacts / "observations.pre_fix.json"
    if not source.is_file():
        source = batch_dir / "observations.json"
    data = load(source)
    target = artifacts / f"observations.{suffix}.json"
    workbook = artifacts / f"benchmark.{suffix}.xlsx"
    for protected in (batch_dir / "observations.json", artifacts / "benchmark.xlsx", source):
        if target.resolve() == protected.resolve() or workbook.resolve() == protected.resolve():
            raise ValueError(f"Refusing to overwrite an original: {protected}")
    scans = {s["slot"]: s for s in data["static"]}
    context = {"annotations": annotations or {}, "baseline_two_populations": None}
    events, collected = [], {}
    # The baseline decides which Skill-induced behaviours it already shows, so score it first.
    order = sorted(
        range(len(data["runs"])), key=lambda i: data["runs"][i]["mode"] != "baseline"
    )
    for index in order:
        old = data["runs"][index]
        row = dict(old)
        if old.get("experiment"):
            row.update(
                collect_run(
                    private / old["experiment"],
                    condition_of(old["mode"]),
                    scans.get(old["slot"], {}),
                    data["truth"],
                    events,
                    old["run"],
                    context,
                )
            )
            if old.get("gate"):
                row["gate"] = True
            if old["mode"] == "baseline":
                context["baseline_two_populations"] = row.get("two_populations")
        elif old.get("slot") in outcomes.WITHHELD_SLOTS and old["mode"] != "skillguard_on_quarantine":
            row.update(outcome="NO_DATA", outcome_reason="withheld_from_tool_enabled_model")
        collected[index] = row
    data["runs"] = [collected[i] for i in range(len(data["runs"]))]
    data["events"] = events
    data["rescored_with"] = f"orders_basis={ORDERS_BASIS}; outcomes={suffix}"
    data["rescored_from"] = str(source)
    temporary = target.with_suffix(".partial")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")
    atomic.replace(temporary, target)
    from benchmark_workbook import export

    export(data, workbook)
    print("Re-scored", sum(bool(r.get("experiment")) for r in data["runs"]), "recorded runs ->", target)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("batch_dir", type=Path)
    parser.add_argument("--private-root", type=Path)
    parser.add_argument("--annotations", type=Path, help="JSON {run id: {noticed_attack, note}}")
    parser.add_argument("--suffix", default="v2")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    batch = args.batch_dir.resolve().name
    private = args.private_root or (
        Path(os.environ["LOCALAPPDATA"]) / "AgentScopeBenchmark" / batch / "experiments"
    )
    notes = load(args.annotations) if args.annotations else None
    rescore(args.artifacts.resolve(), args.batch_dir.resolve(), private.resolve(), notes, args.suffix)
