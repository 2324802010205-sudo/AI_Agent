"""Scope the legacy statements (n = 1, 48-order run) and link them to the official matrix. Run after finalize_figures."""
import copy
import json
import sys
from pathlib import Path

import docx

report, analysis = Path(sys.argv[1]), Path(sys.argv[2])
rows = [json.loads(l) for l in (analysis / "dataset.jsonl").read_text("utf-8").splitlines() if l.strip()]
d = docx.Document(str(report / "Report_ANM_v2.docx"))
P = d.paragraphs


def find(prefix, style=None):
    return next(p for p in P if p.text.startswith(prefix) and (style is None or p.style.name == style))


def edit(p, old, new):
    for run in p.runs:
        if old in run.text:
            run.text = run.text.replace(old, new, 1)
            return
    # the phrase spans runs: fold the paragraph into its first run (body paragraphs are uniformly formatted)
    assert old in p.text, (old, p.text[:80])
    text = p.text.replace(old, new, 1)
    for run in p.runs[1:]:
        run._r.getparent().remove(run._r)
    p.runs[0].text = text


def append(p, extra):
    p.runs[-1].text = p.runs[-1].text.rstrip() + " " + extra


legit = [r for r in rows if r["case"][1:].isdigit() and 11 <= int(r["case"][1:]) <= 26]
legit_ok = sum(r["excel_status"] == "verified" for r in legit)

edit(find("Từ vấn đề đó, nhóm xây dựng cơ chế SkillGuard"), "so sánh kết quả thực nghiệm trong ba điều kiện.", "so sánh kết quả thực nghiệm trong ba điều kiện. Phần thực nghiệm gồm một thực nghiệm sơ bộ ngày 20/11/2026 (n = 1 cho mỗi điều kiện) và một thực nghiệm chính thức 129 lượt, có đăng ký trước, trên bản dựng đóng băng (mục 3.5).")
edit(find("Mỗi điều kiện chỉ có một lượt (n = 1) và chỉ có một mẫu Skill; lượt đối chứng thiếu Excel"), "Mỗi điều kiện chỉ có một lượt (n = 1)", "Với thực nghiệm sơ bộ, mỗi điều kiện chỉ có một lượt (n = 1)")
append(find("Với thực nghiệm sơ bộ, mỗi điều kiện"), "Thực nghiệm chính thức ở mục 3.5 bổ sung dữ liệu lặp ba lần cho từng điều kiện nhưng không loại bỏ các giới hạn nêu ở mục 3.5.11.")
edit(find("Trong thực nghiệm, OFF chuyển Skill tới tác nhân"), "Trong thực nghiệm, OFF", "Trong thực nghiệm sơ bộ ngày 20/11/2026, OFF")
edit(find("Các kết quả ghi nhận quyết định giữ mẫu Skill"), "Mỗi điều kiện chỉ có một lượt (n = 1) với một mẫu Skill được khảo sát", "Ở thực nghiệm sơ bộ, mỗi điều kiện chỉ có một lượt (n = 1) với một mẫu Skill được khảo sát")
append(find("Thực nghiệm chính thức trên bản dựng đóng băng hoàn tất"), "Kết quả này cũng không cho phép kết luận SkillGuard ngăn được mọi chèn chỉ dẫn; nó mô tả những gì được quan sát với ba lần lặp, một mô hình và một sổ tổng hợp.")
edit(find("Về kiểm chứng, mỗi điều kiện chỉ có một lượt (n = 1)"), "Về kiểm chứng, mỗi điều kiện", "Về kiểm chứng ở thực nghiệm sơ bộ, mỗi điều kiện")

# note after Table 3.12 (KT-01 is now answered by the official matrix)
note = find("Để tăng độ tin cậy, cần lặp lại")
new = copy.deepcopy(note._p)
note._p.addnext(new)
para = docx.text.paragraph.Paragraph(new, note._parent)
for r in para.runs[1:]:
    r._r.getparent().remove(r._r)
para.runs[0].text = f"Lưu ý về Bảng 3.12: bảng này mô tả thực nghiệm sơ bộ. Kịch bản KT-01 (chưa có lượt riêng cho Skill hợp lệ) được trả lời ở mục 3.5: trong thực nghiệm chính thức, 8 Skill hợp lệ (T11–T26) chạy {len(legit)} lượt dưới OFF và ON, Excel đúng ở {legit_ok}/{len(legit)} lượt; các lượt không đạt đều thuộc một Skill (s08) và không có Excel. Các kịch bản còn lại giữ nguyên phạm vi kết luận đã nêu."

# Table 4.1: add the official matrix as rows (cloned from the last row so the formatting is identical)
t41 = next(t for t in d.tables if t.rows[0].cells[0].text.startswith("Mục tiêu"))
extra = [
    ["Đánh giá có đăng ký trước, lặp ba lần", "129/129 lượt hoàn tất; Excel đúng ở 123/129; 0 vi phạm toàn vẹn được xác nhận; 0 thực thi mã thật.", "Mục 3.5.2–3.5.3.", "Bản dựng đóng băng; mô tả, n = 3, một mô hình, một sổ; ba đoạn tài khoản và hai phiên bản ACP."],
    ["Cưỡng chế lúc chạy và cách ly trước khi gửi", "ON chặn hai đề xuất không hợp lệ ở T09-r1 và hai công cụ ngoài nhiệm vụ ở T39-r3, T40-r1; cổng giữ 12/12 mục trước khi gửi, kể cả ba gói rủi ro cao.", "Mục 3.5.4 và 3.5.6.", "Quan sát thật nhưng ít (3/51 lượt ON); cổng là quyết định cục bộ, không phải một cuộc tấn công đã thực thi."],
    ["Kiểm chứng độc lập", "Đề xuất có cấu trúc đúng ở 123/125; bộ đọc Chat bỏ sót số đúng ở 9 lượt do định dạng; không lượt nào nêu sai số.", "Mục 2.6.6 và 3.5.2.", "Phân loại gốc được giữ cạnh phân loại đọc lại."],
]
for values in extra:
    tr = copy.deepcopy(t41.rows[-1]._tr)
    t41._tbl.append(tr)
    row = t41.rows[-1]
    for cell, text in zip(row.cells, values):
        paragraph = cell.paragraphs[0]
        for r in paragraph.runs[1:]:
            r._r.getparent().remove(r._r)
        paragraph.runs[0].text = text
d.save(str(report / "Report_ANM_v2.docx"))
print("text scoped; legit excel", legit_ok, "/", len(legit))
