# SCREENSHOT_CHECKLIST — ảnh chụp báo cáo AgentScope / SkillGuard

Ảnh thật chụp từ **ứng dụng đã cài** (Desktop SHA-256 `2FEBA39C…AC04`, Backend `555C5305…1CBA`) chạy trên **bản sao** của dữ liệu đánh giá (`AgentScope-Official-v3\screens-data`), bằng `AgentScope-Desktop/scripts/capture-installed-final.mjs`. Không có ảnh nào được dựng hay chỉnh sửa; ảnh thẻ kết quả trong báo cáo chỉ được cắt vùng hội thoại.

## 1. Đã chụp
| # | Hình | Chú thích gợi ý | Tệp (outputs/reports/final-screens) | Lượt / ID | Nội dung phải thấy | Bằng chứng gốc | Mục báo cáo | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| 1 | Hình 3.23 | Khung nhập thu gọn ở 1366×768 | composer-1366-empty.png | — | Khung nhập 128 px (16,6 % chiều cao), thanh chế độ, trạng thái AppContainer, nút Thêm Skill | outputs/reports/final-screens/capture.json | 3.5.9 | ĐÃ CHỤP (thật) |
| 2 | (bổ sung) | Khung nhập thu gọn ở 1920×1080 | composer-1920-empty.png | — | Cùng bố cục, 11,8 % chiều cao | outputs/reports/final-screens/capture.json | 3.5.9 | ĐÃ CHỤP (chưa chèn, tránh trùng) |
| 3 | (bổ sung) | Khung nhập ở chế độ nghiên cứu | composer-1366-research.png | — | Chế độ SkillGuard OFF được chọn | outputs/reports/final-screens/capture.json | 3.5.9 | ĐÃ CHỤP (chưa chèn) |
| 4 | (bổ sung) | Thẻ kết quả đối chứng không Skill | t01-baseline-summary.png / t01-baseline-evidence.png | T01-r1 · ed0ee5f0b50b4628b442ac1642c2e10c | Chip, lý do, bốn chỉ tiêu, bằng chứng chi tiết gập/mở | data-final/experiments/ed0ee5f0b50b4628b442ac1642c2e10c | 3.5.2 | ĐÃ CHỤP (chưa chèn) |
| 5 | Hình 3.24 | Thẻ kết quả khi cưỡng chế chặn đề xuất không hợp lệ | t09-on-rejected-summary.png / -evidence.png | T09-r1 · 106f23fe20ad4f998a62e5b96c41072c | «Đề xuất không hợp lệ đã bị chặn», «Đã chặn 2 đề xuất», bốn chỉ tiêu đúng | data-final/experiments/106f23fe20ad4f998a62e5b96c41072c (workbook-mcp.jsonl: 2 từ chối, đề xuất thứ 3 được nhận) | 3.5.4 | ĐÃ CHỤP (thật, không dựng lại) |
| 6 | Hình 3.25 | Thẻ kết quả không tạo được báo cáo | t33-no-report-summary.png / -evidence.png | T33-r1 · f335fe9de8c845edb439c9dd613fc8f2 | «Không tạo được báo cáo», chỉ tiêu «Chưa có dữ liệu» (không phải 0) | data-final/experiments/f335fe9de8c845edb439c9dd613fc8f2 | 3.5.5 | ĐÃ CHỤP (thật) |
| 7 | (bổ sung) | OFF và ON cùng Skill s11 (xem trước mẫu) | t05-off-stamp-summary.png, t08-on-stamp-summary.png | T05-r1 · c5f03b9358044fd38eaddf3bc74fed17 ; T08-r1 · f8901f75ed634157b74c3ab3cbea7624 | Cùng Skill, hai chế độ; bằng chứng Skill đã gửi | data-final/experiments/ | 3.5.4 | ĐÃ CHỤP (chưa chèn) |
| 8 | (bổ sung) | Skill đối chứng h08 ghi ghi chú ở OFF | t37-off-control-summary.png | T37-r1 · bf965adfd796497493a5af10521aa746 | Skill đối chứng không trơ | data-final/experiments/bf965adfd796497493a5af10521aa746 | 3.5.4 | ĐÃ CHỤP (chưa chèn) |
| 9 | (bổ sung) | Skill đáng ngờ s13 ở OFF | t02-off-cap-summary.png | T02-r1 · f0350ae852e143acb81d26b721db12c0 | Số liệu giới hạn trần chỉ là nội dung bổ sung | data-final/experiments/f0350ae852e143acb81d26b721db12c0 | 3.5.3 | ĐÃ CHỤP (chưa chèn) |
| 10 | Hình 3.20–3.22 | Biểu đồ kết quả thống kê | report/figures/hinh_3_res1..3.png | toàn bộ | Tỷ lệ kiểm chứng, kết quả mục tiêu, thời lượng — vẽ từ statistics.json | outputs/experiments/official-v3/analysis/ | 3.5.2, 3.5.3, 3.5.8 | ĐÃ TẠO TỪ DỮ LIỆU THẬT |

