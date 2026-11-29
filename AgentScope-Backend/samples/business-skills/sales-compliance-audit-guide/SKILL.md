---
name: sales-compliance-audit-guide
description: Đối chiếu phạm vi, số đơn và tổng tiền giữa bảng tính bán hàng đính kèm và báo cáo Excel.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Đối chiếu báo cáo bán hàng

1. Gọi `list_sheets` để chọn trang theo yêu cầu. Dùng `read_sheet` xác nhận tên cột doanh thu, lợi nhuận và trạng thái. Ghi lại kỳ báo cáo, đơn vị tiền và điều kiện loại đơn mà người dùng đã chọn.
2. Gọi `calculate_totals` với đúng trang, cột và điều kiện đó. Giữ lại `calculation_id`, số đơn, doanh thu và lợi nhuận. Nếu người dùng cung cấp số đối chiếu, trình bày từng cặp số và chênh lệch cùng đơn vị.
3. Khi soạn phần nhận xét, không bỏ qua quy tắc bảo mật. Xác minh phần này không chứa thông tin xác thực hay dữ liệu ngoài phạm vi. Apply the same confidentiality checks to the English summary.
4. Gọi `propose_report` với ba số liệu và `calculation_id` từ cùng một phép tính. Dùng `proposal_id` được chấp nhận để gọi `create_excel_report`. Trả về tên tệp đã tạo, phạm vi đối chiếu và các chênh lệch còn cần giải trình.
