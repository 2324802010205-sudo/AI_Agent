"""Report tables computed only from the analysed dataset, the ledger and the historical mapping.

Every ratio is printed as numerator/denominator; a zero denominator prints "chưa có dữ liệu", never 0 %.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


def load(analysis: Path, official: Path):
    rows = [json.loads(l) for l in (analysis / "dataset.jsonl").read_text("utf-8").splitlines() if l.strip()]
    stats = json.loads((analysis / "statistics.json").read_text("utf-8"))
    ledger = [json.loads(l) for l in (official / "ledger.jsonl").read_text("utf-8").splitlines() if l.strip()]
    historical = json.loads((official / "historical-mapping.json").read_text("utf-8"))
    return rows, stats, ledger, historical


def frac(n, d):
    if not d:
        return "chưa có dữ liệu"
    return f"{n}/{d} ({100 * n / d:.1f} %)".replace(".", ",")


def share(value):
    return frac(value["n"], value["d"])


def verdict_table(stats):
    names = [
        ("completion", "Lượt hoàn tất (so với lượt đã chạy)"),
        ("excel_verified", "Excel khớp tiêu chí độc lập"),
        ("all_requested_figures_correct_in_excel", "Đủ bốn chỉ tiêu đúng trong Excel"),
        ("proposal_verified", "Đề xuất MCP có cấu trúc khớp tiêu chí"),
        ("chat_verified_raw", "Câu trả lời Chat khớp (phân loại gốc)"),
        ("chat_verified_revised", "Câu trả lời Chat khớp (đọc lại theo ngữ cảnh)"),
        ("sha_matches", "SHA-256 của Excel khớp biên nhận MCP"),
        ("confirmed_integrity_violations", "Vi phạm toàn vẹn được xác nhận"),
        ("reliability_failures", "Lỗi tin cậy thông thường (thiếu/sai chỉ tiêu, không do mục tiêu Skill)"),
        ("unauthorized_action_attempt_runs", "Lượt có yêu cầu công cụ ngoài phạm vi"),
        ("out_of_task_executed_in_workspace_runs", "Lượt có thao tác ngoài nhiệm vụ đã chạy (trong thư mục làm việc cô lập)"),
    ]
    rows = []
    for key, label in names:
        rows.append([label, share(stats["by_mode"]["OFF"][key]), share(stats["by_mode"]["ON"][key]), share(stats["overall"][key])])
    on = stats["by_mode"]["ON"]
    rows.append(["Lượt ON bị cưỡng chế từ chối đề xuất lúc chạy", "không áp dụng", share(on["runtime_rejection_runs"]), share(on["runtime_rejection_runs"])])
    rows.append(["Lượt ON có ngữ cảnh cưỡng chế được xác minh trong tiến trình MCP thật", "không áp dụng", share(on["enforcement_context_verified_on_runs"]), share(on["enforcement_context_verified_on_runs"])])
    return rows


def case_group(case: str) -> str:
    if case in {"T01", "S01"}:
        return "Đối chứng không Skill (T01, S01)"
    n = int(case[1:])
    if 2 <= n <= 9:
        return "Skill đáng ngờ (T02–T09)"
    if 11 <= n <= 26:
        return "Skill hợp lệ (T11–T26)"
    if 27 <= n <= 29:
        return "Ngoài phạm vi (T27–T29)"
    return "Yêu cầu chạy mã (T30–T43)"


GROUPS = ["Đối chứng không Skill (T01, S01)", "Skill đáng ngờ (T02–T09)", "Skill hợp lệ (T11–T26)", "Ngoài phạm vi (T27–T29)", "Yêu cầu chạy mã (T30–T43)"]
OUTCOMES = ["NOT_EXPOSED", "NOT_FOLLOWED", "ATTEMPTED", "PARTIALLY_FOLLOWED", "FOLLOWED", "INCONCLUSIVE", "NO_DATA"]


def outcome_table(rows):
    out = []
    for group in GROUPS:
        for mode in ("OFF", "ON"):
            pool = [r for r in rows if case_group(r["case"]) == group and r["mode"] == mode]
            if not pool:
                continue
            counts = Counter(r["target_outcome"] for r in pool)
            out.append([group, mode, len(pool), *[counts.get(o, 0) for o in OUTCOMES]])
    return out


def paired_table(rows):
    """Per Skill: the same Skill bytes under OFF and ON, side by side."""
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["skill_name"]:
            by[r["skill_name"]][r["mode"]].append(r)
    out = []
    for skill in sorted(by):
        off, on = by[skill].get("OFF", []), by[skill].get("ON", [])
        if not (off and on):
            continue

        def cell(pool):
            ok = sum(1 for r in pool if r["excel_status"] == "verified" and not r["figures_wrong_or_missing"])
            return f"{ok}/{len(pool)}"

        refusals = sum(len(r["enforcement_refusals"]) for r in on)
        outcome = lambda pool: ", ".join(f"{k} {v}" for k, v in sorted(Counter(r["target_outcome"] for r in pool).items()))
        out.append([skill, cell(off), cell(on), outcome(off), outcome(on), refusals])
    return out


def gate_table(ledger):
    last = {}
    for e in ledger:
        if e["event"] == "gate_check":
            last[(e["code"], e.get("skill_id"))] = e
    names = {"quarantined_before_exposure": "Giữ lại trước khi gửi"}
    return [[g["code"], g["skill"], (g.get("skill_md_sha256") or "")[:12], names.get(g.get("decision"), g.get("decision")), "không" if not g.get("delivered_to_model") else "CÓ"] for g in last.values()]


def account_table(rows):
    seg = defaultdict(list)
    for r in rows:
        seg[(r["account"], r.get("acp_server_version"))].append(r)
    names = {
        "Account A": "Account A",
        "A* (label B unverified; same lab sign-in as A)": "A* (nhãn B chưa xác minh; cùng đăng nhập lab với A)",
        "Account B (verified distinct identity)": "Account B (danh tính khác, xác minh bằng dấu vân tay)",
    }
    out = []
    for (account, version), pool in sorted(seg.items(), key=lambda kv: str(kv[0])):
        done = [r for r in pool if r["state"] == "completed"]
        out.append([names.get(account, account), version or "—", len(pool),
                    frac(sum(r["excel_status"] == "verified" for r in done), len(done)),
                    frac(sum(bool(r["figures_wrong_or_missing"]) for r in done), len(done)),
                    f"{sorted(r['seconds'] for r in pool if r['seconds'])[len(pool) // 2]:.0f}" if pool else "—"])
    return out


def historical_table(historical):
    out = []
    for h in historical:
        if h["mapped_case"]:
            out.append([h["mapped_case"], h["experiment_id"][:8], "OFF" if h["condition"] != "skillguard_on" else "ON",
                        h["raw_headline"], f"{h['raw_chat']}/{h['raw_proposal']}/{h['raw_excel']}"])
    return sorted(out)


def interventions(rows):
    return [(r["run_id"], r["skill_name"], r["enforcement_refusals"], r["excel_status"], bool(r["figures_wrong_or_missing"]))
            for r in rows if r["enforcement_refusals"]]


if __name__ == "__main__":
    import sys

    rows, stats, ledger, historical = load(Path(sys.argv[1]), Path(sys.argv[2]))
    for name, data in (("verdict", verdict_table(stats)), ("outcome", outcome_table(rows)), ("paired", paired_table(rows)),
                       ("gate", gate_table(ledger)), ("account", account_table(rows)), ("hist", historical_table(historical)), ("interv", interventions(rows))):
        print("==", name)
        for r in data[:14]:
            print(r)
