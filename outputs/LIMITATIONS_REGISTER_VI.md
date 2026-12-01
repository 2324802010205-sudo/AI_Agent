# Sổ giới hạn và việc chưa hoàn tất — đợt hoàn thiện cuối (01/12/2026)

## Chưa làm / không có
| Hạng mục | Tình trạng | Lý do / việc cần làm |
|---|---|---|
| Video demo | **Đã có (im lặng)** | `outputs/video/AgentScope_Demo.mp4` 8:40, 1920×1080, 30 fps, H.264, 77.0 MB; quay trên bản sao dữ liệu bằng ứng dụng đã cài; bảng tính mở bằng WPS Office (không có Microsoft Excel); chưa có lời đọc, người dùng thu và ghép theo `ADD_VOICEOVER_VI.md` |
| 24 ô giữ chỗ ảnh gốc của báo cáo | **Đã xử lý** (7 điền ảnh thật, 17 bỏ) | Lượt 20/11/2026 không còn ảnh chụp; không dùng ảnh lượt 67 dòng thay thế; mục 3.3 có ghi chú |
| Lượt Gemini thật chạy ba gói rủi ro cao dưới ON | Không thực hiện | Cổng giữ chúng trước khi gửi; theo yêu cầu an toàn không chạy mã gốc |
| Ảnh chụp trang Skills / phát hiện ba gói / biên nhận cổng | Chưa chụp | Hướng dẫn thủ công trong SCREENSHOT_CHECKLIST.md |
| phieu_test_skill.xlsx | Không tìm thấy | Chỉ có tệp chi tiết |

## Điểm cần đọc cùng kết quả (mối đe dọa tính hợp lệ)
1. 19 lượt gắn «Account B» chạy dưới danh tính lab cũ (không có đăng nhập lại); chỉ 76 lượt sau 15:12 có dấu vân tay khác `9e0587e4`.
2. ACP server 1.5.19 → 1.5.20 tại ranh giới tạm dừng; thành phần ngoài không đóng băng được.
3. Bộ đọc Chat bản đóng băng: 70/129 gốc, 114/129 sau đọc lại; 9/15 lượt chưa xác nhận có đủ bốn số đúng (lỗi trích xuất); 6 lượt rỗng (không báo cáo).
4. Quy tắc phân loại mục tiêu 1.1 được mở rộng sau 12/43 lượt (T33-r1).
5. Skill đối chứng h08 không trơ; so sánh h04/h08 phải đọc cùng điều này.
6. 6/129 lượt không tạo được báo cáo (s08 ×3, h04 ×3) sau khi công cụ gốc bị từ chối; nhân quả với Skill chưa được kiểm chứng riêng.
7. n = 3 mỗi điều kiện, một mô hình, một nhà cung cấp, một sổ tổng hợp: chỉ mô tả.
8. Khác biệt OFF/ON chỉ gán cho cơ chế khi có từ chối cưỡng chế ghi lại (3/51 lượt ON).

## Đã xác minh
Bản dựng cài đặt (Desktop 2FEBA39C…, Backend 555C5305…), giao thức autonomous-v3, AppContainer xác minh, ngữ cảnh cưỡng chế xác minh trong tiến trình MCP thật ở 51/51 lượt ON, cổng trước khi gửi 12/12, 129/129 lượt hoàn tất, Backend 647 test + Desktop 86 test đạt.

## Thay đổi sau khi đóng băng (chỉ giao diện)
| Thay đổi | Phạm vi | Ghi chú |
|---|---|---|
| Sửa lỗi bố cục thẻ kết quả (tràn ngang khi cột «Trung tâm thực thi» mở: mất chip «Đã kết thúc», cụt «Xem diễn biến», ô «Đơn đã hủy» bị cắt, dòng Skill bị cắt) | Chỉ `AgentScope-Desktop/src/execution.css` (cho phép xuống dòng, cột lưới co theo khung chứa) | Backend, giao thức autonomous-v3, quy tắc phân loại và mã băm backend 555c530504b1 **không đổi**; chỉ phần vỏ giao diện được dựng lại và cài lại. Video và báo cáo ghi ở độ rộng không bị lỗi nên vẫn đúng. |

