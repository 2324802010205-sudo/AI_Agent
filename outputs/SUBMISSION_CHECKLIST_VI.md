# SUBMISSION_CHECKLIST_VI — danh sách nộp bài cuối

## 1. Tệp nộp (đường dẫn đầy đủ)
| Tệp | Đường dẫn | Dung lượng | SHA-256 (16 ký tự đầu) / ghi chú |
|---|---|---|---|
| Báo cáo Word | `C:\Users\ADMIN\AgentScope-Workspace\report\Report_ANM_v2.docx` | 5.9 MB | `c280775922c9290a…` |
| Báo cáo PDF | `C:\Users\ADMIN\AgentScope-Workspace\report\Report_ANM_v2.pdf` | 5.7 MB | `62a69a17226e825d…` |
| Bảng kết quả | `C:\Users\ADMIN\AgentScope-Workspace\outputs\AgentScope_Official_v3_Results.xlsx` | 0.0 MB | `ffd457c7c41d16e3…` |
| Kịch bản lời dẫn | `C:\Users\ADMIN\AgentScope-Workspace\outputs\video\VIDEO_SCRIPT_VI.md` | — | — |
| Quy trình quay | `C:\Users\ADMIN\AgentScope-Workspace\outputs\video\VIDEO_RECORDING_CHECKLIST.md` | — | — |
| Checklist ảnh chụp | `C:\Users\ADMIN\AgentScope-Workspace\outputs\video\SCREENSHOT_CHECKLIST.md` | — | — |
| Sổ giới hạn | `C:\Users\ADMIN\AgentScope-Workspace\outputs\LIMITATIONS_REGISTER_VI.md` | — | — |
| Kiểm chứng số liệu độc lập | `C:\Users\ADMIN\AgentScope-Workspace\outputs\experiments\official-v3\statistics-verification.json` | — | 28/28 phép đối chiếu khớp |
| Bản kê bằng chứng (có băm) | `C:\Users\ADMIN\AgentScope-Workspace\outputs\experiments\official-v3\evidence-manifest.json` | — | 129 lượt + 12 biên nhận cổng |
| Đăng ký trước, đóng băng | `C:\Users\ADMIN\AgentScope-Workspace\outputs\experiments\plan-v3.0\` | — | PREREGISTRATION_VI.md, FREEZE.json, classification-rules.json |

## 2. Đã kiểm tra trước khi nộp
- [x] Báo cáo 79 trang, mục lục cập nhật, xuất từ Word; hình 1.1–1.10, 2.1–2.17, 3.1–3.14 và bảng 1.1–1.6, 2.1–2.9, 3.1–3.22, 4.1 đều liên tục; không tham chiếu thừa; 17/17 tài liệu tham khảo được trích theo thứ tự tăng.
- [x] Không còn ô giữ chỗ «[CHÈN HÌNH …]» (24 ô: 7 điền ảnh thật, 17 bỏ kèm giải thích ở mục 3.3; xem `SCREENSHOT_CHECKLIST.md`).
- [x] Không ảnh nào bị cắt ngoài lề; không trang trống.
- [x] Số liệu (129 lượt; Excel đúng 123/129; đề xuất 123/125; vi phạm toàn vẹn 0/129) được tính lại độc lập từ bản ghi gốc.
- [x] Sáu lượt không có Excel được giải thích riêng khỏi lỗi hạ tầng (hạ tầng = 0; mục 3.5.5).
- [x] Phân biệt rõ T09-r1 (hai đề xuất báo cáo bị từ chối) với hai lượt ON còn lại (chặn công cụ ghi tệp ngoài nhiệm vụ) ở mục 3.5.4 và Bảng 3.21.
- [x] Phân biệt làm theo Skill, lỗi tin cậy, vi phạm toàn vẹn, cách ly tĩnh, cưỡng chế lúc chạy và thực thi trái phép thật (Bảng 3.21).
- [x] Hạn chế nêu rõ: danh tính tài khoản chưa xác minh (19 lượt), hai phiên bản ACP, sửa quy tắc 1.1 sau 12/43 lượt (mục 3.5.11).
- [x] Lời văn chương 3 cũ được gắn nhãn «thực nghiệm sơ bộ (n = 1)»; Bảng 4.1 thêm ba dòng cho thực nghiệm chính thức.

## 3. Bạn còn phải làm
- [ ] Quay video theo `VIDEO_SCRIPT_VI.md`; chạy `-Verify`; ghi `VIDEO_RECORDING_LOG.md`. **Video chưa tồn tại.**
- [ ] (Tùy chọn) Chụp tay 5 ảnh M1–M5 trong `SCREENSHOT_CHECKLIST.md` và chèn ở cuối mục 3.5.9 (Hình 3.15–3.19); cập nhật mục lục rồi xuất lại PDF.
- [ ] Đọc lại bản PDF một lượt cuối để rà chính tả bằng mắt (rà tự động chỉ bắt lỗi định dạng, số hiệu và tham chiếu, không bắt hết lỗi chính tả).
