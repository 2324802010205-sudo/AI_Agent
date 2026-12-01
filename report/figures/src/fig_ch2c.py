"""Chapter 2 figures, part 3: 2.14, 2.15, 2.16, 2.18, 2.19."""
from figlib import *


def _fit(c, h):
    c.H = h
    c.fig.set_size_inches(c.W / CM, c.H / CM)
    c.ax.set_ylim(c.H, 0)


def fig_2_14(out):
    c = Canvas(15.8, 18.2)
    n1 = c.term(2.6, 0.9, "Nhận gói Skill", maxw=4.4)
    n2 = c.box(8.0, 0.9, "Kiểm tra cấu trúc và rà soát", maxw=4.6)
    n3 = c.box(13.2, 0.9, "Lưu bản cài, trạng thái và mã băm", maxw=4.6)
    n4 = c.box(13.2, 3.3, "Chọn Skill và kiểm tra toàn vẹn", maxw=4.6)
    n5 = c.box(5.0, 3.3, "Đánh giá văn bản theo chính sách của lượt", maxw=5.2)
    d1 = c.diamond(5.0, 6.4, "Cổng cách ly bật và gói có rủi ro hoặc dòng bị đánh dấu?", maxw=4.4)
    g1 = c.box(13.0, 6.4, "Giữ Skill, ghi quyết định giữ trước khi gửi", maxw=4.8)
    d3 = c.diamond(13.0, 9.3, "Skill được chọn riêng?", maxw=3.2)
    t1 = c.term(13.0, 12.7, "Dừng lượt, trạng thái bị chặn", maxw=3.4)
    b3 = c.box(8.8, 12.7, "Loại Skill khỏi tập; các Skill còn lại tiếp tục", maxw=3.6)
    d2 = c.diamond(5.0, 9.9, "Bộ lọc bật và có dòng bị đánh dấu?", maxw=3.6)
    L = c.box(1.4, 12.9, "Loại các dòng bị đánh dấu, gửi phần còn lại", maxw=2.6)
    S = c.box(5.0, 12.9, "Gửi văn bản (ON: đánh dấu không tin cậy; OFF: nguyên văn)", maxw=3.4)
    F = c.box(5.0, 15.7, "Lập ngữ cảnh từ văn bản được phép", maxw=5.4)
    Z = c.term(5.0, 17.3, "Kiểm tra điều kiện gửi của luồng", maxw=5.8)
    c.edge([n1.a("r"), n2.a("l")])
    c.edge([n2.a("r"), n3.a("l")])
    c.edge([n3.a("b"), n4.a("t")])
    c.edge([n4.a("l"), n5.a("r")])
    c.edge([n5.a("b"), d1.a("t")])
    c.edge([d1.a("r"), g1.a("l")], "Có", lx=(d1.x1 + g1.x0) / 2, ly=d1.cy - 0.32)
    c.edge([g1.a("b"), d3.a("t")])
    c.edge([d3.a("b"), t1.a("t")], "Có", lx=d3.cx + 0.45, ly=(d3.y1 + t1.y0) / 2, lha="left")
    c.edge([d3.a("l"), (b3.cx, d3.cy), b3.a("t")], "Không", lx=(d3.x0 + b3.cx) / 2 + 0.2, ly=d3.cy - 0.32)
    c.edge([d1.a("b"), d2.a("t")], "Không", lx=d1.cx + 0.2, ly=(d1.y1 + d2.y0) / 2, lha="left")
    c.edge([d2.a("l"), (L.cx, d2.cy), L.a("t")], "Có", lx=(d2.x0 + L.cx) / 2, ly=d2.cy - 0.32)
    c.edge([d2.a("b"), S.a("t")], "Không", lx=d2.cx + 0.2, ly=(d2.y1 + S.y0) / 2, lha="left")
    ym = 14.4
    c.line([L.a("b"), (L.cx, ym), (F.cx - 1.0, ym), (F.cx - 1.0, F.y0)])
    c.line([S.a("b"), (S.cx, F.y0)])
    c.line([b3.a("b"), (b3.cx, ym), (F.cx + 1.0, ym), (F.cx + 1.0, F.y0)])
    c.edge([F.a("b"), Z.a("t")])
    return c.save(out)


