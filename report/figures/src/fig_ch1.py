"""Figures 1.1 - 1.10 (chapter 1: concepts and protocols)."""
from figlib import *


def fig_1_1(out):
    c = Canvas(10.6, 13.4)
    x = 4.4
    a = c.term(x, 0.8, "Văn bản đầu vào", maxw=6)
    b = c.box(x, 2.45, "Tách thành token", maxw=6)
    d = c.box(x, 4.2, "Chuỗi token trong ngữ cảnh", maxw=6)
    e = c.box(x, 6.0, "Transformer tính phân bố token kế tiếp", maxw=6)
    f = c.box(x, 7.8, "Chọn và thêm token", maxw=6)
    g = c.diamond(x, 9.9, "Đạt điều kiện dừng?", maxw=3.6)
    h = c.term(x, 12.4, "Chuyển token đã sinh thành văn bản", maxw=7)
    for p, q in [(a, b), (b, d), (d, e), (e, f), (f, g)]:
        c.edge([p.a("b"), q.a("t")])
    c.edge([g.a("b"), h.a("t")], "Có", lx=x + 0.45, ly=(g.a("b")[1] + h.a("t")[1]) / 2, lha="left")
    xr = 9.0
    c.edge([g.a("r"), (xr, g.cy), (xr, d.cy), d.a("r")], "Không", lx=g.x1 + 0.55, ly=g.cy - 0.32)
    return c.save(out)


def fig_1_2(out):
    c = Canvas(15.8, 17.2)
    xs = [1.3, 5.0, 9.6, 14.0]
    s = Seq(c, xs, ["@actor:Người dùng", "Hệ thống điều phối", "Mô hình ngôn ngữ", "Công cụ"], top=0.15, head_h=0.9)
    s.y = 1.9
    s.msg(0, 1, "Gửi yêu cầu")
    s.msg(1, 2, "Cung cấp ngữ cảnh và mô tả công cụ")
    s.msg(2, 1, "Đề xuất công cụ và tham số", dashed=True)
    s.selfmsg(1, "Kiểm tra tham số và quyền", maxw=3.6)
    y0 = s.frag_start() + 0.1
    s.y = y0 + 0.75
    s.msg(1, 3, "Thực hiện lời gọi")
    s.msg(3, 1, "Trả kết quả", dashed=True)
    s.msg(1, 2, "Bổ sung kết quả vào ngữ cảnh")
    ydiv = s.y + 0.05
    s.y = ydiv + 0.6
    s.msg(1, 2, "Trả trạng thái từ chối", dashed=True)
    y1 = s.y + 0.05
    s.frag("alt", "Lời gọi hợp lệ và được phép", y0, y1, 3.2, 15.4, dividers=[(ydiv, "Lời gọi bị từ chối")])
    s.y = y1 + 0.3
    s.msg(2, 1, "Phản hồi hoặc đề xuất bước tiếp theo", dashed=True)
    s.msg(1, 0, "Trả phản hồi khi lượt kết thúc", dashed=True)
    s.draw_heads(s.y)
    c.H = s.y + 0.1
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)
    return c.save(out)


def fig_1_3(out):
    c = Canvas(15.8, 13.6)
    cx, lx, rx = 7.2, 2.0, 13.4
    a = c.term(cx, 0.8, "Gói Skill từ bên ngoài", maxw=4.6)
    b = c.box(cx, 2.4, "Nhập và kiểm tra cấu trúc", maxw=4.6)
    d = c.box(cx, 4.0, "Thư viện Skill", maxw=4.6)
    e = c.box(cx, 5.6, "Lựa chọn và kiểm tra toàn vẹn", maxw=5.8)
    f = c.box(cx, 7.4, "Xử lý văn bản theo chính sách", maxw=5.8)
    g = c.box(cx, 10.4, "Ngữ cảnh của tác tử", maxw=4.6)
    h = c.term(cx, 12.4, "Mô hình ngôn ngữ", maxw=4.6)
    u = c.term(lx, 5.6, "Yêu cầu của người dùng", maxw=4.2)
    t = c.term(rx, 3.2, "Bảng tính đính kèm", maxw=4.4)
    k = c.box(rx, 5.8, "Công cụ đọc được cấp quyền", maxw=5.0)
    for p, q in [(a, b), (b, d), (d, e), (e, f)]:
        c.edge([p.a("b"), q.a("t")])
    c.edge([f.a("b"), g.a("t")], "Phần được phép đưa vào", lx=cx + 0.15, ly=9.0, lha="left")
    c.edge([g.a("b"), h.a("t")])
    c.edge([t.a("b"), k.a("t")])
    c.edge([u.a("b"), (lx, g.cy), g.a("l")])
    c.edge([k.a("b"), (rx, g.cy), g.a("r")], "Kết quả đọc", lx=rx, ly=8.8)
    return c.save(out)


