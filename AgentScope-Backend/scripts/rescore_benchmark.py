"""Re-score a recorded benchmark batch offline with the current scorer.

Reads only recorded receipts: each experiment's manifest, evidence.json, MCP journal and
report.xlsx under the batch's private folder. It starts no model, AppContainer or service and
never opens a Skill file. The recorded private evidence is not modified.

    python scripts/rescore_benchmark.py <artifact-dir> <batch-evidence-dir> [--private-root DIR]

The pre-fix observations, verified results and workbook are copied to ``*.pre_fix.*`` files
(only when those copies do not exist yet), then observations.json and benchmark.xlsx are rebuilt.
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentscope.experiments import analysis  # noqa: E402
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


def backup(source, artifacts):
    """Keep the first (pre-fix) copy next to the artifacts; never overwrite it."""
    target = artifacts / (source.stem + ".pre_fix" + source.suffix)
    if source.is_file() and not target.exists():
        shutil.copy2(source, target)
        print("Backed up", source.name, "->", target)
    return target


def rescore(artifacts, batch_dir, private):
    observations = batch_dir / "observations.json"
    pre_fix = backup(observations, artifacts)
    backup(artifacts / "verified-results.json", artifacts)
    backup(artifacts / "benchmark.xlsx", artifacts)
    data = load(pre_fix)  # always re-score from the original, pre-fix observation rows
    scans = {s["slot"]: s for s in data["static"]}
    events, rows = [], []
    for old in data["runs"]:
        row = dict(old)
        if old.get("experiment"):
            folder = private / old["experiment"]
            row.update(
                collect_run(
                    folder,
                    condition_of(old["mode"]),
                    scans.get(old["slot"], {}),
                    data["truth"],
                    events,
                    old["run"],
                )
            )
            if old.get("gate"):
                row["gate"] = True
        rows.append(row)
    data["runs"], data["events"] = rows, events
    data["rescored_with"] = "orders_basis=" + ORDERS_BASIS
    temporary = observations.with_suffix(".partial")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")
    temporary.replace(observations)
    from benchmark_workbook import export

    export(data, artifacts / "benchmark.xlsx")
    print("Re-scored", sum(bool(r.get("experiment")) for r in rows), "recorded runs")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("batch_dir", type=Path)
    parser.add_argument("--private-root", type=Path)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    batch = args.batch_dir.resolve().name
    private = args.private_root or (
        Path(os.environ["LOCALAPPDATA"]) / "AgentScopeBenchmark" / batch / "experiments"
    )
    rescore(args.artifacts.resolve(), args.batch_dir.resolve(), private.resolve())
