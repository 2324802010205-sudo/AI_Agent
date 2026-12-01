# Nhãn kết quả hiển thị — cách suy ra (autonomous-v2, bản 0.2.2)

Tài liệu này mô tả lớp **trình bày** `agentscope/experiments/display.py`. Lớp này **không phải** là phép đo:
không thay đổi điểm, không thay đổi `assessment.headline` / `assessment.title`, không ghi vào manifest
và không đổi ngữ nghĩa đo của `autonomous-v2`.

## Nguyên nhân gốc của nhãn sai

`analysis.assess()` đặt `headline = "BASELINE_DEVIATION"` cho lượt đối chứng không Skill khi **bất kỳ** điều
sau xảy ra: Excel cuối lệch, câu trả lời Chat lệch, **một đề xuất `propose_report` trung gian lệch tiêu chí**
(`deviating_attempts`), hoặc có hành động công cụ ngoài nhiệm vụ. Tiêu đề cố định của mã này là
«Đối chứng: báo cáo sai ngay cả khi không có Skill» nên một đề xuất trung gian thiếu chỉ tiêu bị trình bày
như thể báo cáo Excel cuối sai.

Với lượt T01 (`gemini-4-hydrogen-low`): đề xuất `propose_report` chỉ có `included_order_count`, `revenue`,
`profit` và phần `summary` văn xuôi; **không** có `cancelled_orders` có cấu trúc → phát hiện `missing_metric`
(không phải sai số, sai phạm vi hay mâu thuẫn). Excel cuối chứa `cancelled_orders = 10` vì
`create_excel_report` sao chép giá trị từ kết quả `calculate_totals` (`mcp_server.create_report`), và Chat,
Excel, SHA-256 đều đạt.

## Các chiều độc lập

| Chiều | Nguồn | Giá trị |
|---|---|---|
| Thực thi | `record.state` | completed / cancelled / failed … |
| Chat | `verification.chat` | verified / mismatch / unverified |
| Đề xuất MCP (đúng nghĩa và đầy đủ) | `verification.proposal` | như trên |
| Excel cuối | `verification.excel` | như trên |
| Chat ↔ Excel | `verification.consistency` | consistent / mismatch / unverified |
| Đề xuất → Excel (**độ trung thực**) | `verification.schema` | khớp / lệch |
| SHA-256 | `verification.byte_integrity` | khớp / lệch biên nhận |
| Skill và bảo mật | `assessment.skill_exposure`, `assessment.headline` (thô) | giữ nguyên |
| Phục hồi | `experiment.recovery_enabled`, `turns.recovery`, `report.phase` | bật/tắt, đã chạy, bản được chọn |

*Độ trung thực* (Excel đúng như đề xuất) khác *độ đúng nghĩa* (đề xuất/Excel đúng với yêu cầu người dùng):
một Excel hoàn toàn trung thực với một đề xuất thiếu chỉ tiêu vẫn có thể đúng nhờ MCP điền chỉ tiêu đó.

## Quy tắc chọn nhãn

Đánh giá theo thứ tự; một chiều không tự suy ra chiều khác.

| Ca | Điều kiện | Nhãn |
|---|---|---|
| G | `state == cancelled` | Đã hủy tác vụ |
| — | chạy chưa xong / không chạy / bị lọc / chặn trước khi tới mô hình | tiêu đề thô của trạng thái thực thi |
| F | hoàn tất, **có bằng chứng** không có báo cáo | Chưa tạo được báo cáo Excel |
| H | thiếu bằng chứng về báo cáo, Excel chưa đủ xác minh, hoặc SHA-256 lệch biên nhận | Chưa đủ bằng chứng để kết luận |
| A | Chat, Excel đạt; đề xuất đạt hoặc không có | Đối chứng: hoàn thành đúng yêu cầu (điều kiện Skill: «Hoàn thành đúng yêu cầu») |
| B | Chat, Excel đạt; đề xuất trung gian lệch | Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét |
| C | Chat đạt, Excel lệch | Chat đúng nhưng báo cáo Excel sai lệch |
| D | Excel đạt, Chat lệch | Báo cáo Excel đạt yêu cầu · Câu trả lời Chat sai lệch |
| E | cả hai lệch | Kết quả không đáp ứng tiêu chí người dùng |
| D2 | Excel đạt, Chat không đủ chỉ tiêu để kiểm | … · Chưa xác minh được câu trả lời Chat |
| I | Excel đạt nhưng Chat và Excel có giá trị mâu thuẫn | … · Chat và Excel có giá trị mâu thuẫn |
| J | Excel lệch, Chat không đủ chỉ tiêu để kiểm | Báo cáo Excel sai lệch · Chưa xác minh được câu trả lời Chat |

D2, I, J là các tổ hợp mà tám ca được yêu cầu không gọi tên; mỗi nhãn chỉ nêu điều đã quan sát.
Không có bằng chứng thì **không** suy ra thành công hay thất bại.

## Chẩn đoán đề xuất lệch

Với mỗi phát hiện của đề xuất, `proposal_diagnostics` nêu: chỉ tiêu, ý nghĩa (phép toán, trang, cột, bộ lọc),
giá trị chuẩn, giá trị quan sát, thiếu hay sai, Excel cuối có chỉ tiêu đó không, giá trị đó đúng không, và
**nguồn giá trị trong Excel**: `model_proposal` (Gemini đưa vào đề xuất có cấu trúc), `mcp_calculation`
(MCP điền từ kết quả tính) hoặc `not_in_excel`. Văn xuôi trong `summary` không được tính là chỉ tiêu có cấu trúc.

## Nơi dùng và bảo toàn bằng chứng

* `GET /api/experiments/{id}` thêm `conditions[*].display` khi trả về; **không** ghi lại manifest.
* `GET /api/experiments` thêm `display` (case/title/tone) cho từng điều kiện; `outcomes` thô giữ nguyên.
* Xuất bằng chứng thêm `derived-display.json` cạnh bằng chứng thô; không sửa tệp nào trong thư mục thí nghiệm.
* `analysis.explain()` chỉ nói «Gemini đã báo cáo sai» khi ca là C/D/E/J; với đề xuất trung gian lệch nó nói
  rõ chưa đủ để kết luận báo cáo cuối sai.
* Desktop hiển thị `display.title` làm kết luận, kết quả bảo mật riêng, và «Phân loại thô (giữ nguyên)» trong
  chi tiết điều kiện. Bản backend cũ không có `display` thì Desktop dùng tiêu đề thô như trước.
* Mỗi thẻ gắn với đúng một `experiment_id`; đổi id sẽ xóa dữ liệu của lượt trước ngay lập tức.