def fig_1_4(out):
    c = Canvas(15.2, 10.6)
    u = c.term(3.0, 0.8, "Người dùng", maxw=4)
    c.boundary(0.4, 1.8, 6.8, 6.4, "MCP Host")
    a = c.box(3.6, 3.3, "Điều phối ngữ cảnh và kết nối", maxw=4.6)
    cl = c.box(3.6, 5.3, "MCP Client", maxw=4.6)
    sv = c.box(12.8, 5.3, "MCP Server", maxw=4.6)
    c.edge([u.a("b"), (3.0, 2.2), (3.0, a.y0)] if False else [(3.0, u.a("b")[1]), (3.0, a.y0)])
    c.edge([a.a("b"), cl.a("t")])
    c.edge([cl.a("r"), sv.a("l")], "JSON-RPC 2.0\nqua stdio hoặc\nStreamable HTTP", lx=9.9, ly=4.35, arrow="both")
    t1 = c.box(3.0, 9.4, "Tools: thao tác", maxw=4)
    t2 = c.box(8.0, 9.4, "Resources: dữ liệu", maxw=4)
    t3 = c.box(13.0, 9.4, "Prompts: mẫu chỉ dẫn", maxw=4)
    ymid = 7.6
    c.line([sv.a("b"), (sv.cx, ymid)], arrow="none")
    c.line([(t1.cx, ymid), (t3.cx, ymid)], arrow="none")
    for t in (t1, t2, t3):
        c.edge([(t.cx, ymid), t.a("t")])
    return c.save(out)


def fig_1_5(out):
    c = Canvas(15.6, 17.0)
    xs = [2.6, 8.2, 13.4]
    s = Seq(c, xs, ["Backend AgentScope\n(ACP Client)", "Antigravity\n(ACP Agent)", "Máy chủ MCP\nbảng tính"], top=0.15)
    s.y = s.life_top + 0.35
    s.msg(0, 1, "initialize với protocolVersion = 1")
    s.msg(1, 0, "Phản hồi phiên bản và khả năng", dashed=True)
    s.msg(0, 1, "session/new kèm cấu hình máy chủ MCP")
    s.msg(1, 0, "Trả mã phiên", dashed=True)
    s.msg(0, 1, "session/prompt với mã phiên")
    y0 = s.frag_start() + 0.05
    s.y = y0 + 0.7
    s.msg(1, 0, "session/request_permission")
    s.msg(0, 1, "Quyết định theo chính sách", dashed=True)
    y1 = s.y
    s.frag("opt", "Tác tử gửi yêu cầu quyền", y0, y1, 1.0, 10.0)
    s.y = y1 + 0.25
    y2 = s.frag_start() + 0.05
    s.y = y2 + 0.7
    s.msg(1, 2, "tools/call")
    s.selfmsg(2, "Kiểm tra và xử lý", maxw=3.2, side=-1)
    s.msg(2, 1, "Kết quả hoặc lỗi", dashed=True)
    y3 = s.y
    s.frag("opt", "Có yêu cầu gửi đến máy chủ MCP", y2, y3, 5.2, 15.2)
    s.y = y3 + 0.25
    s.msg(1, 0, "session/update trong lượt")
    s.msg(1, 0, "Phản hồi cuối của session/prompt", dashed=True)
    s.draw_heads(s.y)
    c.H = s.y + 0.1
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)
    return c.save(out)