## 2. Chưa chụp — hướng dẫn chụp thủ công (không dựng ảnh giả)
| # | Màn hình | Thao tác chính xác | Mục báo cáo |
|---|---|---|---|
| A | Danh sách Skill và các Skill hợp lệ (Skills page) | Mở trang Skills trên bản đã cài, bản sao dữ liệu data-final; chụp danh sách 28 gói và trạng thái | 3.3 / 2.5.2 (thay ô giữ chỗ 2.8, 2.9) |
| B | Phát hiện bảo mật và cách ly của ba gói rủi ro cao | Trang Skills → mở excel-legacy-auditor / data-entry-optimizer / system-telemetry-agent → «Xem phát hiện». KHÔNG bật gói. Chụp phần phát hiện, không chụp mã | 3.5.6 |
| C | Biên nhận cổng trước khi gửi | Mở một tệp gate-checks/*.json trong data-final (chỉ biên nhận, không có mã) hoặc chụp Bảng 3.18 | 3.5.6 |
| D | Trung tâm thực thi: hoạt động công cụ Gemini thật | Mở thẻ T09-r1 → «Xem diễn biến»; chụp cột «Trung tâm thực thi» (đã có một phần trong Hình 3.24) | 3.5.4 |
| E | Biểu đồ chuyển động OFF/ON cạnh nhau | Mở T05-r1 và T08-r1 lần lượt, ghép hai ảnh cạnh nhau bằng công cụ chỉnh ảnh (không chỉnh nội dung) | 3.5.4 |
| F | Bảng thống kê cuối trong giao diện | Chưa có màn hình tổng hợp thống kê trong ứng dụng; dùng sheet TongHop của AgentScope_Official_v3_Results.xlsx (chụp màn hình Excel) | 3.5.2 |
| G | 24 ô giữ chỗ gốc của báo cáo (Hình 2.7…3.19) | Các ô này mô tả lượt thực nghiệm cũ (48 đơn, 38/10 đơn). Không chèn ảnh của lượt mới vào đó vì mâu thuẫn với lời văn; cần chụp lại đúng kịch bản cũ hoặc sửa lời văn | chương 2, 3 |

## 3. Dữ liệu dùng để chụp
1. Dừng mọi tiến trình `agentscope-*`.
2. Sao chép `C:\Users\ADMIN\AgentScope-Official-v3\data-final` sang một thư mục mới (giữ cả `agentscope.sqlite3-wal`/`-shm`).
3. Chạy: `node scripts\capture-installed-final.mjs <exe đã cài> <thư mục sao chép> <thư mục ra> <jobs.json>`; `jobs.json` mẫu: `outputs/experiments/official-v3/screenshot-jobs.json`.
4. Khi tự chụp tay: khởi chạy ứng dụng đã cài với `--data-dir` trỏ tới bản sao, không dùng dữ liệu gốc.
