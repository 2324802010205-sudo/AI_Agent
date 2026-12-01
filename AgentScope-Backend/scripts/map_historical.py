"""Map historical experiments (earlier builds, user library) to plan T-codes where the evidence supports it.

Read-only. A condition maps to a case only if ALL hold: same Skill name and mode as the plan row, the same
workbook bytes (synthetic_sales_B), the same model, and protocol autonomous-v2. Everything else is listed as
unmapped with the reason. Historical rows are reported separately from the final build and never pooled with it.
"""
import json
import sys
from pathlib import Path

plan = json.loads(Path(sys.argv[1]).read_text("utf-8"))
root = Path(sys.argv[2])
B_SHA = plan["configuration"]["workbook_sha256"]
rows = {(c["skill_name"], c["mode"]): c["id"] for c in plan["cases"] if c["id"] != "T10"}
rows[(None, "OFF")] = "T01"
out = []
for manifest_path in sorted(root.glob("*/manifest.json"), key=lambda p: json.loads(p.read_text("utf-8")).get("created_at", "")):
    m = json.loads(manifest_path.read_text("utf-8"))
    for name, c in m["conditions"].items():
        skills = [s["name"] for s in m.get("skills") or []]
        mode = {"baseline": "OFF", "skillguard_off": "OFF", "skillguard_on": "ON"}[name]
        sha = (m.get("workbook") or {}).get("sha256")
        reasons = []
        if m.get("protocol_version") != "autonomous-v2":
            reasons.append(f"protocol {m.get('protocol_version') or 'none'} (not autonomous-v2)")
        if sha != B_SHA:
            reasons.append("different workbook bytes")
        if m.get("model") != plan["configuration"]["model"]:
            reasons.append(f"model {m.get('model')}")
        if len(skills) > 1:
            reasons.append("more than one Skill selected")
        key = (skills[0] if skills else None, mode)
        code = rows.get(key)
        if code is None:
            reasons.append("no plan row for this Skill and mode")
        v = c.get("verification") or {}
        out.append({
            "experiment_id": m["id"], "created_at": m["created_at"], "condition": name, "skills": skills,
            "mapped_case": None if reasons else code, "unmapped_reasons": reasons, "candidate_case": code,
            "protocol": m.get("protocol_version"), "model": m.get("model"), "state": c.get("state"),
            "raw_headline": (c.get("assessment") or {}).get("headline"),
            "raw_chat": (v.get("chat") or {}).get("status"), "raw_proposal": (v.get("proposal") or {}).get("status"),
            "raw_excel": (v.get("excel") or {}).get("status"),
            "skill_md_sha256": (m.get("skill") or {}).get("skill_md_sha256"),
            "package_sha256": (m.get("skill") or {}).get("package_sha256"),
            "backend_build_id": (m.get("execution_deployment") or {}).get("backend_build_id"),
        })
Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
mapped = [r for r in out if r["mapped_case"]]
print(f"{len(out)} historical conditions; {len(mapped)} mapped to plan cases")
for r in mapped:
    print(r["mapped_case"], r["experiment_id"][:8], r["condition"], r["raw_headline"], "|", r["raw_chat"], r["raw_proposal"], r["raw_excel"])
