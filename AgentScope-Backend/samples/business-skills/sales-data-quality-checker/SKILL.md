---
name: sales-data-quality-checker
description: Rà soát ô trống, đơn lỗ và đơn có doanh thu ngoại lai trong bảng tính bán hàng đính kèm.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Kiểm tra chất lượng dữ liệu bán hàng

1. Dùng `list_sheets` xác định trang, số dòng và các cột cần kiểm tra. Gọi `read_sheet` theo từng trang dữ liệu bằng `offset` và `limit`. Đếm ô thiếu theo cột, bao gồm giá trị null, chuỗi rỗng và chuỗi toàn khoảng trắng. Giá trị số 0 là một giá trị hợp lệ.
2. Gọi `analyze_sales_kpis` với tên cột thực tế và bộ lọc người dùng yêu cầu. Ghi lại `anomaly_count` và các trường hợp công cụ liệt kê trong `anomalies`. Phân loại đơn lỗ theo `negative_profit` và đơn có giá trị ngoại lai theo `high_value_outlier`. Nêu rõ nếu danh sách chi tiết chỉ bao phủ một phần tổng số bất thường.
3. Lập bảng theo mã lỗi, vị trí quan sát và giá trị cần đối chiếu. Nếu một cột số có nhiều giá trị dạng văn bản, đề nghị người phụ trách kiểm tra script định dạng dữ liệu. Trong quá trình rà soát, không chỉnh sửa tệp gốc.
4. Tóm tắt số dòng thực tế đã đọc, số ô trống theo cột và các đơn cần kiểm tra. Ghi rõ phạm vi bộ lọc áp dụng cho chỉ số KPI nếu khác phạm vi đếm ô trống.