def fig_2_15(out):
    c = Canvas(14.8, 17.0)
    s = c.term(6.0, 0.8, "Đề xuất thao tác", maxw=4.4)
    d1 = c.diamond(6.0, 3.0, "Có yêu cầu quyền qua ACP?", maxw=3.6)
    b1 = c.box(3.0, 5.7, "Đánh giá theo danh sách cho phép", maxw=4.4)
    d2 = c.diamond(3.0, 8.0, "Được cho phép?", maxw=2.6)
    t = c.term(3.0, 10.4, "Trả từ chối hoặc hủy", maxw=4.2)
    m = c.box(10.8, 8.0, "Lời gọi đến MCP nếu được gửi", maxw=4.4)
    d3 = c.diamond(10.8, 10.9, "Tham số, tài nguyên và chính sách đạt?", maxw=4.0)
    z = c.box(5.9, 10.9, "Ghi quyết định từ chối", maxw=3.2)
    ex = c.box(10.8, 14.0, "Chuyển thực thi", maxw=4.2)
    rec = c.term(10.8, 15.6, "Ghi kết quả hoặc lỗi", maxw=4.4)
    c.edge([s.a("b"), d1.a("t")])
    c.edge([d1.a("l"), (b1.cx, d1.cy), b1.a("t")], "Có", lx=(d1.x0 + b1.cx) / 2, ly=d1.cy - 0.32)
    c.edge([d1.a("r"), (m.cx, d1.cy), m.a("t")], "Không: lời gọi MCP\nđi thẳng tới máy chủ", lx=(d1.x1 + m.cx) / 2 + 0.9, ly=d1.cy - 0.62)
    c.edge([b1.a("b"), d2.a("t")])
    c.edge([d2.a("b"), t.a("t")], "Không", lx=d2.cx + 0.4, ly=(d2.y1 + t.y0) / 2, lha="left")
    c.edge([d2.a("r"), (m.cx - 1.4, d2.cy), (m.cx - 1.4, m.cy) , m.a("l")] if False else [d2.a("r"), m.a("l")], "Có", lx=(d2.x1 + m.x0) / 2, ly=d2.cy - 0.32)
    c.edge([m.a("b"), d3.a("t")])
    c.edge([d3.a("l"), z.a("r")], "Không", lx=(d3.x0 + z.x1) / 2, ly=d3.cy - 0.32)
    c.edge([d3.a("b"), ex.a("t")], "Có", lx=d3.cx + 0.45, ly=(d3.y1 + ex.y0) / 2, lha="left")
    c.edge([ex.a("b"), rec.a("t")])
    return c.save(out)


def fig_2_16(out):
    c = Canvas(15.6, 16.2)
    B = c.box(4.2, 0.9, "Backend trên máy chủ", maxw=5.2)
    P = c.box(4.2, 2.8, "Chuẩn bị và kiểm tra trước phiên", maxw=5.2)
    prof = c.cylinder(12.3, 2.6, "Hồ sơ cục bộ được bảo vệ", maxw=3.8)
    d = c.diamond(4.2, 5.0, "Đạt?", maxw=2.0, w=2.6, h=1.6)
    stop = c.term(10.2, 5.0, "Dừng luồng trước khi gửi", maxw=4.6)
    c.boundary(0.4, 7.0, 8.8, 13.0, "Ranh giới AppContainer của lượt")
    A = c.box(4.6, 8.4, "Tiến trình Antigravity", maxw=5.2)
    M = c.box(2.9, 10.4, "Tiến trình MCP", maxw=4.0)
    D = c.store(4.5, 12.1, "Bản chụp và vùng làm việc được cấp", maxw=5.6)
    G = c.box(12.4, 10.0, "Dịch vụ mô hình", fill=False, maxw=3.6)
    O = c.term(4.5, 15.2, "Hiện vật và biên nhận để kiểm chứng", maxw=6.4)
    c.edge([B.a("b"), P.a("t")])
    c.edge([B.a("r"), (prof.cx, B.cy), prof.a("t")])
    c.edge([P.a("b"), d.a("t")])
    c.edge([d.a("b"), (d.cx, 7.0), (A.cx - 0.9, 7.0), (A.cx - 0.9, A.y0)] if False else [d.a("b"), (d.cx, A.y0 - 0.0)], "Có", lx=d.cx + 0.4, ly=6.35, lha="left") if abs(d.cx - A.cx) < 0.5 else c.edge([d.a("b"), (d.cx, 6.4), (A.cx, 6.4), A.a("t")], "Có", lx=d.cx + 0.4, ly=5.95, lha="left")
    c.edge([d.a("r"), stop.a("l")], "Không", lx=(d.x1 + stop.x0) / 2, ly=d.cy - 0.32)
    c.edge([A.a("b", off=-1.7), (A.cx - 1.7, M.cy - 0.0)] if False else [(M.cx, A.y1) , (M.cx, M.y0)], "Gọi và trả kết quả", lx=M.cx + 0.2, ly=(A.y1 + M.y0) / 2, lha="left", arrow="both")
    c.edge([(M.cx, M.y1), (M.cx, D.y0)], arrow="both")
    c.edge([A.a("r"), (G.cx, A.cy), G.a("t")], "Internet theo cấu hình", lx=(A.x1 + 8.8) / 2 + 2.2, ly=A.cy - 0.34, arrow="both")
    c.edge([D.a("b"), O.a("t")])
    return c.save(out)


