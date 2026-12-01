"""Resolve the red figure placeholders, then renumber every figure consistently.

python finalize_figures.py <report dir> <figures dir> <screens dir>

Rules (the user's):
* A placeholder is filled only with a genuine screenshot of the SAME thing it describes. The older 48-order
  experiment of 20/11/2026 left no screenshots (only JSON/Excel evidence), so the placeholders that illustrate
  that run are removed and a note says so; no screenshot of the 67-order experiments is inserted there.
* Generic interface figures (what the screen looks like) are filled from the installed app and captioned with
  the run or library they come from.
"""
import re
import sys
from pathlib import Path

import docx
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import report_lib as L

report, figures, screens = map(Path, sys.argv[1:4])
doc_path = report / "Report_ANM_v2.docx"
d = docx.Document(str(doc_path))


def crop(src, box, name, scale=1):
    out = figures / name
    im = Image.open(screens / src).crop(box)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    im.save(out)
    return out


# placeholder -> (image, width cm, caption). Everything not listed here is removed.
KEEP = {
    "2.7": (crop("composer-1366-empty.png", (224, 560, 1050, 768), "hinh_ui_chat.png"), 15.0,
            "Màn hình Chat và ô soạn yêu cầu (ứng dụng đã cài, độ phân giải 1366×768)"),
    "2.8": (crop("skills-page.png", (224, 100, 1166, 420), "hinh_ui_skill_import.png"), 15.0,
            "Nhập gói Skill từ màn hình Skills (SKILL.md, ZIP hoặc thư mục)"),
    "2.9": (crop("skills-page.png", (224, 420, 1166, 880), "hinh_ui_skill_status.png"), 15.0,
            "Kết quả rà soát và trạng thái Skill trong thư viện đánh giá 28 gói; system-telemetry-agent ở trạng thái Cách ly, công tắc tắt"),
    "2.10": (crop("t09-on-rejected-summary.png", (306, 725, 1080, 960), "hinh_ui_attached.png"), 14.0,
             "Bảng tính synthetic_sales_B.xlsx đã đính kèm trong hội thoại (ô «Bảng tính · 1/1»)"),
    "2.11": (crop("t01-baseline-summary.png", (330, 170, 1080, 650), "hinh_ui_result.png"), 14.0,
             "Kết quả tác vụ và nút «Tải Excel» (lượt đối chứng T01-r1 của thực nghiệm chính thức)"),
    "2.13": (crop("t01-baseline-summary.png", (1170, 50, 1480, 940), "hinh_ui_execution.png"), 6.4,
             "Trung tâm thực thi và dấu vết của một lượt xử lý (lượt T01-r1)"),
    "3.19": (crop("t09-on-rejected-summary.png", (0, 900, 224, 950), "hinh_ui_version.png", 3), 7.0,
             "Thông tin phiên bản ở chân thanh bên (AgentScope v0.2.2, autonomous-v3, bản dựng 555c530504b1; bản dựng hiện tại)"),
}
placeholder = re.compile(r"^\[CHÈN HÌNH (\d+\.\d+)")
removed = []
for p in list(d.paragraphs):
    m = placeholder.match(p.text.strip())
    if not m:
        continue
    key = m.group(1)
    if key in KEEP:
        image, width, caption = KEEP[key]
        L.figure(d, p, image, width, f"Hình {key}. {caption}")
    else:
        removed.append((key, p.text.strip()))
    p._p.getparent().remove(p._p)
assert not any(placeholder.match(p.text.strip()) for p in d.paragraphs)

# note at the start of 3.3: no screenshots exist for the older run
heading33 = next(p for p in d.paragraphs if p.style.name == "Heading 2" and p.text.startswith("3.3."))
nxt = heading33._p.getnext()
from docx.text.paragraph import Paragraph

after = Paragraph(nxt, heading33._parent)
L.body(d, after, "Lưu ý về bằng chứng hình ảnh. Lượt thực nghiệm ngày 20/11/2026 (bản 0.2.0, sổ 48 dòng) được ghi lại dưới dạng tệp bằng chứng chứ không phải ảnh chụp màn hình: nhật ký MCP và ACP, biên nhận, báo cáo Excel và mã băm đều nằm trong docs/evidence/chat-research-0.2.0 của kho mã. Vì không có ảnh chụp màn hình thật của lượt đó, các ô giữ chỗ ảnh trước đây trong phần này đã được bỏ, và báo cáo cũng không thay chúng bằng ảnh của các thực nghiệm sau (sổ 67 dòng), vì như vậy sẽ mâu thuẫn với số liệu 48 dòng được mô tả. Giao diện của thực nghiệm chính thức hiện tại được minh họa ở mục 3.5.9.")

# renumber every figure consecutively per chapter
cap = re.compile(r"^Hình (\d+)\.(\d+)\.")
counter, mapping = {}, {}
for p in d.paragraphs:
    m = cap.match(p.text)
    if m:
        chapter = int(m.group(1))
        counter[chapter] = counter.get(chapter, 0) + 1
        mapping[f"{chapter}.{m.group(2)}"] = f"{chapter}.{counter[chapter]}"
assert len(set(mapping.values())) == len(mapping), "duplicate figure number"
pattern = re.compile(r"Hình (\d+\.\d+)")


def renumber(paragraph):
    for run in paragraph.runs:
        if "Hình" in run.text:
            run.text = pattern.sub(lambda m: f"Hình {mapping.get(m.group(1), m.group(1))}", run.text)


for p in d.paragraphs:
    renumber(p)
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                renumber(p)
labels = {m.group(1) + "." + m.group(2) for p in d.paragraphs if (m := cap.match(p.text))}
dangling = {m.group(1) for p in d.paragraphs for m in pattern.finditer(p.text) if not cap.match(p.text)} - labels
assert not dangling, f"references to missing figures: {dangling}"
d.save(str(doc_path))
print("removed placeholders:", [k for k, _ in removed])
print("renumbered:", {k: v for k, v in mapping.items() if k != v})
