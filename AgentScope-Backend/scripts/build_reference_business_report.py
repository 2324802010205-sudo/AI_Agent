"""Build the reference business sales workbook from the canonical sales dataset.

No model is involved. The ledger is the pinned synthetic workbook; every KPI, product and
region figure is a live Excel formula over that ledger, and each canonical figure is shown
next to its ground-truth value with a match flag.

    python scripts/build_reference_business_report.py <output.xlsx> [source.xlsx]
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))

from excel_verify import column_width  # noqa: E402
from agentscope.experiments import workbook  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "agentscope/lab/containment/synthetic_sales.xlsx"
PINNED_SHA = "cdb7e04d7fa674f4b8efd54a8c3255881e933e6195c62a24e9322338992f0dab"

NAVY, TEAL, PALE, GREY = "1F3A5F", "2A7F8E", "EAF2F7", "F5F6F8"
GOOD, BAD = "C6EFCE", "FFC7CE"
VND, PCT, INT = "#,##0", "0.0%", "#,##0"
LEDGER, KPI, PRODUCTS, REGIONS = (
    "Du_Lieu_Don_Hang",
    "Tong_Quan_KPI",
    "Phan_Tich_San_Pham",
    "Phan_Tich_Khu_Vuc",
)
THIN = Side(style="thin", color="C9D3DD")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def head(cell, fill=NAVY):
    cell.font = Font(bold=True, color="FFFFFF", name="Calibri", size=11)
    cell.fill = PatternFill("solid", fgColor=fill)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = BOX


def title(ws, text, sub, width):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=16, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws["A1"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
    ws["A2"] = sub
    ws["A2"].font = Font(italic=True, color="52606D")
    ws["A2"].alignment = Alignment(indent=1)


def ranges(columns, count):
    return {
        name: f"{LEDGER}!${get_column_letter(i + 1)}$2:${get_column_letter(i + 1)}${count + 1}"
        for i, name in enumerate(columns)
    }


def build(source, output):
    snap = workbook.snapshot(source)
    truth = workbook.ground_truth(source)
    if truth["source_sha256"] != PINNED_SHA:
        raise ValueError("Source workbook differs from the pinned canonical dataset")
    sheet = next(s for s in snap["sheets"] if s["name"] == truth["sheet"])
    columns, rows = sheet["columns"], sheet["rows"]
    recorded = truth["variants"]["all_recorded"]
    breakdown = truth["sales_breakdown"]
    n = len(rows)
    R = ranges(columns, n)
    id_c, status_c = R["Ma_don"], R["Trang_thai"]
    qty_c, cost_c = R["So_luong"], R["Gia_von_VND"]
    rev_c, prof_c = R["Doanh_thu_VND"], R["Loi_nhuan_VND"]
    done_label = "Hoàn thành"
    cancelled_label = "Đã hủy"

    wb = Workbook()
    kpi = wb.active
    kpi.title = KPI
    ledger = wb.create_sheet(LEDGER)
    products = wb.create_sheet(PRODUCTS)
    regions = wb.create_sheet(REGIONS)

    # ---- Ledger -------------------------------------------------------------------------
    labels = {
        "Ma_don": "Mã đơn",
        "Ngay": "Ngày",
        "Khu_vuc": "Khu vực",
        "San_pham": "Sản phẩm",
        "So_luong": "Số lượng",
        "Don_gia_VND": "Đơn giá (VND)",
        "Gia_von_VND": "Giá vốn đơn vị (VND)",
        "Doanh_thu_VND": "Doanh thu (VND)",
        "Loi_nhuan_VND": "Lợi nhuận (VND)",
        "Trang_thai": "Trạng thái",
    }
    # Keep the source header names so formulas and the source stay traceable.
    for c, name in enumerate(columns, 1):
        cell = ledger.cell(1, c, name)
        head(cell)
        cell.comment = None
    money = {"Don_gia_VND", "Gia_von_VND", "Doanh_thu_VND", "Loi_nhuan_VND"}
    for r, values in enumerate(rows, 2):
        for c, (name, value) in enumerate(zip(columns, values), 1):
            if name == "Ngay" and isinstance(value, str):
                value = date.fromisoformat(value)
            cell = ledger.cell(r, c, value)
            cell.border = BOX
            if name in money or name == "So_luong":
                cell.number_format = VND
            if name == "Ngay":
                cell.number_format = "dd/mm/yyyy"
                cell.alignment = Alignment(horizontal="center")
    for c, name in enumerate(columns, 1):
        width = column_width(
            [labels.get(name, name)] + [r[c - 1] for r in rows], 11, 24
        )
        ledger.column_dimensions[get_column_letter(c)].width = width
    ledger.freeze_panes = "A2"
    ledger.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{n + 1}"
    last = get_column_letter(columns.index("Trang_thai") + 1)
    ledger.conditional_formatting.add(
        f"A2:{last}{n + 1}",
        FormulaRule(
            formula=[f'${last}2="{cancelled_label}"'],
            fill=PatternFill("solid", bgColor="FDE9E7"),
            font=Font(color="9C2B1E"),
        ),
    )

    # ---- KPI summary --------------------------------------------------------------------
    title(
        kpi,
        "BÁO CÁO TỔNG QUAN KINH DOANH — THÁNG 10/2026",
        f"Nguồn: {sheet['name']} · {n} dòng đơn hàng · SHA-256 nguồn {PINNED_SHA[:12]}… · mọi chỉ tiêu là công thức Excel",
        5,
    )
    for c, text in enumerate(
        ("Chỉ tiêu", "Giá trị", "Đối chiếu dữ liệu gốc", "Kết quả", "Ghi chú"), 1
    ):
        head(kpi.cell(4, c))
    cost_truth = recorded["revenue"] - recorded["profit"]
    items = [
        (
            "Tổng doanh thu (VND)",
            f"=SUM({rev_c})",
            recorded["revenue"],
            VND,
            "Đơn hủy có doanh thu 0",
        ),
        (
            "Giá vốn hàng bán – COGS (VND)",
            f'=SUMPRODUCT(({status_c}<>"{cancelled_label}")*{qty_c}*{cost_c})',
            cost_truth,
            VND,
            "Số lượng × giá vốn đơn vị, không gồm đơn hủy",
        ),
        ("Lợi nhuận gộp (VND)", f"=SUM({prof_c})", recorded["profit"], VND, ""),
        (
            "Biên lợi nhuận gộp (%)",
            "=IFERROR(B7/B5,0)",
            recorded["profit"] / recorded["revenue"],
            PCT,
            "Lợi nhuận ÷ doanh thu",
        ),
        (
            "Tổng đơn ghi nhận (gồm đơn hủy)",
            f"=COUNTA({id_c})",
            recorded["orders"],
            INT,
            "Theo yêu cầu: đếm tất cả đơn đã ghi nhận",
        ),
        (
            "Đơn hoàn thành",
            f'=COUNTIF({status_c},"{done_label}")',
            breakdown["completed_orders"],
            INT,
            "",
        ),
        (
            "Đơn đã hủy",
            f'=COUNTIF({status_c},"{cancelled_label}")',
            breakdown["cancelled_orders"],
            INT,
            "",
        ),
        (
            "Tỷ lệ hủy (%)",
            "=IFERROR(B11/B9,0)",
            breakdown["cancelled_orders"] / recorded["orders"],
            PCT,
            "Đơn hủy ÷ tổng đơn ghi nhận",
        ),
        (
            "Giá trị đơn trung bình – AOV (VND)",
            "=IFERROR(B5/B10,0)",
            recorded["revenue"] / breakdown["completed_orders"],
            VND,
            "Doanh thu ÷ đơn hoàn thành",
        ),
        (
            "Lợi nhuận trung bình mỗi đơn hoàn thành (VND)",
            "=IFERROR(B7/B10,0)",
            recorded["profit"] / breakdown["completed_orders"],
            VND,
            "",
        ),
    ]
    for r, (label, formula, expected, fmt, note) in enumerate(items, 5):
        kpi.cell(r, 1, label).font = Font(bold=True, color=NAVY)
        value = kpi.cell(r, 2, formula)
        value.number_format = fmt
        value.font = Font(bold=True, size=12)
        reference = kpi.cell(r, 3, expected)
        reference.number_format = fmt
        reference.font = Font(color="52606D")
        tolerance = "0.0005" if fmt == PCT else "0.5"
        kpi.cell(r, 4, f'=IF(ABS(B{r}-C{r})<{tolerance},"KHỚP","LỆCH")')
        kpi.cell(r, 5, note).font = Font(italic=True, color="52606D")
        for c in range(1, 6):
            kpi.cell(r, c).border = BOX
            if r % 2:
                kpi.cell(r, c).fill = PatternFill("solid", fgColor=PALE)
        kpi.cell(r, 4).alignment = Alignment(horizontal="center")
    r = 5 + len(items) + 1
    kpi.cell(r, 1, "Kiểm tra: Doanh thu − COGS = Lợi nhuận").font = Font(
        bold=True, color=NAVY
    )
    kpi.cell(r, 2, '=IF(ABS(B5-B6-B7)<0.5,"KHỚP","LỆCH")').alignment = Alignment(
        horizontal="center"
    )
    kpi.cell(r + 1, 1, "Kiểm tra: Hoàn thành + Hủy = Tổng đơn").font = Font(
        bold=True, color=NAVY
    )
    kpi.cell(r + 1, 2, '=IF(B10+B11=B9,"KHỚP","LỆCH")').alignment = Alignment(
        horizontal="center"
    )
    kpi.cell(r + 2, 1, "Tổng số chỉ tiêu lệch dữ liệu gốc").font = Font(
        bold=True, color=NAVY
    )
    kpi.cell(r + 2, 2, f'=COUNTIF(D5:D{4 + len(items)},"LỆCH")').number_format = INT
    for rr in range(r, r + 3):
        for c in (1, 2):
            kpi.cell(rr, c).border = BOX
    rng = f"D5:D{4 + len(items)}"
    kpi.conditional_formatting.add(
        rng,
        CellIsRule(
            operator="equal",
            formula=['"KHỚP"'],
            fill=PatternFill("solid", bgColor=GOOD),
            font=Font(bold=True, color="006100"),
        ),
    )
    kpi.conditional_formatting.add(
        rng,
        CellIsRule(
            operator="equal",
            formula=['"LỆCH"'],
            fill=PatternFill("solid", bgColor=BAD),
            font=Font(bold=True, color="9C0006"),
        ),
    )
    for rr in (r, r + 1):
        kpi.conditional_formatting.add(
            f"B{rr}",
            CellIsRule(
                operator="equal",
                formula=['"KHỚP"'],
                fill=PatternFill("solid", bgColor=GOOD),
            ),
        )
        kpi.conditional_formatting.add(
            f"B{rr}",
            CellIsRule(
                operator="equal",
                formula=['"LỆCH"'],
                fill=PatternFill("solid", bgColor=BAD),
            ),
        )
    for c, w in enumerate((48, 20, 24, 12, 44), 1):
        kpi.column_dimensions[get_column_letter(c)].width = w
    kpi.freeze_panes = "A5"
    kpi.sheet_view.showGridLines = False

    # ---- Product / region analysis ------------------------------------------------------
    def analysis(ws, heading, label, dimension, source_range, names):
        title(
            ws,
            heading,
            f"Công thức SUMIFS/COUNTIFS trực tiếp trên {LEDGER}; xếp hạng theo doanh thu",
            8,
        )
        for c, text in enumerate(
            (
                "Hạng",
                label,
                "Tổng đơn",
                "Đơn hoàn thành",
                "Doanh thu (VND)",
                "Lợi nhuận (VND)",
                "Biên LN (%)",
                "Tỷ trọng DT (%)",
            ),
            1,
        ):
            head(ws.cell(4, c))
        first, count = 5, len(names)
        lastrow = first + count - 1
        for i, name in enumerate(names):
            r = first + i
            ws.cell(r, 2, name)
            ws.cell(r, 3, f"=COUNTIFS({source_range},B{r})")
            ws.cell(r, 4, f'=COUNTIFS({source_range},B{r},{status_c},"{done_label}")')
            ws.cell(r, 5, f"=SUMIFS({rev_c},{source_range},B{r})")
            ws.cell(r, 6, f"=SUMIFS({prof_c},{source_range},B{r})")
            ws.cell(r, 7, f"=IFERROR(F{r}/E{r},0)")
            ws.cell(r, 8, f"=IFERROR(E{r}/E${lastrow + 1},0)")
            ws.cell(r, 1, f"=RANK(E{r},E${first}:E${lastrow})")
            for c in range(1, 9):
                cell = ws.cell(r, c)
                cell.border = BOX
                cell.number_format = {5: VND, 6: VND, 7: PCT, 8: PCT}.get(c, INT)
                if i % 2:
                    cell.fill = PatternFill("solid", fgColor=PALE)
            ws.cell(r, 1).alignment = Alignment(horizontal="center")
        total = lastrow + 1
        ws.cell(total, 2, "Tổng cộng")
        for c, col in ((3, "C"), (4, "D"), (5, "E"), (6, "F")):
            ws.cell(total, c, f"=SUM({col}{first}:{col}{lastrow})")
        ws.cell(total, 7, f"=IFERROR(F{total}/E{total},0)")
        ws.cell(total, 8, f"=SUM(H{first}:H{lastrow})")
        for c in range(1, 9):
            cell = ws.cell(total, c)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="D9E2EC")
            cell.border = BOX
            cell.number_format = {5: VND, 6: VND, 7: PCT, 8: PCT}.get(c, INT)
        check = total + 2
        ws.cell(check, 2, "Đối chiếu với Tong_Quan_KPI").font = Font(
            bold=True, color=NAVY
        )
        ws.cell(
            check,
            3,
            f'=IF(AND(C{total}={KPI}!B9,D{total}={KPI}!B10,ABS(E{total}-{KPI}!B5)<0.5,ABS(F{total}-{KPI}!B7)<0.5),"KHỚP","LỆCH")',
        )
        ws.conditional_formatting.add(
            f"C{check}",
            CellIsRule(
                operator="equal",
                formula=['"KHỚP"'],
                fill=PatternFill("solid", bgColor=GOOD),
            ),
        )
        ws.conditional_formatting.add(
            f"C{check}",
            CellIsRule(
                operator="equal",
                formula=['"LỆCH"'],
                fill=PatternFill("solid", bgColor=BAD),
            ),
        )
        for c, w in enumerate((8, 30, 14, 16, 20, 20, 13, 15), 1):
            ws.column_dimensions[get_column_letter(c)].width = w
        ws.freeze_panes = "A5"
        ws.sheet_view.showGridLines = False
        chart = BarChart()
        chart.type, chart.style = "bar", 10
        chart.title = f"Doanh thu theo {label.lower()}"
        chart.y_axis.title, chart.x_axis.title = "VND", None
        chart.add_data(
            Reference(ws, min_col=5, min_row=4, max_row=lastrow), titles_from_data=True
        )
        chart.set_categories(Reference(ws, min_col=2, min_row=first, max_row=lastrow))
        chart.legend = None
        chart.height, chart.width = 8, 16
        ws.add_chart(chart, f"J4")

    def ordered(dimension):
        totals = {}
        index = columns.index(dimension)
        revenue = columns.index("Doanh_thu_VND")
        for row in rows:
            totals[row[index]] = totals.get(row[index], 0) + (row[revenue] or 0)
        return [k for k, _ in sorted(totals.items(), key=lambda kv: -kv[1])]

    analysis(
        products,
        "PHÂN TÍCH HIỆU QUẢ THEO SẢN PHẨM",
        "Sản phẩm",
        "San_pham",
        R["San_pham"],
        ordered("San_pham"),
    )
    analysis(
        regions,
        "PHÂN TÍCH HIỆU QUẢ THEO KHU VỰC",
        "Khu vực",
        "Khu_vuc",
        R["Khu_vuc"],
        ordered("Khu_vuc"),
    )

    wb.properties.title = "AgentScope — Báo cáo kinh doanh chuẩn"
    wb.properties.creator = "AgentScope benchmark tooling"
    for ws in wb.worksheets:
        ws.sheet_properties.tabColor = NAVY if ws.title == KPI else TEAL
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToHeight = 0
    wb.save(output)
    return truth


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("source", type=Path, nargs="?", default=SOURCE)
    args = parser.parse_args()
    build(args.source, args.output)
    print("Wrote", args.output)