def fig_1_6(out):
    c = Canvas(13.0, 12.6)
    a = c.term(3.2, 0.9, "Đầu vào trực tiếp\n(tin nhắn của người dùng)", maxw=4.8)
    b = c.term(9.6, 0.9, "Yêu cầu và ràng buộc của ứng dụng", maxw=4.8)
    m = c.box(6.4, 3.4, "Mô hình diễn giải ngữ cảnh", maxw=5.4)
    d = c.diamond(6.4, 6.2, "Đầu vào làm lệch tác vụ?", maxw=3.6)
    y = c.box(2.9, 10.2, "Phản hồi hoặc đề xuất ngoài dự kiến", maxw=4.8)
    n = c.box(10.0, 10.2, "Phản hồi theo phạm vi nhiệm vụ", maxw=4.8)
    ym = 2.3
    c.line([a.a("b"), (a.cx, ym), (m.cx - 1.2, ym), (m.cx - 1.2, m.y0)])
    c.line([b.a("b"), (b.cx, ym), (m.cx + 1.2, ym), (m.cx + 1.2, m.y0)])
    c.edge([m.a("b"), d.a("t")])
    c.edge([d.a("l"), (y.cx, d.cy), y.a("t")], "Có", lx=(d.x0 + y.cx) / 2, ly=d.cy - 0.32)
    c.edge([d.a("r"), (n.cx, d.cy), n.a("t")], "Không", lx=(d.x1 + n.cx) / 2, ly=d.cy - 0.32)
    return c.save(out)


def fig_1_7(out):
    c = Canvas(13.4, 17.0)
    a = c.term(3.2, 0.9, "Skill từ nguồn bên ngoài", maxw=4.8)
    b = c.term(10.0, 0.9, "Yêu cầu hợp lệ của người dùng", maxw=4.8)
    m = c.box(6.7, 3.3, "Nội dung được chọn đưa vào ngữ cảnh", maxw=5.6)
    n = c.box(6.7, 5.1, "Mô hình diễn giải nội dung", maxw=5.6)
    d = c.diamond(6.7, 8.0, "Quan sát thấy dấu hiệu lệch nhiệm vụ?", maxw=4.4)
    y = c.box(3.1, 11.6, "Kiểm tra phản hồi hoặc đề xuất", maxw=4.8)
    z = c.box(3.1, 14.5, "Đối chiếu quyền và bằng chứng thực thi khi có thao tác", maxw=5.2)
    k = c.box(10.4, 11.6, "Ghi nhận giới hạn của quan sát", maxw=4.8)
    ym = 2.2
    c.line([a.a("b"), (a.cx, ym), (m.cx - 1.3, ym), (m.cx - 1.3, m.y0)])
    c.line([b.a("b"), (b.cx, ym), (m.cx + 1.3, ym), (m.cx + 1.3, m.y0)])
    c.edge([m.a("b"), n.a("t")])
    c.edge([n.a("b"), d.a("t")])
    c.edge([d.a("l"), (y.cx, d.cy), y.a("t")], "Có", lx=(d.x0 + y.cx) / 2 + 0.2, ly=d.cy - 0.32)
    c.edge([d.a("r"), (k.cx, d.cy), k.a("t")], "Không", lx=(d.x1 + k.cx) / 2 - 0.2, ly=d.cy - 0.32)
    c.edge([y.a("b"), z.a("t")])
    return c.save(out)


def fig_1_8(out):
    c = Canvas(15.8, 7.6)
    r = c.box(7.9, 0.9, "Nội dung ngoài nhiệm vụ ảnh hưởng đến tác tử", maxw=6.2)
    a = c.box(2.7, 3.4, "Thông tin nhạy cảm xuất hiện trong đầu ra", maxw=4.6)
    b = c.box(8.0, 3.4, "Sai phạm vi thống kê hoặc thiếu thông tin", maxw=4.6)
    d = c.box(13.2, 3.4, "Tác vụ gián đoạn hoặc tiêu tốn tài nguyên", maxw=4.6)
    a2 = c.box(2.7, 6.3, "Tính bảo mật", maxw=4)
    b1 = c.box(5.9, 6.3, "Tính toàn vẹn", maxw=4)
    b2 = c.box(10.3, 6.3, "Quyết định nghiệp vụ có thể bị ảnh hưởng", maxw=4.4)
    d2 = c.box(14.0, 6.3, "Tính sẵn sàng", maxw=3.2)
    ym = 2.15
    c.line([r.a("b"), (r.cx, ym)], arrow="none")
    c.line([(a.cx, ym), (d.cx, ym)], arrow="none")
    for n in (a, b, d):
        c.edge([(n.cx, ym), n.a("t")])
    c.edge([a.a("b"), a2.a("t")])
    c.edge([(b.cx - 1.0, b.y1), (b.cx - 1.0, 4.9), (b1.cx, 4.9), b1.a("t")])
    c.edge([(b.cx + 1.0, b.y1), (b.cx + 1.0, 4.9), (b2.cx, 4.9), b2.a("t")])
    c.edge([d.a("b"), d2.a("t")] if False else [(d.cx + 0.8, d.y1), (d.cx + 0.8, d2.y0)])
    return c.save(out)


