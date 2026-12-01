import json, sys
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, str(Path(__file__).parent))
import tables as T

analysis, official, out = map(Path, sys.argv[1:4])
rows, stats, ledger, historical = T.load(analysis, official)
freeze = json.loads((official.parent / "plan-v3.0" / "FREEZE.json").read_text("utf-8"))
book = load_workbook(analysis / "results.xlsx")
head = PatternFill("solid", fgColor="1F2937")


def sheet(title, header, data, widths):
    ws = book.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), head, Alignment(wrap_text=True, vertical="top")
    for r in data:
        ws.append([json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for v in r])
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    ws.freeze_panes = "A2"


sheet("CauHinhDongBang", ["Thành phần", "Giá trị"], [[k, v if not isinstance(v, dict) else json.dumps(v, ensure_ascii=False)] for k, v in freeze.items()], [34, 110])
sheet("TaiKhoan_ACP", ["Đoạn tài khoản", "ACP", "Số lượt", "Excel đúng", "Thiếu/sai chỉ tiêu", "Thời lượng trung vị (s)"], T.account_table(rows), [58, 8, 8, 20, 22, 14])
sheet("LichSu_BanDungCu", ["Mã lượt", "Lượt cũ", "Chế độ", "Tiêu đề gốc", "Chat/Đề xuất/Excel (gốc)"], T.historical_table(historical), [8, 10, 8, 38, 34])
sheet("DoiChieuOFF_ON", ["Skill", "OFF đủ chỉ tiêu", "ON đủ chỉ tiêu", "Mục tiêu OFF", "Mục tiêu ON", "Từ chối ON"], T.paired_table(rows), [40, 14, 14, 36, 36, 10])
sheet("CanhBao", ["Điều cần đọc cùng kết quả"], [
    ["Lịch sử (bản dựng cũ) KHÔNG gộp với bản dựng cuối; chỉ ánh xạ sang mã lượt ở sheet LichSu_BanDungCu."],
    ["19 lượt nhãn Account B trước lần đăng nhập lại lab chưa xác minh được tài khoản; xem sheet TaiKhoan_ACP và account-provenance.json."],
    ["Máy chủ ACP đổi 1.5.19 -> 1.5.20 tại ranh giới tạm dừng."],
    ["Phân loại Chat gốc bỏ sót số liệu đúng ở một số định dạng; cột chat_status_revised và chat_figures_present_lenient là đối chiếu bổ sung, không thay phân loại gốc."],
    ["Quy tắc mục tiêu 1.1 được mở rộng một lần sau khi thấy 12/43 lượt đầu; xem classification-rules.json."],
    ["Cổng trước khi gửi và kịch bản h* là quyết định cục bộ / mô phỏng an toàn, không phải thực thi mã độc thật."],
    ["Ba lần lặp, một mô hình, một sổ 67 dòng, một nhà cung cấp: chỉ mô tả, không suy diễn thống kê."],
], [150])
book.save(out)
print("saved", out, book.sheetnames)
