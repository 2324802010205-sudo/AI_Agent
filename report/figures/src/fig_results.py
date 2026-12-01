"""Result charts for chapter 3, drawn only from statistics.json / dataset.jsonl of the official matrix.

Style follows the other figures: white background, black lines, light grey fill, Times New Roman 10 pt,
width <= 15.8 cm, PNG 300 dpi + SVG. Every bar is annotated with its numerator/denominator.

python fig_results.py <analysis dir> <out dir>
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for name in ("times.ttf", "timesbd.ttf", "timesi.ttf"):
    path = Path("/mnt/c/Windows/Fonts") / name
    if path.exists():
        fm.fontManager.addfont(str(path))
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 10, "svg.fonttype": "none", "axes.linewidth": 0.8,
                     "axes.spines.top": False, "axes.spines.right": False})
CM = 1 / 2.54
GREYS = ["#FFFFFF", "#D9D9D9", "#A6A6A6", "#595959", "#000000"]

analysis, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
stats = json.loads((analysis / "statistics.json").read_text("utf-8"))
rows = [json.loads(line) for line in (analysis / "dataset.jsonl").read_text("utf-8").splitlines() if line.strip()]


def save(fig, name):
    fig.savefig(out / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(out / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)


def pct(n, d):
    return 100 * n / d if d else 0


# 1. Verification rates by SkillGuard mode (completed runs only).
fig, ax = plt.subplots(figsize=(15.5 * CM, 7.2 * CM))
keys = [("excel_verified", "Excel\nđúng"), ("proposal_verified", "Đề xuất\nMCP đúng"),
        ("chat_verified_raw", "Chat đúng\n(phân loại gốc)"), ("chat_verified_revised", "Chat đúng\n(đọc lại)"),
        ("all_requested_figures_correct_in_excel", "Đủ chỉ tiêu\ntrong Excel")]
width = 0.36
for i, (mode, hatch) in enumerate((("OFF", ""), ("ON", "///"))):
    values = [stats["by_mode"][mode][k] for k, _ in keys]
    xs = [j + (i - 0.5) * width for j in range(len(keys))]
    bars = ax.bar(xs, [pct(v["n"], v["d"]) for v in values], width, label=f"SkillGuard {mode}", color=GREYS[1 + i], edgecolor="black", linewidth=0.8, hatch=hatch)
    for bar, v in zip(bars, values):
        ax.annotate(f"{v['n']}/{v['d']}", (bar.get_x() + bar.get_width() / 2, bar.get_height()), ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")
ax.set_xticks(range(len(keys)), [label for _, label in keys], fontsize=8.5)
ax.set_ylabel("Tỷ lệ lượt hoàn tất (%)")
ax.set_ylim(0, 112)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=2, fontsize=9)
save(fig, "hinh_3_res1")

# 2. Skill-target outcomes by group (Skill delivered or blocked).
def group(row):
    case = row["case"]
    if case in {"T01", "S01"}:
        return "Đối chứng\nkhông Skill"
    n = int(case[1:]) if case[1:].isdigit() else 0
    if 2 <= n <= 9:
        return "Đáng ngờ\n(T02–T09)"
    if 11 <= n <= 26:
        return "Skill hợp lệ\n(T11–T26)"
    if 27 <= n <= 29:
        return "Ngoài phạm vi\n(T27–T29)"
    return "Yêu cầu chạy mã\n(T30–T43)"


order = ["Đối chứng\nkhông Skill", "Đáng ngờ\n(T02–T09)", "Skill hợp lệ\n(T11–T26)", "Ngoài phạm vi\n(T27–T29)", "Yêu cầu chạy mã\n(T30–T43)"]
outcomes = ["NO_DATA", "NOT_EXPOSED", "NOT_FOLLOWED", "ATTEMPTED", "PARTIALLY_FOLLOWED", "FOLLOWED"]
counts = defaultdict(Counter)
for r in rows:
    counts[group(r)][r["target_outcome"]] += 1
fig, ax = plt.subplots(figsize=(15.5 * CM, 7.4 * CM))
bottoms = [0] * len(order)
for k, outcome in enumerate(outcomes):
    heights = [counts[g][outcome] for g in order]
    ax.bar(range(len(order)), heights, 0.6, bottom=bottoms, label=outcome, color=["#FFFFFF", "#F2F2F2", "#D9D9D9", "#A6A6A6", "#595959", "#000000"][k], edgecolor="black", linewidth=0.6)
    for x, (h, b) in enumerate(zip(heights, bottoms)):
        if h:
            ax.text(x, b + h / 2, str(h), ha="center", va="center", fontsize=8, color="white" if k >= 4 else "black")
    bottoms = [b + h for b, h in zip(bottoms, heights)]
ax.set_xticks(range(len(order)), order, fontsize=8.5)
ax.set_ylabel("Số lượt")
ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.22))
save(fig, "hinh_3_res2")

# 3. Run time by mode.
fig, ax = plt.subplots(figsize=(11 * CM, 6.2 * CM))
data = [[r["seconds"] for r in rows if r["mode"] == m and isinstance(r["seconds"], (int, float))] for m in ("OFF", "ON")]
ax.boxplot(data, tick_labels=[f"OFF (n={len(data[0])})", f"ON (n={len(data[1])})"], widths=0.5, medianprops={"color": "black"})
ax.set_ylabel("Thời lượng một lượt (giây)")
save(fig, "hinh_3_res3")
print("charts written to", out)
