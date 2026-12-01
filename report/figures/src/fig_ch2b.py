"""Chapter 2 figures, part 2: 2.3 - 2.6."""
from figlib import *


def _fit(c, h):
    c.H = h
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)


def fig_2_3(out):
    c = Canvas(15.8, 15.8)
    U = c.term(7.6, 0.7, "Người dùng", maxw=4)
    c.boundary(0.3, 1.6, 11.9, 13.9, "Windows (máy chủ)")
    T = c.box(2.4, 3.2, "Tauri · Rust", maxw=3.4)
    WV = c.box(7.6, 3.2, "WebView2 · React và TypeScript", maxw=4.4)
    S = c.box(7.6, 5.7, "Sidecar · FastAPI và điều phối", maxw=4.8)
    DB = c.cylinder(1.9, 8.6, "SQLite và hồ sơ tệp", maxw=2.4)
    KR = c.box(6.0, 8.6, "Keyring hệ điều hành", maxw=2.6)
    LT = c.box(9.6, 8.6, "Công cụ bảng tính cục bộ", maxw=2.8)
    c.boundary(0.55, 10.6, 6.6, 13.7, "AppContainer theo luồng")
    A1 = c.box(3.95, 11.55, "Antigravity cô lập", maxw=4.4)
    M1 = c.box(3.95, 13.0, "MCP bảng tính", maxw=4.4, h=0.8)
    A2 = c.box(9.3, 12.0, "Antigravity máy chủ", maxw=3.4)
    PR = c.box(9.3, 15.0, "Nhà cung cấp AI", fill=False, maxw=3.2)
    c.edge([U.a("b"), WV.a("t")])
    c.edge([WV.a("l"), T.a("r")], "IPC Tauri", lx=(T.x1 + WV.x0) / 2, ly=3.2 - 0.33, arrow="both")
    c.edge([WV.a("b"), S.a("t")], "REST và WebSocket vòng lặp", lx=7.75, ly=4.45, lha="left", arrow="both")
    c.edge([T.a("b"), (T.cx, S.cy), S.a("l")], "Khởi động và\nquản lý vòng đời", lx=T.cx + 0.15, ly=4.55, lha="left")
    # stores
    c.line([(S.cx - 2.0, S.y1), (S.cx - 2.0, 7.25), (DB.cx, 7.25), (DB.cx, DB.y0)], arrow="both")
    c.line([(S.cx - 0.8, S.y1), (S.cx - 0.8, 7.55), (KR.cx, 7.55), (KR.cx, KR.y0)], arrow="both")
    c.line([(S.cx + 1.0, S.y1), (S.cx + 1.0, 7.35), (LT.cx, 7.35), (LT.cx, LT.y0)], arrow="end")
    # ACP to isolated Antigravity (hop over the SQLite bus)
    c.line([(S.x0, S.cy + 0.45), (3.95, S.cy + 0.45)], arrow="none")
    c._head((3.95, S.cy + 0.45), (3.95, S.cy + 0.45 + 0.0001), False, LW, 2, start=True) if False else None
    vhop(c, 3.95, S.cy + 0.45, A1.y0, 7.25, arrow="end")
    c.txt(4.1, 9.95, "ACP: Skill, workbook\nhoặc nghiên cứu", ha="left", bg=True)
    c._head((3.95, A1.y0 + 0.0), (3.95, A1.y0), False, LW, 2, start=True) if False else None
    c.edge([(A1.cx, A1.y1), (A1.cx, M1.y0)], "MCP qua stdio", lx=A1.cx + 0.15, ly=(A1.y1 + M1.y0) / 2, lha="left", arrow="both")
    # plain-text ACP (right channel)
    c.edge([(S.x1, S.cy + 0.4), (11.35, S.cy + 0.4), (11.35, 11.0), (A2.cx + 0.9, 11.0), (A2.cx + 0.9, A2.y0)], "ACP văn bản thuần", lx=11.15, ly=9.95, lha="right", arrow="both") if False else None
    c.line([(S.x1, S.cy + 0.4), (11.35, S.cy + 0.4), (11.35, 10.95), (A2.cx + 0.9, 10.95), (A2.cx + 0.9, A2.y0)], arrow="both")
    c.txt(11.2, 10.25, "ACP văn bản\nthuần", ha="right", bg=True)
    # cloud adapter
    c.line([(S.x1, S.cy - 0.4), (11.65, S.cy - 0.4), (11.65, PR.cy), (PR.x1, PR.cy)], arrow="both")
    c.txt(12.05, 7.6, "HTTPS khi dùng\nadapter đám mây", ha="left", bg=True)
    # provider links
    c.line([(A2.cx, A2.y1), (A2.cx, PR.y0)], arrow="both")
    c.line([(A1.x1, A1.cy), (7.05, A1.cy), (7.05, PR.cy), (PR.x0, PR.cy)], arrow="both")
    c.txt(6.95, 14.5, "Internet theo cấu hình", ha="right", bg=True)
    return c.save(out)


