"""Figures 2.1 - 2.6, 2.14 - 2.16, 2.18, 2.19 (chapter 2: design of AgentScope)."""
from figlib import *


def _fit(c, h):
    c.H = h
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)


def fig_2_1(out):
    c = Canvas(15.8, 11.6)
    a = c.term(2.6, 0.9, "Bảng tính nguồn", maxw=4)
    b = c.term(7.9, 0.9, "Gói Skill tùy chọn", maxw=4)
    d = c.term(13.0, 0.9, "Yêu cầu nghiệp vụ", maxw=4)
    o = c.box(7.9, 3.7, "AgentScope điều phối tác vụ", maxw=5.8)
    t = c.box(7.9, 5.9, "Tác tử và công cụ được cấp", maxw=5.8)
    k = c.box(7.9, 8.0, "Kiểm chứng đầu ra", maxw=5.8)
    r = c.term(7.9, 10.4, "Câu trả lời, Excel hoặc trạng thái lỗi", maxw=6.6)
    n = c.box(13.6, 6.9, "Nhật ký và biên nhận", maxw=3.8)
    ym = 2.2
    c.line([b.a("b"), o.a("t")])
    c.line([a.a("b"), (a.cx, ym), (o.cx - 1.5, ym), (o.cx - 1.5, o.y0)])
    c.line([d.a("b"), (d.cx, ym), (o.cx + 1.5, ym), (o.cx + 1.5, o.y0)])
    c.edge([o.a("b"), t.a("t")])
    c.edge([t.a("b"), k.a("t")])
    c.edge([k.a("b"), r.a("t")])
    # source workbook is also an input of the verifier
    c.line([(a.cx, a.y1), (a.cx, k.cy), k.a("l")])
    # trace records
    c.line([o.a("r"), (n.cx, o.cy), n.a("t")])
    c.line([t.a("r"), n.a("l")])
    c.line([k.a("r"), (n.cx, k.cy), n.a("b")])
    return c.save(out)


def fig_2_2(out):
    c = Canvas(15.8, 18.9)
    E1 = c.box(2.6, 0.8, "Người dùng", fill=False, maxw=3.4)
    E2 = c.box(13.4, 0.8, "Nguồn Skill và workbook bên ngoài", fill=False, maxw=4.6)
    c.boundary(5.4, 2.7, 10.4, 4.5, "Ranh giới giao diện")
    W0 = c.process(7.9, 3.6, "WebView của Desktop", maxw=4.4)
    c.boundary(0.3, 5.3, 15.5, 12.9, "Ranh giới backend và hồ sơ máy chủ")
    P1 = c.process(7.9, 6.6, "P1. Tiếp nhận qua API", maxw=4.4)
    P2 = c.process(2.9, 8.9, "P2. Thư viện và chọn Skill", maxw=3.3)
    D1 = c.store(2.9, 11.5, "D1. Hồ sơ Skill và workbook nguồn", maxw=4.0)
    P3 = c.process(8.6, 8.9, "P3. Chuẩn bị workbook và ngữ cảnh", maxw=3.6)
    P4 = c.process(13.5, 10.1, "P4. Kiểm chứng và đăng ký báo cáo", maxw=3.2)
    D2 = c.store(10.2, 12.0, "D2. SQLite, báo cáo và bằng chứng", maxw=3.8)
    c.boundary(0.3, 14.3, 11.0, 18.7, "Ranh giới AppContainer của lượt")
    P6 = c.process(2.8, 15.9, "P6. Máy chủ MCP", maxw=3.2)
    P5 = c.process(8.0, 15.9, "P5. Antigravity", maxw=3.2)
    D3 = c.store(2.8, 17.8, "D3. Bản chụp và vùng làm việc riêng", w=4.9, maxw=4.2)
    G = c.box(13.6, 15.9, "Dịch vụ Gemini", fill=False, maxw=3.0)
    c.edge([(E1.cx, E1.y1), (E1.cx, W0.cy), W0.a("l")], "Yêu cầu, lựa chọn,\nphê duyệt", lx=E1.cx + 0.15, ly=2.1, lha="left")
    c.edge([(E2.cx, E2.y1), (E2.cx, W0.cy), W0.a("r")], "Tệp được\nngười dùng chọn", lx=E2.cx - 0.15, ly=2.1, lha="right")
    c.edge([W0.a("b"), P1.a("t")], "Tệp, quyết định, trạng thái và kết quả", lx=W0.cx + 0.25, ly=4.9, lha="left", arrow="both")
    c.edge([P1.a("l"), (P2.cx, P1.cy), P2.a("t")])
    c.edge([P1.a("b"), (P1.cx, P3.y0)])
    c.edge([P2.a("r"), P3.a("l")], "Văn bản\nSkill được\nchọn", lx=(P2.x1 + P3.x0) / 2, ly=P2.cy - 1.15)
    c.edge([P2.a("b"), D1.a("t")], arrow="both")
    c.edge([P3.a("r"), (P4.cx, P3.cy), P4.a("t")], "Nguồn và\ngiá trị chuẩn", lx=12.95, ly=P3.cy - 0.7)
    c.edge([P3.a("b", off=1.0), (P3.cx + 1.0, D2.y0)], "Trạng thái\nvà dấu vết", lx=P3.cx + 1.15, ly=10.65, lha="left")
    c.edge([P4.a("b"), (P4.cx, 11.9), (D2.x1, 11.9)])
    c.line([(11.45, D2.y0), (11.45, 6.6)], arrow="none") if False else None
    vhop(c, 11.45, D2.y0, 6.6, P3.cy)
    c.edge([(11.45, 6.6), P1.a("r")], arrow="end") if False else c.line([(11.45, 6.6), (P1.x1, 6.6)], arrow="end")
    c.txt(11.3, 7.5, "Trạng thái\nvà kết quả", ha="right", bg=True)
    c.edge([(P5.cx, P3.y1), (P5.cx, P5.y0)], "ACP: yêu cầu,\nngữ cảnh và\ncập nhật", lx=P5.cx + 0.15, ly=13.45, lha="left", arrow="both")
    c.line([(7.5, P3.y1), (7.5, 13.85), (0.95, 13.85), (0.95, D3.y0)], arrow="end")
    c.txt(4.2, 13.45, "Bản chụp đã chốt", ha="center", bg=True)
    c.edge([P5.a("l"), P6.a("r")], "Lời gọi và\nkết quả MCP", lx=(P5.x0 + P6.x1) / 2, ly=P5.cy - 0.72, arrow="both")
    c.edge([(P6.cx, P6.y1), (P6.cx, D3.y0)], arrow="both")
    c.edge([P5.a("r"), G.a("l")], "Yêu cầu và\nphản hồi", lx=10.1, ly=P5.cy - 0.72, arrow="both")
    c.line([(6.0, P3.y1), (6.0, 15.2)], arrow="none") if False else None
    # snapshot P3 -> D3
    vhop(c, 5.6, P3.y1, D3.y0, P5.cy) if False else None
    c.edge([D3.a("r"), (15.3, D3.cy), (15.3, P4.cy), P4.a("r")], "Excel và nhật ký MCP", lx=12.9, ly=D3.cy - 0.32)
    return c.save(out)


ALL = {"2.1": fig_2_1, "2.2": fig_2_2}
