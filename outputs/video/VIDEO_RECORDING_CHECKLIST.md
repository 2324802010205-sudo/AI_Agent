# VIDEO_RECORDING_CHECKLIST — nhật ký quay video và cách quay lại

> **Trạng thái: video ĐÃ được quay và xuất** — `outputs\video\AgentScope_Demo.mp4`, SHA-256 `820f5d10a637d423…`.

## 1. Kết quả kiểm tra (ffprobe / ffmpeg, đo lại)
| Mục | Giá trị |
|---|---|
| Định dạng / codec | MP4, H.264 High, yuv420p |
| Độ phân giải / tốc độ khung | 1920x1080, 30 fps (15 600 khung hình) |
| Thời lượng | **520 s = 8:40** (< 10 phút) |
| Dung lượng | **77.0 MB** (< 100 MB; mục tiêu 75–85 MB) |
| Tốc độ bit | 1184 kb/s (hình), không có luồng âm thanh |
| Giải mã toàn bộ tệp | không lỗi |
| Quét hình | đã xem khung hình mỗi 4 giây suốt 8:40 của tệp cuối: chỉ có ứng dụng AgentScope và bảng tính, không thông báo, không cửa sổ lạ |

## 2. Cách đã quay
* **Ứng dụng:** bản AgentScope đã cài (`agentscope-desktop.exe`, v0.2.2, bản dựng 555c530504b1) trên **bản sao** dữ liệu đánh giá `AgentScope-Official-v3\screens-data`. Không gửi tin nhắn, không chạy thí nghiệm, không bật/chạy gói Skill nào; không bấm «Tải Excel», «Xuất bằng chứng» hay «Chạy kiểm tra cục bộ».
* **Con trỏ và thao tác thật:** `inputd.ps1` di chuyển con trỏ Windows thật bằng đường cong mượt và bấm thật; trước mỗi lần bấm kiểm tra cửa sổ dưới con trỏ chính là ứng dụng. Viền vàng quanh bằng chứng chỉ là một đường viền tạm thời vẽ trong phiên quay, không sửa ứng dụng.
* **Bảng tính:** mở bằng WPS Office (máy không có Microsoft Excel) trên **bản sao chỉ đọc** của `report.xlsx` T01-r1, T05-r1, T09-r1 và của `AgentScope_Official_v3_Results.xlsx`; chỉ chọn ô/chuyển sheet, không sửa.
* **Quay:** FFmpeg `gdigrab` 1920×1080, 30 fps, x264 gần như không mất dữ liệu; 9 đoạn (take) quay riêng, mỗi đoạn có đồng hồ riêng nên dài đúng kế hoạch; ghép bằng `assemble-demo.mjs` (cắt thẳng, chỉ mờ vào/ra ở đầu/cuối), nén hai lượt H.264.
* **Màn hình:** 1920×1200 ở tỷ lệ 125 % → ứng dụng được đặt đúng 1920×1080 vùng khách, chữ hiển thị lớn rõ.

## 3. Sự cố gặp khi quay và cách xử lý (trung thực)
| Sự cố | Xử lý |
|---|---|
| Thông báo Zalo xuất hiện trong khung hình ở bản quay thử | Windows 11 vẽ thông báo trong shell nên không phát hiện được bằng cửa sổ; công tắc chung không chặn Zalo. Giải pháp: đặt giá trị `Enabled=0` cho **từng** nguồn thông báo trong lúc quay (46 nguồn), **sao lưu trước** và **khôi phục chính xác** sau đó (đã kiểm tra: không còn giá trị nào bị để lại). Các đoạn có thông báo đã bị bỏ và quay lại. |
| Một cửa sổ khác che mất bảng tính vài giây (thấy VS Code bên dưới) | Thêm bộ theo dõi: mỗi 0,3 giây dò 6 điểm trong khung hình; cửa sổ của tiến trình lạ hoặc con trỏ lệch vị trí thì **hủy đoạn và quay lại**. Đoạn lỗi đã được bỏ. |
| Đoạn 2 chạy quá giờ và chưa tới chế độ SkillGuard ON | Rút gọn nhịp rồi quay lại; bản cuối có OFF rồi ON. |
| Bảng tính hiện thanh tab/quảng cáo của WPS | Dịch cửa sổ lên trên màn hình để chỉ còn lưới ô và thanh tab sheet; còn một dải công cụ định dạng mỏng ở mép trên. |
| Thanh «AI chưa xác minh» ở góc phải | Đúng thực tế: bản sao dữ liệu không đăng nhập mô hình. Lời dẫn có nói rõ. |

## 4. Quay lại một đoạn
```
cd AgentScope-Desktop
node scripts\record-product-demo.mjs --segments 5 --speed 1 --out ..\outputs\video\clips      # ví dụ: quay lại đoạn 5 (T09-r1)
node scripts\assemble-demo.mjs --clips ..\outputs\video\clips --out ..\outputs\video\AgentScope_Demo.mp4 --kbps 1400
```
Không chạm chuột/bàn phím lúc quay (con trỏ thật đang được điều khiển). Nếu quá trình bị dừng giữa chừng và thông báo vẫn tắt: `node scripts\record-product-demo.mjs --restore-notifications`.
Sau khi quay lại: chạy `python outputs\video\tools\make_script.py` để sinh lại lời dẫn với mốc thời gian mới.

## 5. Công cụ
OBS Studio 33.0.3 (đã cài, chưa dùng để quay video này), FFmpeg 9.1 (dùng để quay và nén), `outputs\video\tools\{record-demo.ps1, inputd.ps1, exceld.ps1, winctl.ps1, add-voiceover.ps1, make_script.py}`, `AgentScope-Desktop\scripts\{record-product-demo.mjs, demo-lib.mjs, assemble-demo.mjs}`.
