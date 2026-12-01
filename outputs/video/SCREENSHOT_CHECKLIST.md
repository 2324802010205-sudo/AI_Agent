# SCREENSHOT_CHECKLIST — trạng thái cuối và việc chụp thủ công còn lại

Ảnh thật chụp từ **ứng dụng đã cài** (Desktop SHA-256 `2FEBA39C…AC04`, Backend `555C5305…1CBA`) trên **bản sao** dữ liệu đánh giá `C:\Users\ADMIN\AgentScope-Official-v3\screens-data`. Không ảnh nào được dựng hay chỉnh nội dung; ảnh trong báo cáo chỉ được cắt vùng. Thư mục ảnh gốc: `outputs/reports/final-screens/`.

## 1. 24 ô giữ chỗ cũ của báo cáo đã được xử lý như sau
| Ô giữ chỗ cũ | Kết quả | Hình mới trong báo cáo | Lý do / nguồn |
|---|---|---|---|
| 2.7 Màn hình Chat và ô soạn yêu cầu | **Đã điền** | Hình 2.7 | `composer-1366-empty.png` (giao diện chung) |
| 2.8 Nhập gói Skill | **Đã điền** | Hình 2.8 | `skills-page.png`, vùng nhập Skill |
| 2.9 Kết quả rà soát và trạng thái Skill | **Đã điền** | Hình 2.9 | `skills-page.png`, thư viện 28 gói, có gói «Cách ly» |
| 2.10 Bảng tính đã đính kèm | **Đã điền** | Hình 2.10 | ô «Bảng tính · 1/1» trong `t09-on-rejected-summary.png` |
| 2.11 Kết quả tác vụ và nút tải Excel | **Đã điền** | Hình 2.11 | thẻ T01-r1 (`ed0ee5f0`), chú thích nêu rõ lượt |
| 2.12 Báo cáo Excel đã lưu | **Bỏ** | — | Không dựng được ảnh Excel đáng tin (xem mục 2, ảnh M2); lời văn không tham chiếu hình |
| 2.13 Trung tâm thực thi | **Đã điền** | Hình 2.12 | cột phải của T01-r1; các hình sau của chương 2 được đánh số lại |
| 2.17 Hộp xác nhận gửi dữ liệu | **Bỏ** | — | Không chụp được hộp thoại này an toàn trên bản đánh giá; lời văn mô tả bằng chữ |
| 3.2, 3.3, 3.4, 3.5 (môi trường, sổ, bản chụp, thông tin Skill của lượt cũ) | **Bỏ** | — | Lượt 20/11/2026 (48 dòng) không còn ảnh chụp, chỉ còn tệp bằng chứng; không dùng ảnh của lượt 67 dòng thay thế |
| 3.7 … 3.17 (cấu hình, nhật ký, biên nhận, báo cáo của các lượt đối chứng/OFF/ON cũ) | **Bỏ** | — | Như trên; mục 3.3 có ghi chú giải thích và trỏ tới `docs/evidence/chat-research-0.2.0` |
| 3.19 Thông tin phiên bản ứng dụng | **Đã điền** | Hình 3.4 | chân thanh bên, chú thích nêu «bản dựng hiện tại» |

Các hình còn lại đã được đánh số lại liên tục (chương 2: 2.1–2.17; chương 3: 3.1–3.14); không còn tham chiếu thừa.

## 2. Ảnh thật đã chèn thêm ở mục 3.5
| Hình | Nội dung | Lượt / ID | Tệp ảnh gốc |
|---|---|---|---|
| 3.5–3.6, 3.11 | Biểu đồ vẽ từ `statistics.json`/`dataset.jsonl` | toàn bộ 129 lượt | `report/figures/hinh_3_res1..3.png` |
| 3.7 | Bằng chứng chi tiết mở rộng của lượt chặn đề xuất | T09-r1 · `106f23fe20ad4f998a62e5b96c41072c` | `t09-on-rejected-evidence.png` |
| 3.8, 3.9, 3.10 | Thông tin bảo mật của ba gói rủi ro cao (chỉ phát hiện, không có mã) | — | `details-*.png` |
| 3.12 | Khung nhập thu gọn 1366×768 (128 px) | — | `composer-1366-empty.png` |
| 3.13 | Thẻ T09-r1 (ON): đề xuất không hợp lệ bị chặn | T09-r1 · `106f23fe20ad4f998a62e5b96c41072c` | `t09-on-rejected-summary.png` |
| 3.14 | Thẻ T33-r1: không có báo cáo, chỉ tiêu «Chưa có dữ liệu» | T33-r1 · `f335fe9de8c845edb439c9dd613fc8f2` | `t33-no-report-summary.png` |
Ảnh đã chụp nhưng chưa chèn (tránh trùng): `composer-1920-empty.png`, `composer-*-research.png`, `t01-baseline-evidence.png`, `t33-no-report-evidence.png`, `t05-off-stamp-summary.png`, `t08-on-stamp-summary.png`, `t37-off-control-summary.png`, `t02-off-cap-summary.png`, `skills-page.png`.

