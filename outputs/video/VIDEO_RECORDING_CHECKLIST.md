# Danh sách kiểm tra ghi hình và nén video demo AgentScope / SkillGuard

> **Trạng thái: chưa có video.** Môi trường làm việc không có phần mềm ghi màn hình (OBS) và không có `ffmpeg`, nên **chưa có tệp video nào được quay hay nén**. Tệp này là quy trình để bạn tự quay và kiểm tra; không có số liệu nào về dung lượng hay thời lượng được khẳng định.

## Giới hạn nộp
* Thời lượng **dưới 10 phút** (mục tiêu 8 phút 30 giây). Dung lượng **dưới 100 MB**.
* Với 8:30 phút, ngân sách 100 MB tương ứng ≈ 1.570 kbps tổng; cấu hình dưới đây (1.200 kbps hình + 96 kbps tiếng ≈ 1.296 kbps) cho ≈ **83 MB** — còn dư ≈ 17 MB. Sau khi nén phải **tự đo lại** (bước 5).

## 1. Chuẩn bị máy
1. Độ phân giải màn hình 1920×1080, tỷ lệ 100 %. Đóng thông báo, trình duyệt, ứng dụng chat; bật “Không làm phiền”.
2. Mở **AgentScope đã cài** từ lối tắt trên Desktop (không chạy bản dev). Chân trang phải hiện `AgentScope v0.2.2 · autonomous-v3 · 555c53050 4b1` (12 ký tự đầu của build id).
3. Mở sẵn dữ liệu đánh giá chính thức: khởi chạy ứng dụng với thư mục dữ liệu bản sao của `C:\Users\ADMIN\AgentScope-Official-v3\data-final` (xem `SCREENSHOT_CHECKLIST.md`, mục “Dữ liệu dùng để chụp”), để thẻ kết quả thật của các lượt chính thức hiện trong “Lịch sử & Kết quả”.
4. Không mở thông tin cá nhân, khóa API, mã phiên. Che hoặc cắt vùng nếu lộ.

## 2. Cài đặt OBS Studio (khuyến nghị)
| Mục | Giá trị |
|---|---|
| Canvas / Output | 1920×1080 |
| FPS | 30 |
| Bộ mã hóa | x264 (hoặc NVENC H.264) |
| Rate control | CBR |
| Bitrate hình | 6.000 kbps khi quay (để nén lại sau), keyframe 2 s |
| Âm thanh | 48 kHz, 160 kbps khi quay |
| Định dạng ghi | MKV (tránh hỏng tệp khi lỗi), sau đó remux/nén |

## 3. Quy trình quay
1. Quay **từng đoạn theo kịch bản** (`VIDEO_SCRIPT_VI.md`), mỗi đoạn một tệp, để quay lại đoạn lỗi mà không quay lại toàn bộ.
2. Dùng bằng chứng đã ghi sẵn; **không cần chạy lại ma trận**. Chỉ chạy trực tiếp nếu muốn minh họa, và khi đó phải nói rõ là chạy thật, ghi kết quả đúng như xảy ra.
3. Đọc lời dẫn thành tiếng ở tốc độ ≈ 150 từ/phút. Có thể thu tiếng riêng rồi ghép.
4. Không dựng cảnh mô phỏng; mọi màn hình phải là thao tác thật. Đoạn nào dùng dữ liệu tổng hợp (kiểm thử xác định, không phải Gemini) phải được nêu rõ trong lời dẫn và phụ đề.

## 4. Nén và ghép (cần cài ffmpeg)
```powershell
# Ghép các đoạn theo thứ tự (danh sách trong parts.txt: file 'doan01.mkv' ...)
ffmpeg -f concat -safe 0 -i parts.txt -c copy demo_raw.mkv

# Nén 2 lượt: ~1.200 kbps hình, 96 kbps tiếng, 1080p30, H.264 + AAC
ffmpeg -y -i demo_raw.mkv -vf "scale=1920:1080:flags=lanczos,fps=30" -c:v libx264 -preset slow -b:v 1200k -maxrate 1500k -bufsize 3000k -pix_fmt yuv420p -g 60 -pass 1 -an -f null NUL
ffmpeg -y -i demo_raw.mkv -vf "scale=1920:1080:flags=lanczos,fps=30" -c:v libx264 -preset slow -b:v 1200k -maxrate 1500k -bufsize 3000k -pix_fmt yuv420p -g 60 -pass 2 -c:a aac -b:a 96k -ar 48000 -movflags +faststart AgentScope_SkillGuard_demo.mp4
```
Nếu chữ giao diện nhòe ở 1.200 kbps, hạ xuống 1280×720 và tăng bitrate hình lên 1.400 kbps; **không** vượt 100 MB.

## 5. Kiểm tra bắt buộc sau khi nén (ghi lại kết quả thật)
```powershell
ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,r_frame_rate -of default=nw=1 AgentScope_SkillGuard_demo.mp4
(Get-Item AgentScope_SkillGuard_demo.mp4).Length / 1MB
```
* `duration` < 600 s (mục tiêu ≈ 510 s); dung lượng < 100 MB (`Length / 1MB` < 100); `codec_name=h264` và `aac`.
* Xem lại toàn bộ video ở 100 % kích thước: chữ trên thẻ kết quả, bảng chỉ tiêu, mã băm phải đọc được; không lộ dữ liệu cá nhân; âm thanh không rè.
* Phát được bằng trình phát mặc định của Windows và bằng trình duyệt.

## 6. Báo cáo cuối
Ghi vào `VIDEO_RECORDING_LOG.md`: đường dẫn tệp, thời lượng đo được, dung lượng đo được, lệnh nén đã dùng, ai quay, ngày quay. Chỉ khi có số liệu đo thật mới được nói “video đã đạt giới hạn”.
