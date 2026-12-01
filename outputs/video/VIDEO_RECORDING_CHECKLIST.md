# VIDEO_RECORDING_CHECKLIST — quay và kiểm tra video demo

> **Trạng thái: chưa có video nào được quay.** Công cụ đã được cài trên máy này và đã kiểm chứng hoạt động (xem mục 1), nhưng nội dung video cần bạn đọc lời dẫn, nên bản ghi cuối cùng chưa tồn tại. Không có số liệu thời lượng hay dung lượng nào được khẳng định cho video.

## 1. Công cụ đã cài (winget) và đã kiểm tra
| Công cụ | Phiên bản | Đường dẫn | Kiểm tra đã làm |
|---|---|---|---|
| OBS Studio | 33.0.3 | `C:\Program Files\obs-studio\bin\64bit\obs64.exe` | tệp tồn tại sau khi cài (cài thành công, mã thoát 0); chưa mở giao diện |
| FFmpeg | 9.1 (gyan.dev full) | `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_…\ffmpeg-9.1-full_build\bin\ffmpeg.exe` | chụp thử 3 giây vùng 128×72 bằng gdigrab, mã hóa H.264 30 fps, đo lại bằng ffprobe: h264, 3,0 s (tệp thử đã xóa; không ghi lại nội dung màn hình của bạn) |
| Micro | Microphone Array (Intel Smart Sound) | — | FFmpeg liệt kê được thiết bị; **chưa thu thử âm thanh** |
| Trình dẫn thao tác | `AgentScope-Desktop/scripts/demo-walkthrough.mjs` | — | chạy thử nhanh đủ 9 đoạn trên ứng dụng đã cài, không lỗi |
| Trình ghi/kiểm tra | `outputs/video/tools/record-demo.ps1` | — | `-ListDevices` và `-Verify` đã chạy; ghi âm + hình đầy đủ **chưa chạy** |

## 2. Quy trình quay (khuyến nghị)
1. Đóng thông báo, trình duyệt, ứng dụng chat; màn hình 1920×1080, tỷ lệ 100 %.
2. Mở sẵn: `report\Report_ANM_v2.pdf` (cho các đoạn 0:40, 5:35, 6:50, 7:50) và `outputs\AgentScope_Official_v3_Results.xlsx`.
3. **Cách A — OBS:** thêm nguồn «Display Capture» (hoặc «Window Capture» cho AgentScope) và «Audio Input Capture» (micro). Cài đặt → Output: x264, CBR 6000 kb/s, định dạng **MKV**; Video 1920×1080, 30 fps. Bấm *Start Recording*.
4. **Cách B — FFmpeg (một lệnh, ra MP4 đúng cấu hình nộp bài):**
   `powershell -File outputs\video\tools\record-demo.ps1 -Mic "Microphone Array (2- Intel® Smart Sound Technology for Digital Microphones)" -Out AgentScope_SkillGuard_demo.mp4` — nhấn **Q** để dừng. (Cấu hình 1200 kb/s hình + 96 kb/s tiếng, 30 fps, H.264/AAC.)
5. Trong một cửa sổ PowerShell khác, chạy trình dẫn thao tác (`VIDEO_SCRIPT_VI.md`, mục «Cách quay»), đọc lời dẫn theo từng đoạn. Quay từng đoạn riêng nếu muốn quay lại đoạn lỗi (`--from N`).
6. Nếu quay bằng OBS (MKV 6000 kb/s), nén lại bằng FFmpeg:
   `ffmpeg -y -i raw.mkv -vf "scale=1920:1080,fps=30" -c:v libx264 -preset slow -b:v 1200k -maxrate 1500k -bufsize 3000k -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart AgentScope_SkillGuard_demo.mp4`

## 3. Kiểm tra bắt buộc sau khi quay
`powershell -File outputs\video\tools\record-demo.ps1 -Verify AgentScope_SkillGuard_demo.mp4` in ra thời lượng, dung lượng, codec và kết luận ĐẠT/KHÔNG ĐẠT so với giới hạn **< 10 phút** và **< 100 MB**.
* Với ≈ 8:40 phút, cấu hình trên cho ≈ 80 MB (ước tính, **phải đo lại**).
* Xem lại toàn bộ ở 100 %: chữ thẻ kết quả, bảng, mã băm đọc được; không lộ thông tin cá nhân; âm thanh không rè; không có cảnh mở mã của ba gói; không bật gói nào.
* Phát được bằng trình phát Windows và trình duyệt.
* Ghi vào `VIDEO_RECORDING_LOG.md`: đường dẫn, thời lượng và dung lượng **đo được**, lệnh đã dùng, ngày quay. Chỉ khi có số đo thật mới được nói video đã đạt giới hạn.