def fig_2_4(out):
    c = Canvas(15.8, 12.4)
    c.boundary(3.1, 0.4, 12.9, 12.0, None, dashed=False)
    c.txt(8.0, 0.85, "AgentScope", bold=True)
    uses = [
        "Tạo hội thoại và gửi yêu cầu",
        "Nhập và quản lý Skill",
        "Xem kết quả rà soát Skill",
        "Đính kèm và phân tích bảng tính",
        "Quyết định gửi dữ liệu",
        "Xem và tải báo cáo",
        "Theo dõi tác vụ và nhật ký",
        "Chọn và xem điều kiện thực nghiệm",
    ]
    nodes = []
    for i, t in enumerate(uses):
        y = 2.0 + i * 1.28
        w = 6.4
        c.ax.add_patch(Ellipse((6.9, y), w, 0.95, fc="white", ec="black", lw=LW, zorder=3))
        c.txt(6.9, y, t)
        nodes.append((6.9 - w / 2 + 0.05, y))
    mo = (11.5, 5.0)
    c.ax.add_patch(Ellipse(mo, 2.7, 1.3, fc="white", ec="black", lw=LW, zorder=3))
    c.txt(mo[0], mo[1], "Trao đổi với\nmô hình")
    ax_, ay_ = 1.3, 5.0
    c.actor(ax_, ay_, "Người dùng\nDesktop", above=True)
    for (x, y) in nodes:
        c.line([(ax_ + 0.3, ay_ + 0.9), (x, y)], arrow="none")
    bx, by = 14.6, 4.3
    c.actor(bx, by, "Dịch vụ\nmô hình", above=True)
    c.line([(bx - 0.3, by + 0.9), (mo[0] + 1.35, mo[1])], arrow="none")
    return c.save(out)


def _ent(c, cx, cy, name, w=None):
    return c.box(cx, cy, name, w=w, h=0.95, bold=True, maxw=5.0, pad=0.6)


def fig_2_5(out):
    c = Canvas(15.8, 11.4)
    CV = _ent(c, 7.9, 0.9, "CONVERSATIONS")
    MS = _ent(c, 2.0, 3.8, "MESSAGES")
    CF = _ent(c, 7.4, 3.8, "CONVERSATION_FILES")
    TK = _ent(c, 13.0, 3.8, "TASKS", w=3.2)
    FL = _ent(c, 4.6, 7.4, "FILES")
    SK = _ent(c, 9.8, 7.4, "SKILLS")
    AP = _ent(c, 13.5, 7.4, "APPROVALS", w=2.5)
    EV = _ent(c, 13.5, 10.3, "EVENTS", w=2.5)
    SR = _ent(c, 9.8, 10.3, "SKILL_REVIEWS")

    def rel(pts, a_end, b_end, label=None, lx=None, ly=None, lha="center"):
        c.line(pts, arrow="none")
        (ax, ay), (bx, by) = pts[0], pts[-1]
        crow(c, ax, ay, a_end[0], a_end[1])
        crow(c, bx, by, b_end[0], b_end[1])
        if label:
            c.txt(lx, ly, label, ha=lha, bg=True)

    rel([CV.a("l"), (MS.cx, CV.cy), MS.a("t")], ("l", "one"), ("t", "zero_many"), "conversation_id", 2.1, 2.25, "left")
    rel([(CV.cx - 0.5, CV.y1), (CV.cx - 0.5, CF.y0)], ("b", "one"), ("t", "zero_one"), "id hội thoại", CV.cx - 0.35, 2.4, "left")
    rel([CV.a("r"), (TK.cx, CV.cy), TK.a("t")], ("r", "one"), ("t", "zero_many"), "conversation_id", 12.9, 2.25, "right")
    rel([(CF.cx - 1.3, CF.y1), (CF.cx - 1.3, 5.2), (FL.cx - 0.5, 5.2), (FL.cx - 0.5, FL.y0)], ("b", "zero_many"), ("t", "zero_many"), "ID trong danh sách", CF.cx - 1.15, 4.75, "left")
    rel([(TK.cx - 1.3, TK.y1), (TK.cx - 1.3, 5.7), (FL.cx + 0.5, 5.7), (FL.cx + 0.5, FL.y0)], ("b", "zero_many"), ("t", "zero_many"), "attachment_ids", 8.2, 5.4)
    rel([(TK.cx - 0.5, TK.y1), (TK.cx - 0.5, 6.3), (SK.cx + 0.5, 6.3), (SK.cx + 0.5, SK.y0)], ("b", "zero_many"), ("t", "zero_many"), "Skill được tham chiếu", SK.cx - 0.1, 6.55, "right")
    rel([(AP.cx, TK.y1), (AP.cx, AP.y0)], ("b", "one"), ("t", "zero_many"), "run_id", AP.cx + 0.15, 5.6, "left")
    rel([TK.a("r"), (15.5, TK.cy), (15.5, EV.cy), EV.a("r")], ("r", "one"), ("r", "zero_many"), "run_id", 15.35, 9.0, "right")
    rel([SK.a("b"), SR.a("t")], ("b", "one"), ("t", "zero_many"), "ID bản cài", SK.cx + 0.15, 8.95, "left")
    return c.save(out)


