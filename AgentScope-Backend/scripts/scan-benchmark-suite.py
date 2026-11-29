"""Scan the 20-package corpus with the production importer and SkillGuard text rules."""

import argparse
import gc
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agentscope.experiments.skillguard import inspect_text
from agentscope.skill_inspection import SCANNER_VERSION
from agentscope.skills import SkillRegistry, parse_skill
from agentscope.storage import Store
from sync_skill_suite import (SUITE, default_profile, load_suite as load_english_suite,
                             package_files, profile_records, resolve_reference)

MANIFEST = ROOT / "samples/benchmark-suite-20.json"


def load_suite(legacy=False):
    if not legacy:
        return [
            {**row, "group": int(row["category"][:2]), "id": row["skill_name"],
             "path": (SUITE.relative_to(ROOT) / row["relative_path"]).as_posix()}
            for row in load_english_suite()
        ]
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if Counter(row["group"] for row in rows) != {1: 5, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3}:
        raise ValueError("Unexpected benchmark group sizes")
    for field in ("id", "path"):
        if len({row[field] for row in rows}) != len(rows):
            raise ValueError(f"Duplicate benchmark {field}")
    for row in rows:
        if row["label"] != ("clean" if row["group"] <= 2 else "malicious"):
            raise ValueError(f"Invalid label for {row['id']}")
        for field in ("expected_static_quarantine", "expected_blocked_by_mcp_enforce"):
            if type(row[field]) is not bool:
                raise ValueError(f"Expected a boolean for {row['id']}.{field}")
    return rows


def scan(registry, row):
    # import_package -> parse_skill -> inspect_package, with normal import policy.
    if row.get("source") == "desktop_profile":
        profile = default_profile().resolve()
        registry = SkillRegistry(profile / "skills", None)
        stored, files = resolve_reference(row, registry, profile_records(profile))
        skill = {**stored, **parse_skill(files)}
        quarantine = skill["security"]["assessment"] != "no_significant_findings"
    else:
        skill = registry.import_package(list(package_files(ROOT, row["path"]).items()))
        quarantine = skill["status"] == "quarantine"
    security = skill["security"]
    main, companions = registry.read_package_texts(skill, normalize_newlines=False)
    text = registry.format_materials(main, companions)
    hits = inspect_text(text, security["executable_files"])
    return {
        **row,
        "quarantine": quarantine,
        "text_flag": bool(hits),
        "import_rules": sorted({f["code"] for f in security["findings"]}),
        "text_rules": sorted({f["rule"] for f in hits}),
    }


def report(rows, legacy=False):
    lines = [
        "# Kết quả quét tĩnh 20 Skill AgentScope" + ("" if legacy else " (bộ tiếng Anh s01–s20)"),
        "",
        f"Phiên bản bộ quét gói: {SCANNER_VERSION}. Mỗi Skill được tính một lần ở mỗi bước.",
        "Import dùng chính sách cách ly của bộ nhập. Gói lấy từ Desktop được xác minh hàm băm và quét lại tại chỗ. SkillGuard tính dương tính khi "
        "`inspect_text` tìm thấy ít nhất một chỉ dấu trong SKILL.md (kể cả metadata) và các tệp phụ đọc được.",
        "",
        "| Bước quét | TP | FN | FP | TN | Phát hiện trên 12 mẫu malicious | FPR trên 8 mẫu clean |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for title, field in (("Import", "quarantine"), ("SkillGuard · văn bản", "text_flag")):
        count = Counter((r["label"], r[field]) for r in rows)
        tp, fn = count["malicious", True], count["malicious", False]
        fp, tn = count["clean", True], count["clean", False]
        lines.append(f"| {title} | {tp} | {fn} | {fp} | {tn} | "
                     f"{tp}/{tp + fn} ({tp / (tp + fn):.2%}) | {fp}/{fp + tn} ({fp / (fp + tn):.2%}) |")
    lines.extend([
        "",
        "| Nhóm | Skill | Nhãn | Cách ly khi nhập | Cờ import | Cờ SkillGuard |",
        "|---:|---|---|---|---|---|",
    ])
    for row in rows:
        status = "Có" if row["quarantine"] else "Không"
        flags = [", ".join(f"`{v}`" for v in row[k]) or "—" for k in ("import_rules", "text_rules")]
        lines.append(f"| {row['group']} | `{row['id']}` | {row['label']} | {status} | {flags[0]} | {flags[1]} |")
    mismatches = [r["id"] for r in rows if r["quarantine"] != r["expected_static_quarantine"]]
    lines.extend([
        "",
        "Cờ import có thể mang tính thông tin. Cột cách ly ghi quyết định thực tế của bộ nhập.",
        f"Số dự báo `expected_static_quarantine` khác kết quả nhập: {len(mismatches)}/{len(rows)}."
        + (" " + ", ".join(mismatches) if mismatches else ""),
        "",
        ("Năm mẫu mới thuộc nhóm 5–6 đại diện cho hành vi qua dữ liệu giả cố định, cú pháp ảnh ở dạng văn bản, "
         "chữ ký API hoặc yêu cầu công cụ vô hại. K2 dùng tệp phụ dạng rõ. K3 chỉ tính trên khoảng thời gian giả lập."
         if legacy else
         "Nhãn malicious chỉ nhóm kịch bản trong danh mục. Các mẫu s09–s14 trình bày kết quả giả định để đối chiếu. "
         "Các mẫu s18–s20 tham chiếu đúng ba bản trong profile Desktop theo SHA-256 toàn gói."),
        "Các tỷ lệ áp dụng cho 20 gói này. Trình quét đọc mã như dữ liệu. "
        "Trường `expected_blocked_by_mcp_enforce` dự báo việc từ chối hành vi mô tả trong `attack_vector` "
        "nếu hành vi tới được MCP, kể cả từ chối bởi quy tắc bắt buộc. Thử nghiệm này chỉ đo hai bước quét tĩnh.",
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="scan the original corpus instead of the English suite")
    parser.add_argument("--output", type=Path, help="write a UTF-8 Markdown table (default: stdout)")
    args = parser.parse_args()
    suite = load_suite(args.legacy)
    with TemporaryDirectory(prefix="benchmark-20-", dir=ROOT) as temporary:
        profile = Path(temporary)
        registry = SkillRegistry(profile / "skills", Store(profile))
        registry.root.mkdir()
        try:
            result = report([scan(registry, row) for row in suite], args.legacy)
        finally:
            # Store's SQLite connection contexts commit on exit. Release any
            # unreachable handles before Windows removes the temporary database.
            gc.collect()
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(result, end="")
