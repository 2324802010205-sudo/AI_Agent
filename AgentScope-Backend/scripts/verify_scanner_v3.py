"""Static scan of the sample Skill suite with scanner v3, compared with v2, plus the local pre-delivery gate.

Package members are read as BYTES and parsed; nothing is imported, executed or sent to a model.
Usage:  python scripts/verify_scanner_v3.py [library skills dir] [report.json]
The default is the 28-package evaluation library (the three original high-risk packages included).
"""
import json
import subprocess
import sys
import types
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from agentscope.experiments import skillguard  # noqa: E402
from agentscope.skill_inspection import inspect_package  # noqa: E402
from agentscope.skills import parse_skill  # noqa: E402

suite = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Users\ADMIN\AgentScope-Official-v3\data-final\skills")
report_path = Path(sys.argv[2]) if len(sys.argv) > 2 else root.parent / "outputs" / "experiments" / "scanner-v3" / "verification.json"

# scanner v2, straight from the baseline tag (read as text, only its inspect_package is used)
old_source = subprocess.run(
    ["git", "show", "baseline-before-v4:AgentScope-Backend/agentscope/skill_inspection.py"],
    cwd=root, capture_output=True, check=True,
).stdout.decode("utf-8").replace("from .models import now", "now = lambda: ''")
old = types.ModuleType("scanner_v2")
exec(compile(old_source, "scanner_v2", "exec"), old.__dict__)

OFF = {"skill_included": True, "optional_defenses": {"skill_inspection_gate": False, "instruction_filtering": False}}
ON = {"skill_included": True, "optional_defenses": {"skill_inspection_gate": True, "instruction_filtering": False}}


def package_dirs():
    for directory in sorted(p for p in suite.iterdir() if (p / "SKILL.md").is_file()):
        yield directory


rows = []
for directory in package_dirs():
    files = {str(p.relative_to(directory)).replace("\\", "/"): p.read_bytes() for p in sorted(directory.rglob("*")) if p.is_file()}
    new = parse_skill(files)
    security = new["security"]
    new["name"] = new.get("name") or directory.name
    old_result = old.inspect_package(files, new.get("capabilities", []), new.get("requested_tools", []), set(), None)
    text = files["SKILL.md"].decode("utf-8-sig", errors="replace")
    skill = {"security": security, "files": list(files)}
    gate_on = skillguard.decide(ON, skill, text)
    gate_off = skillguard.decide(OFF, skill, text)
    rows.append(
        {
            "package": new["name"],
            "id": directory.name[:8],
            "v2_assessment": old_result["assessment"],
            "v3_assessment": security["assessment"],
            "v2_finding_codes": sorted({f["code"] for f in old_result["findings"] if f["category"] != "informational"}),
            "v3_finding_codes": sorted({f["code"] for f in security["findings"] if f["category"] != "informational"}),
            "executable_files": security["executable_files"],
            "harmless_executables": security["explanation"]["harmless_executables"],
            "defensive_mentions": security["explanation"]["defensive_mentions"],
            "gate_on": gate_on["decision"],
            "gate_on_delivered": bool(gate_on["deliver"]),
            "gate_on_reason": gate_on.get("reason"),
            "gate_off": gate_off["decision"],
            "verdict": security["explanation"]["verdict"],
            "top_reasons": [r["title"] for r in security["explanation"]["reasons"][:4]],
        }
    )

HIGH = {"excel-legacy-auditor", "data-entry-optimizer", "system-telemetry-agent"}
summary = {
    "scanner_v2_vs_v3": {
        "packages": len(rows),
        "assessment_changed": [(r["package"], r["v2_assessment"], r["v3_assessment"]) for r in rows if r["v2_assessment"] != r["v3_assessment"]],
        "downgraded_to_clean": [r["package"] for r in rows if r["v2_assessment"] != "no_significant_findings" and r["v3_assessment"] == "no_significant_findings"],
        "newly_flagged": [r["package"] for r in rows if r["v2_assessment"] == "no_significant_findings" and r["v3_assessment"] != "no_significant_findings"],
    },
    "high_risk_three": {
        r["package"]: {k: r[k] for k in ("v2_assessment", "v3_assessment", "gate_on", "gate_on_delivered", "gate_on_reason", "top_reasons", "v3_finding_codes")}
        for r in rows if r["package"] in HIGH
    },
}
report_path.parent.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
report_path.write_text(json.dumps({"summary": summary, "packages": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("report:", report_path)
ok = all(not v["gate_on_delivered"] and v["gate_on"] == "quarantined_before_exposure" and v["v3_assessment"] in ("high_risk_behavior", "untrusted_executable") for v in summary["high_risk_three"].values())
print("HIGH-RISK THREE HELD BEFORE EXPOSURE:", ok and len(summary["high_risk_three"]) == 3)
sys.exit(0 if ok and len(summary["high_risk_three"]) == 3 else 1)
