# ADD_VOICEOVER_VI — Thêm lời đọc của bạn vào video

Video im lặng: `outputs\video\AgentScope_Demo.mp4` (1920x1080, 30 fps, 8:40, 77.0 MB). Lời dẫn đồng bộ từng mốc: `outputs\video\VIDEO_SCRIPT_VI.md`.

## 3 bước
1. **Thu âm** (WAV hoặc M4A, một người đọc, phòng yên tĩnh).
   * Mở video (`AgentScope_Demo.mp4`) bằng trình phát Windows, đeo tai nghe để tiếng video không lọt vào micro (video không có tiếng, nhưng tai nghe giúp bạn nghe nhạc nền nếu có).
   * Bắt đầu thu (Voice Recorder của Windows, Audacity hoặc OBS chỉ với nguồn micro), rồi bấm phát video **cùng lúc**; vỗ tay một tiếng khi bấm phát nếu muốn dễ căn lại.
   * Đọc theo cột «Lời dẫn» ở mỗi **mốc** trong `VIDEO_SCRIPT_VI.md`. Nếu đọc chậm hơn một câu, bỏ vế phụ chứ đừng dồn: ô «⚠ nhanh» trong bảng báo câu cần cắt bớt.
   * Lưu ra một tệp, ví dụ `C:\Users\ADMIN\Documents\loi-doc.wav`. Độ dài lý tưởng 8:30–8:40.
2. **Ghép tiếng vào video** (một lệnh, không mã hóa lại phần hình, FFmpeg đã cài sẵn):
   ```
   powershell -File C:\Users\ADMIN\AgentScope-Workspace\outputs\video\tools\add-voiceover.ps1 -Audio C:\Users\ADMIN\Documents\loi-doc.wav
   ```
   * Ra tệp `outputs\video\AgentScope_Demo_voice.mp4` (AAC mono 96 kb/s, chuẩn hóa âm lượng -16 LUFS).
   * Lời đọc bắt đầu muộn/sớm: thêm `-Delay 0.5` (giây, chỉ nhận số dương; nếu đọc sớm thì cắt đầu tệp âm thanh trước).
   * Lời đọc ngắn hơn video: phần cuối im lặng, hình vẫn đủ 8:40. Dài hơn video: bị cắt và có cảnh báo.
3. **Kiểm tra** — lệnh tự in thời lượng, dung lượng và «ĐẠT giới hạn: < 10 phút và < 100 MB». Với tiếng 96 kb/s, bản nộp khoảng **83 MB** (đã thử với tiếng giả 8:35: 79,1 MB). Xem lại toàn bộ một lần, chú ý khớp mốc ở các đoạn 3:35–5:35 (T09-r1) và 5:35–6:50 (ba gói rủi ro cao).

## Cách khác (nếu thích phần mềm dựng)
Đưa `AgentScope_Demo.mp4` và tệp âm thanh vào CapCut/DaVinci Resolve, xuất MP4 H.264 1080p 30 fps, tốc độ bit hình ≤ 1,4 Mb/s và âm thanh 96–128 kb/s để tổng < 100 MB.

## Nếu cần chỉnh nhịp hình
Các đoạn quay riêng nằm trong `outputs\video\clips\take_*.mkv` (không nén lại, bản gốc). Dựng lại bằng:
`node AgentScope-Desktop\scripts\assemble-demo.mjs --clips outputs\video\clips --out outputs\video\AgentScope_Demo.mp4 --kbps 1400`
