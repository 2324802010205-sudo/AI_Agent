# Hình vẽ lại cho báo cáo (24 sơ đồ)

- `hinh_<chương>_<số>.png`: ảnh 300 dpi đã chèn vào báo cáo (kích thước đúng bằng kích thước chèn, rộng tối đa 15,8 cm).
- `hinh_<chương>_<số>.svg`: bản vector, chữ giữ dạng văn bản (Times New Roman, 10 pt), mở và sửa được bằng Inkscape hoặc Word.
- `src/`: mã nguồn Python (matplotlib) sinh ra các hình. `figlib.py` là thư viện vẽ (khung, hình thoi, cơ sở dữ liệu, kho dữ liệu DFD, ranh giới tin cậy, sơ đồ tuần tự, ca sử dụng, ERD chân chim). `fig_ch1.py`, `fig_ch2*.py`, `fig_ch3.py` mô tả từng hình.
- Chạy lại: `python render.py` (cần matplotlib, Pillow và phông Times New Roman; đường dẫn phông đặt ở đầu `figlib.py`, hiện là `/mnt/c/Windows/Fonts`). Có thể vẽ một hình: `python render.py 2.2`.
- Quy ước: nền trắng, nét đen 0,8 pt, tô xám nhạt nhất là `#F2F2F2`, nhãn tiếng Việt, rẽ nhánh ghi Có/Không.