def fig_2_6(out):
    c = Canvas(15.8, 30.0)
    xs = [1.0, 4.3, 8.0, 11.5, 14.5]
    s = Seq(c, xs, ["@actor:Người dùng", "Desktop", "Backend", "Antigravity trong\nAppContainer", "MCP bảng tính"], top=0.1, head_h=0.95)
    s.y = 2.15
    s.msg(0, 1, "Chọn bảng tính, Skill và gửi yêu cầu")
    s.msg(1, 2, "Gửi nội dung và định danh tệp")
    s.selfmsg(2, "Kiểm tra đầu vào, chốt Skill và bản chụp", maxw=4.0)
    s.msg(2, 1, "Yêu cầu phê duyệt gửi", dashed=True)
    s.msg(0, 1, "Chọn quyết định")
    s.msg(1, 2, "Gửi quyết định")
    y_alt1 = s.frag_start() + 0.05
    s.y = y_alt1 + 0.45
    s.selfmsg(2, "Kiểm tra lại Skill và ranh giới AppContainer", maxw=4.0)
    y_alt2 = s.frag_start() + 0.05
    s.y = y_alt2 + 0.45
    s.msg(2, 3, "Tạo phiên và gửi yêu cầu qua ACP")
    y_opt = s.frag_start() + 0.05
    s.y = y_opt + 0.45
    s.msg(3, 4, "Yêu cầu đọc, tính hoặc tạo báo cáo")
    s.selfmsg(4, "Kiểm tra và ghi dấu vết", maxw=2.6, side=-1)
    s.msg(4, 3, "Kết quả hoặc từ chối", dashed=True)
    y_opt1 = s.y
    s.frag("opt", "Có lời gọi tới MCP", y_opt, y_opt1, 9.9, 15.5)
    s.y = y_opt1 + 0.2
    s.msg(3, 2, "Cập nhật và kết thúc lượt", dashed=True)
    s.selfmsg(2, "Kiểm chứng báo cáo theo nguồn và biên nhận", maxw=4.0)
    s.msg(2, 1, "Trạng thái và tệp công bố nếu đủ điều kiện", dashed=True)
    yd2 = s.y + 0.05
    s.y = yd2 + 0.5
    s.msg(2, 1, "Trạng thái chặn hoặc lỗi", dashed=True)
    y_a2end = s.y + 0.05
    s.frag("alt", "Các điều kiện trước phiên đạt", y_alt2, y_a2end, 3.3, 15.6, dividers=[(yd2, "Điều kiện trước phiên không đạt")])
    yd1 = y_a2end + 0.1
    s.y = yd1 + 0.5
    s.msg(2, 1, "Trạng thái từ chối gửi dữ liệu", dashed=True)
    y_a1end = s.y + 0.05
    s.frag("alt", "Người dùng chấp thuận", y_alt1, y_a1end, 3.0, 15.7, dividers=[(yd1, "Người dùng từ chối")])
    s.draw_heads(y_a1end + 0.2)
    _fit(c, y_a1end + 0.3)
    return c.save(out)


ALL = {"2.3": fig_2_3, "2.4": fig_2_4, "2.5": fig_2_5, "2.6": fig_2_6}