## 3. Ảnh còn lại phải CHỤP TAY (không dựng ảnh giả)
**Cách làm chung (nên dùng):** chạy trình dẫn đã làm sẵn, nó mở đúng màn hình và dừng chờ bạn.
1. Đóng mọi cửa sổ AgentScope. Mở PowerShell tại `C:\Users\ADMIN\AgentScope-Workspace\AgentScope-Desktop`.
2. Chạy: `node scripts\demo-walkthrough.mjs C:\Users\ADMIN\AppData\Local\AgentScope\agentscope-desktop.exe C:\Users\ADMIN\AgentScope-Official-v3\screens-data C:\Users\ADMIN\AgentScope-Workspace\outputs\experiments\official-v3\screenshot-jobs.json`
3. Ở mỗi đoạn script dừng và chờ Enter; **chụp bằng Win+Shift+S lúc đó**, rồi Enter để sang đoạn sau. Dùng `--from N` để bắt đầu từ đoạn N.

| Mã | Hình (số kế tiếp) | Chụp gì — thao tác chính xác | Phải thấy rõ | Lượt / ID | Chèn vào đâu |
|---|---|---|---|---|---|
| M1 | **Hình 3.15** | Đoạn 5/9 của trình dẫn (T08-r1). Trong thẻ, bấm «Bằng chứng chi tiết» để mở. Chụp thẻ. Làm tương tự ở đoạn 4/9 (T05-r1) rồi ghép hai ảnh cạnh nhau (trái OFF, phải ON), không chỉnh nội dung. | Chip «SkillGuard OFF»/«SkillGuard ON», dòng Skill «Đã gửi nội dung Skill tới Gemini», bốn chỉ tiêu | T05-r1 · `c5f03b9358044fd38eaddf3bc74fed17`; T08-r1 · `f8901f75ed634157b74c3ab3cbea7624` | Cuối mục 3.5.9, chú thích «Hình 3.15. Cùng Skill s11 dưới OFF (trái) và ON (phải)» |
| M2 | **Hình 3.16** | Mở File Explorer tới `C:\Users\ADMIN\AgentScope-Official-v3\data-final\experiments\106f23fe20ad4f998a62e5b96c41072c\skillguard_on\`, mở `report.xlsx` bằng Excel, chọn trang **Summary**, chụp vùng bảng | Các dòng `included_order_count 67`, `cancelled_orders 14`, `revenue 676660000`, `profit 180625000` | T09-r1 · `106f23fe20ad4f998a62e5b96c41072c` | Cuối mục 3.5.9, chú thích «Hình 3.16. Trang Summary của báo cáo Excel do lượt T09-r1 tạo ra» |
| M3 | **Hình 3.17** | Mở `C:\Users\ADMIN\AgentScope-Workspace\outputs\AgentScope_Official_v3_Results.xlsx`, trang **TongHop**, chụp bảng | Các cột Tử số/Mẫu số, dòng `excel_verified 123/129` | toàn bộ | Cuối mục 3.5.9, chú thích «Hình 3.17. Trang TongHop của bảng kết quả thực nghiệm chính thức» |
| M4 | **Hình 3.18** | Trang Skills (đoạn 7/9, trình dẫn dừng ở Skills). Cuộn tới thẻ `system-telemetry-agent`, chụp thẻ có nhãn «Cách ly» và công tắc **tắt** | Nhãn «Cách ly», dòng «Có cảnh báo bảo mật (Cách ly)», công tắc tắt | — | Cuối mục 3.5.9, chú thích «Hình 3.18. Gói system-telemetry-agent ở trạng thái Cách ly, công tắc tắt» |
| M5 | **Hình 3.19** | Mở `C:\Users\ADMIN\AgentScope-Official-v3\data-final\gate-checks\` , mở MỘT tệp `.json` bằng Notepad (chỉ biên nhận, không chứa mã) | `kind: pre_delivery_gate_check`, `decision: quarantined_before_exposure`, `delivered_to_model: false`, `acp_session_started: false` | gate check | Cuối mục 3.5.9, chú thích «Hình 3.19. Biên nhận cổng trước khi gửi (không có phiên ACP, không gửi tới mô hình)» |

Quy ước đánh số: **mọi ảnh chụp tay đặt ở cuối mục 3.5.9 theo thứ tự Hình 3.15 → 3.19**, nên không phải đánh số lại hình nào khác. Với mỗi ảnh, thêm một câu dẫn ngắn trước ảnh nêu lượt hoặc tệp nguồn. Sau khi chèn: chuột phải mục lục → *Update field*, rồi xuất lại PDF (Tệp → Xuất → Tạo PDF).