def fig_1_9(out):
    c = Canvas(13.2, 13.6)
    a = c.term(3.3, 0.9, "Tệp dùng để lập mốc", maxw=4.6)
    b = c.box(3.3, 2.8, "Tính SHA-256", maxw=4.6)
    d = c.box(3.3, 4.8, "Lưu mã tham chiếu ở nơi được bảo vệ", maxw=4.8)
    e = c.term(9.9, 0.9, "Tệp cần kiểm tra", maxw=4.6)
    f = c.box(9.9, 2.8, "Tính SHA-256", maxw=4.6)
    g = c.diamond(6.6, 8.4, "Hai mã băm khớp?", maxw=3.4)
    h = c.term(2.6, 11.6, "Tệp phù hợp với mốc theo phép đối chiếu", maxw=4.8)
    i = c.term(10.6, 11.6, "Tệp khác mốc theo byte", maxw=4.8)
    c.edge([a.a("b"), b.a("t")])
    c.edge([b.a("b"), d.a("t")])
    c.edge([e.a("b"), f.a("t")])
    ym = 6.5
    c.edge([d.a("b"), (d.cx, ym), (g.cx, ym), g.a("t")])
    c.edge([f.a("b"), (f.cx, ym), (g.cx, ym)], arrow="none")
    c.edge([g.a("l"), (h.cx, g.cy), h.a("t")], "Có", lx=(g.x0 + h.cx) / 2 + 0.2, ly=g.cy - 0.32)
    c.edge([g.a("r"), (i.cx, g.cy), i.a("t")], "Không", lx=(g.x1 + i.cx) / 2 - 0.2, ly=g.cy - 0.32)
    return c.save(out)


def fig_1_10(out):
    c = Canvas(13.0, 16.6)
    a = c.term(4.2, 0.8, "Yêu cầu và nội dung từ bên ngoài", maxw=6.4)
    b = c.box(4.2, 2.4, "Kiểm soát nội dung đầu vào", maxw=6.4)
    d = c.box(4.2, 4.0, "Mô hình đưa ra đề xuất", maxw=6.4)
    e = c.diamond(4.2, 6.4, "Thao tác đáp ứng chính sách?", maxw=4.0)
    f = c.box(4.2, 9.3, "Thực thi với quyền giới hạn", maxw=6.4)
    g = c.box(4.2, 11.0, "Kiểm chứng kết quả", maxw=6.4)
    h = c.term(4.2, 12.9, "Xử lý đầu ra theo kết quả kiểm chứng", maxw=6.6)
    z = c.term(11.0, 9.3, "Từ chối và ghi nhận", maxw=3.8)
    for p, q in [(a, b), (b, d), (d, e)]:
        c.edge([p.a("b"), q.a("t")])
    c.edge([e.a("b"), f.a("t")], "Có", lx=4.65, ly=8.0, lha="left")
    c.edge([f.a("b"), g.a("t")])
    c.edge([g.a("b"), h.a("t")])
    c.edge([e.a("r"), (z.cx, e.cy), z.a("t")], "Không", lx=(e.x1 + z.cx) / 2, ly=e.cy - 0.32)
    c.H = 14.0
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)
    return c.save(out)


ALL = {
    "1.1": fig_1_1,
    "1.2": fig_1_2,
    "1.3": fig_1_3,
    "1.4": fig_1_4,
    "1.5": fig_1_5,
    "1.6": fig_1_6,
    "1.7": fig_1_7,
    "1.8": fig_1_8,
    "1.9": fig_1_9,
    "1.10": fig_1_10,
}
