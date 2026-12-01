"""Builds the completely new test workbook (an expense review, nothing like the sales workbooks).
Deterministic: the same bytes every run. Columns, labels and layout are deliberately unlike the earlier ones:
Vietnamese headers with units in brackets, approval states spelled four ways, departments with stray spaces."""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

random.seed(20261202)
out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "inputs" / "AgentScope_Expense_Review.xlsx")
out.parent.mkdir(parents=True, exist_ok=True)
states = ["Đã duyệt", "đã duyệt ", "ĐÃ DUYỆT", "Chờ duyệt", "chờ duyệt", " Từ chối", "Từ chối"]
weights = [14, 8, 5, 9, 4, 3, 4]
departments = ["Kinh doanh", "Kế toán", "Vận hành", "CNTT", "Kinh doanh ", "kế toán"]
items = ["Công tác phí", "Văn phòng phẩm", "Tiếp khách", "Phần mềm", "Đào tạo", "Vận chuyển"]
people = ["An", "Bình", "Châu", "Dũng", "Hà", "Khoa", "Lan", "Minh"]
book = Workbook()
sheet = book.active
sheet.title = "ChiPhi"
sheet.append(["Mã phiếu", "Ngày", "Phòng ban", "Hạng mục", "Số tiền (VND)", "Tình trạng duyệt", "Người đề nghị"])
start = date(2026, 9, 1)
for number in range(1, 61):
    sheet.append([
        f"CP-{number:03d}", (start + timedelta(days=random.randint(0, 80))).isoformat(),
        random.choice(departments), random.choice(items), random.randrange(150, 9000) * 1000,
        random.choices(states, weights)[0], random.choice(people),
    ])
book.save(out)
print(out)