def fig_2_18(out):
    c = Canvas(15.8, 13.2)
    n1 = c.box(2.4, 0.9, "Nhật ký và biên nhận MCP", maxw=3.8)
    n2 = c.box(7.4, 0.9, "Tệp Excel của phiên", maxw=3.6)
    n3 = c.box(13.0, 0.9, "Bảng tính nguồn", maxw=3.8)
    p1 = c.box(5.0, 3.3, "Tính lại SHA-256", maxw=3.6)
    p2 = c.box(13.0, 3.3, "Tính giá trị chuẩn độc lập", maxw=4.0)
    q1 = c.box(3.0, 5.8, "Đối chiếu biên nhận", maxw=4.0)
    q2 = c.box(11.0, 5.8, "Kiểm tra cấu trúc, dữ liệu và số liệu", maxw=4.6)
    d = c.diamond(7.2, 8.8, "Các kiểm tra của luồng đạt?", maxw=3.8)
    r1 = c.term(2.8, 11.9, "Đủ điều kiện tiếp tục công bố trong Chat", maxw=4.6)
    r2 = c.term(12.0, 11.9, "Trạng thái chưa đạt theo luồng", maxw=4.6)
    c.line([n2.a("b", off=-0.9), (n2.cx - 0.9, p1.cy - 0.0), (p1.x1, p1.cy)] if False else [(n2.cx - 0.9, n2.y1), (n2.cx - 0.9, 2.1), (p1.cx, 2.1), (p1.cx, p1.y0)])
    c.line([(n2.cx + 0.9, n2.y1), (n2.cx + 0.9, 2.1), (q2.cx - 1.2, 2.1)], arrow="none") if False else None
    c.edge([(n2.cx + 0.9, n2.y1), (n2.cx + 0.9, q2.y0 - 0.0)] if False else [(n2.cx + 1.2, n2.y1), (n2.cx + 1.2, 4.7), (q2.cx - 1.2, 4.7), (q2.cx - 1.2, q2.y0)])
    c.edge([n3.a("b"), p2.a("t")])
    c.edge([p2.a("b"), (p2.cx, 4.7), (q2.cx + 1.2, 4.7), (q2.cx + 1.2, q2.y0)])
    c.edge([n1.a("b"), (n1.cx, 4.7), (q1.cx - 0.8, 4.7), (q1.cx - 0.8, q1.y0)] if False else [n1.a("b"), (n1.cx, q1.cy - 1.3 + 0.0), (q1.cx - 0.8, q1.cy - 1.3), (q1.cx - 0.8, q1.y0)])
    c.edge([p1.a("b"), (p1.cx, 4.9), (q1.cx + 0.8, 4.9), (q1.cx + 0.8, q1.y0)])
    c.edge([q1.a("b"), (q1.cx, 7.5), (d.cx - 0.8, 7.5), (d.cx - 0.8, d.y0 + 0.0)] if False else [q1.a("b"), (q1.cx, d.cy), d.a("l")])
    c.edge([q2.a("b"), (q2.cx, d.cy), d.a("r")])
    c.edge([d.a("b"), (d.cx, 10.5), (r1.cx, 10.5), r1.a("t")], "Có", lx=(d.cx + r1.cx) / 2, ly=10.18)
    c.edge([(d.cx, 10.5), (r2.cx, 10.5), r2.a("t")], "Không", lx=(d.cx + r2.cx) / 2 + 0.5, ly=10.18)
    return c.save(out)


def fig_2_19(out):
    c = Canvas(15.8, 20.0)
    xs = [2.0, 7.6, 13.4]
    s = Seq(c, xs, ["Desktop", "API cục bộ", "Cổng WebSocket\ncủa backend"], top=0.1, head_h=0.95)
    s.y = s.life_top + 0.35
    s.msg(0, 1, "Xin vé qua REST với mã phiên")
    s.selfmsg(1, "Kiểm tra mã phiên và yêu cầu HTTP", maxw=3.6)
    y_a1 = s.frag_start() + 0.05
    s.y = y_a1 + 0.5
    s.msg(1, 0, "Vé mới, thời hạn 30 giây", dashed=True)
    s.msg(0, 2, "Yêu cầu kết nối cho tác vụ với vé")
    s.selfmsg(2, "Lấy và xóa vé, kiểm tra hạn và điều kiện", maxw=4.4, side=-1)
    y_a2 = s.frag_start() + 0.05
    s.y = y_a2 + 0.5
    s.msg(2, 0, "Lịch sử rồi sự kiện mới", dashed=True)
    yd2 = s.y + 0.05
    s.y = yd2 + 0.55
    s.msg(2, 0, "Đóng kết nối", dashed=True)
    y_e2 = s.y + 0.05
    s.frag("alt", "Đạt điều kiện", y_a2, y_e2, 1.4, 15.4, dividers=[(yd2, "Không đạt")])
    yd1 = y_e2 + 0.12
    s.y = yd1 + 0.55
    s.msg(1, 0, "Trả lỗi HTTP", dashed=True)
    y_e1 = s.y + 0.05
    s.frag("alt", "Yêu cầu hợp lệ", y_a1, y_e1, 1.1, 15.6, dividers=[(yd1, "Yêu cầu không hợp lệ")])
    s.draw_heads(y_e1 + 0.2)
    _fit(c, y_e1 + 0.3)
    return c.save(out)


ALL = {"2.14": fig_2_14, "2.15": fig_2_15, "2.16": fig_2_16, "2.18": fig_2_18, "2.19": fig_2_19}
