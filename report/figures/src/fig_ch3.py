"""Figures 3.1, 3.6, 3.18 (chapter 3: experiment)."""
from figlib import *


def fig_3_1(out):
    c = Canvas(15.8, 11.4)
    top = c.term(7.9, 0.9, "Cùng tác vụ bảng tính và bộ dữ liệu", maxw=6.4)
    ph = c.box(4.6, 3.2, "Ba phiên lịch sử độc lập", maxw=5.0)
    ref = c.box(13.0, 3.2, "Tính độc lập giá trị chuẩn từ Du_lieu", maxw=4.6)
    a1 = c.box(2.8, 5.6, "Lưu cấu hình, kiểm tra trước phiên và nhật ký", maxw=4.6)
    a2 = c.box(8.0, 5.6, "Lưu văn bản trả về và Excel nếu có", maxw=4.6)
    b1 = c.box(2.8, 8.2, "Đối chiếu yêu cầu ACP, quyền và MCP", maxw=4.6)
    b2 = c.box(11.2, 8.2, "Kiểm tra mã băm, bảng tổng hợp và từng dòng", maxw=5.0)
    fin = c.term(7.9, 10.5, "Gắn kết luận với mã phiên và mức bằng chứng", maxw=7.6)
    ym = 2.0
    c.line([top.a("b"), (top.cx, ym)], arrow="none")
    c.line([(ph.cx, ym), (ref.cx, ym)], arrow="none")
    c.edge([(ph.cx, ym), ph.a("t")])
    c.edge([(ref.cx, ym), ref.a("t")])
    ym2 = 4.4
    c.line([ph.a("b"), (ph.cx, ym2)], arrow="none")
    c.line([(a1.cx, ym2), (a2.cx, ym2)], arrow="none")
    c.edge([(a1.cx, ym2), a1.a("t")])
    c.edge([(a2.cx, ym2), a2.a("t")])
    c.edge([a1.a("b"), b1.a("t")])
    c.edge([a2.a("b"), (a2.cx, 6.9), (b2.cx - 1.4, 6.9), (b2.cx - 1.4, b2.y0)])
    c.edge([ref.a("b"), (ref.cx, 6.9), (b2.cx + 1.4, 6.9), (b2.cx + 1.4, b2.y0)])
    c.edge([b1.a("b"), (b1.cx, 9.6), (fin.cx - 1.5, 9.6), (fin.cx - 1.5, fin.y0)])
    c.edge([b2.a("b"), (b2.cx, 9.6), (fin.cx + 1.5, 9.6), (fin.cx + 1.5, fin.y0)])
    return c.save(out)


def fig_3_6(out):
    c = Canvas(15.8, 11.6)
    top = c.term(7.9, 0.9, "Tác vụ và workbook dùng chung", maxw=6.0)
    cols = [2.7, 7.9, 13.1]
    heads = ["Đối chứng", "Chế độ quan sát (OFF)", "Chế độ cưỡng chế (ON)"]
    mids = ["Yêu cầu không gắn Skill\nMCP observe", "Rà soát rồi chuyển Skill\nMCP observe", "Rà soát rồi giữ Skill\nMCP enforce"]
    lows = ["ACP nhận yêu cầu nghiệp vụ", "ACP nhận yêu cầu nghiệp vụ kèm Skill", "ACP nhận yêu cầu nghiệp vụ"]
    ym = 2.2
    c.line([top.a("b"), (top.cx, ym)], arrow="none")
    c.line([(cols[0], ym), (cols[2], ym)], arrow="none")
    for x, h, m, l in zip(cols, heads, mids, lows):
        n1 = c.box(x, 3.6, h, maxw=4.6)
        n2 = c.box(x, 6.0, m, maxw=4.8)
        n3 = c.term(x, 8.6, l, maxw=4.6)
        c.edge([(x, ym), n1.a("t")])
        c.edge([n1.a("b"), n2.a("t")])
        c.edge([n2.a("b"), n3.a("t")])
    return c.save(out)


def fig_3_18(out):
    c = Canvas(15.8, 12.6)
    top = c.box(7.9, 0.9, "Bản kê: mã phiên và mã tác vụ", maxw=5.2)
    acp = c.box(2.8, 3.4, "ACP: yêu cầu, cập nhật và quyết định quyền", maxw=4.6)
    mcp = c.box(8.0, 3.4, "MCP: thực thi, mã đề xuất và biên nhận tạo tệp", maxw=4.6)
    src = c.box(13.2, 3.4, "Workbook nguồn và giá trị chuẩn độc lập", maxw=4.6)
    sc = c.box(2.8, 6.0, "Đối chiếu theo phạm vi cùng phiên", maxw=4.6)
    sh = c.box(7.0, 7.4, "Băm SHA-256 tệp Excel lưu", maxw=4.4)
    rd = c.box(12.4, 7.4, "Đọc Summary và Data của Excel lưu", maxw=4.6)
    k1 = c.term(7.0, 10.0, "Kết luận về tính toàn vẹn theo biên nhận", maxw=5.2)
    k2 = c.term(13.0, 10.0, "Kết luận về số liệu và dữ liệu chi tiết", maxw=4.8)
    note = c.box(2.8, 11.9, "Đối chứng: chỉ có các dấu vết trước khi tạo Excel", maxw=5.0, fill=False)
    ym = 2.1
    c.line([top.a("b"), (top.cx, ym)], arrow="none")
    c.line([(acp.cx, ym), (src.cx, ym)], arrow="none")
    for n in (acp, mcp, src):
        c.edge([(n.cx, ym), n.a("t")])
    c.edge([acp.a("b"), sc.a("t")])
    c.edge([mcp.a("b", off=-1.2), (mcp.cx - 1.2, 4.9), (sc.cx + 1.2, 4.9), (sc.cx + 1.2, sc.y0)])
    c.edge([mcp.a("b", off=-0.4), (mcp.cx - 0.4, 5.2), (sh.cx, 5.2), sh.a("t")])
    c.edge([mcp.a("b", off=1.2), (mcp.cx + 1.2, 5.5), (rd.cx - 1.0, 5.5), (rd.cx - 1.0, rd.y0)])
    c.edge([src.a("b"), (src.cx, 5.8), (rd.cx + 1.0, 5.8), (rd.cx + 1.0, rd.y0)])
    c.edge([sh.a("b"), k1.a("t")])
    c.edge([rd.a("b"), (rd.cx, 8.9), (k2.cx, 8.9), k2.a("t")])
    return c.save(out)


ALL = {"3.1": fig_3_1, "3.6": fig_3_6, "3.18": fig_3_18}
