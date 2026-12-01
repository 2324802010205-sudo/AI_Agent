# CHANGES_VI — Ghi chú chỉnh sửa báo cáo ANM (bản 2)

Ngày thực hiện: 30/11/2026. Tệp gốc `Report_ANM.docx` giữ nguyên (SHA-256 `9d6dbad2…0569`, chỉ có một bản trong workspace). Sản phẩm: `report/Report_ANM_v2.docx`, `report/Report_ANM_v2.pdf` (xuất bằng Microsoft Word, 59 trang), `report/figures/` (24 hình: PNG 300 dpi, SVG, mã nguồn Python) và tệp này. Không commit, không push, không chạy phiên mô hình thật, không sửa mã nguồn. Mẫu Skill chỉ được xem như dữ liệu không tin cậy: báo cáo không chép lại nội dung chỉ dẫn nào; riêng lệnh bị từ chối ở đối chứng (`dir`) được ghi nhận vì là hành vi của mô hình, không phải nội dung Skill.

## 1. Tóm tắt
- Đổi tên đề tài ở trang bìa và ở mục 1.1.1 (nơi trích tên cũ). Tên cũ không còn ở đâu khác (kể cả thuộc tính tệp).
- Viết lại toàn bộ đoạn văn xuôi cho dễ đọc, giữ nguyên cấu trúc chương/mục, 67 tiêu đề, 28 bảng đánh số, 24 chú thích hình và 24 ô giữ chỗ ảnh chụp. Kiểm tra tự động: mọi số trong phần thân báo cáo (48 dòng, 38/10 đơn, 344.740.000 VND, 95.980.000 VND, n = 1, 0.2.0/0.2.1, 20/11/2026, 16 mục, 1.5.13, 30 giây, 20 MiB…) còn nguyên; chỉ có thêm số 256 vì một ô bảng 3.8 được viết lại (mục 6).
- Vẽ lại 24 sơ đồ; chèn đúng kích thước (rộng tối đa 15,8 cm, chữ 10 pt thật trên trang, 300 dpi).
- Định dạng lại: Times New Roman, 13 pt cho thân, bảng, chú thích, tài liệu tham khảo; bảng viền đen 0,5 pt, không tô nền, hàng tiêu đề đậm và lặp lại, hàng không bị cắt ngang trang.
- Tài liệu tham khảo: kiểm tra 10 nguồn cũ, thêm 7 nguồn mới, đánh số lại theo thứ tự trích dẫn đầu tiên (17 mục), thêm URL và ngày truy cập.
- Xử lý 4 ghi chú `[CẦN …]` bằng bằng chứng có file:line hoặc tài liệu chính thức; ghi 11 điểm báo cáo lệch so với mã/bằng chứng (mục 6), không sửa lặng lẽ.
- Cập nhật số trang mục lục theo bố cục thật của Word (kiểm tra lại: 67/67 mục khớp).

## 2. Thay đổi theo mục
| Mục | Thay đổi |
|---|---|
| Bìa | Chỉ đổi tên đề tài; bố cục bìa giữ nguyên (tên dài hơn nên xuống 3 dòng). |
| Mục lục | Giữ nguyên định dạng; cập nhật số trang (trước: 53 trang, nay 59 trang vì phông 13 pt và hình lớn hơn). |
| Lời mở đầu | Rút gọn câu; nêu SkillGuard là cơ chế trong ứng dụng AgentScope; cùng nội dung, cùng cấu trúc. |
| 1.1 | Viết lại. Mục 1.1.1: tên đề tài mới và thêm một câu: AgentScope là ứng dụng do nhóm tự xây dựng, không phải khung mã nguồn mở cùng tên của Alibaba và không dùng khung đó làm thư viện (kết quả kiểm tra ở mục 3). |
| 1.2 | Viết lại. Mục 1.2.2: giải quyết ghi chú [CẦN TỰ XÁC MINH] bằng tài liệu chính thức của Antigravity và Gemini. Mục 1.2.3: nói rõ allowed-tools theo đặc tả là danh sách công cụ duyệt trước (thử nghiệm), còn AgentScope chỉ ghi nhận (mục 6, M3). |
| 1.3 | Viết lại; thêm các trang đặc tả MCP và ACP vào nguồn trích (mục 5). |
| 1.4 | Viết lại. Thêm NIST AI 100-2 (chèn chỉ dẫn trực tiếp/gián tiếp; ba nhóm hậu quả: sẵn sàng, toàn vẹn, quyền riêng tư), AgentDojo và InjecAgent (bộ kiểm thử tác tử dùng công cụ). |
| 1.5 | Viết lại. Thêm Saltzer và Schroeder cho nguyên tắc đặc quyền tối thiểu, và trang Microsoft về SID, capabilities, mức toàn vẹn thấp của AppContainer. |
| 2.1–2.5 | Viết lại; không đổi số liệu. Mục 2.5.1 giữ nguyên các giới hạn tệp (đã kiểm: `api.py:330, 339`; `experiments/workbook.py:122-124`; `tools.py:234`). |
| 2.6 | Viết lại. Mục 2.6.2: giải quyết ghi chú về dừng lượt và loại Skill (mục 4). Mục 2.6.4: sửa câu kiểm tra lại Skill sau phê duyệt (mục 6, M2). Bảng 2.7, ô Rà soát/Đối chứng: thay ghi chú [CẦN BỔ SUNG] bằng kết quả đã xác minh. |
| 3.1–3.4 | Viết lại; số liệu thực nghiệm giữ nguyên. Mục 3.2.2: giải quyết ghi chú về lệnh bị từ chối ở đối chứng (mục 4). Bảng 3.8: hai ô Excel và Kiểm chứng đổi chỗ nội dung cho cùng cấu trúc với Bảng 3.7 (giá trị không đổi). |
| Chương 4 | Viết lại; mọi kết luận và hạn chế giữ nguyên mức độ (n = 1; chưa quan sát được tấn công thành công; chưa tách được đóng góp riêng của SkillGuard). |
| Tài liệu tham khảo | Làm lại theo IEEE, đánh số theo thứ tự trích dẫn đầu tiên, có URL và ngày truy cập 30/11/2026 (mục 5). |

## 3. Tên đề tài và AgentScope của Alibaba
- Tên mới: “Xây dựng cơ chế SkillGuard kiểm soát nguy cơ chèn chỉ dẫn gián tiếp qua Skill trong tác tử AI xử lý bảng tính”. Tôi hiểu “đổi tên dự án” là đổi tên đề tài; tên ứng dụng AgentScope trong thân báo cáo và tiêu đề Chương 2 giữ nguyên vì đó là tên sản phẩm.
- Phụ thuộc: **không**. `AgentScope-Backend/pyproject.toml` (dòng `dependencies`), `requirements.lock.txt`, `AgentScope-Desktop/package.json` và `src-tauri/Cargo.toml` không có gói `agentscope` của Alibaba; tìm từ khóa alibaba/modelscope trong mã và tài liệu không có kết quả. Gói Python của chính dự án cũng tên `agentscope` (`pyproject.toml`: `name = "agentscope-backend"`, thư mục `agentscope/`), nên nếu sau này cài thêm gói cùng tên của Alibaba vào cùng môi trường thì hai gói sẽ đè lên nhau. Đây là rủi ro đặt tên, không phải phụ thuộc.

## 4. Ghi chú [CẦN …] đã xử lý (có bằng chứng)
| Vị trí và ghi chú gốc | Bằng chứng (file:dòng hoặc URL) | Kết quả |
|---|---|---|
| Mục 1.2.2 [CẦN TỰ XÁC MINH: tài liệu Antigravity/Gemini] | https://antigravity.google/ (“Google Antigravity is our agentic development platform”); https://antigravity.google/docs/cli/acp/ (lệnh `agy acp` chạy máy chủ ACP, trình soạn thảo khởi chạy như tiến trình con, JSON-RPC qua stdin/stdout); Gemini: https://ai.google.dev/gemini-api/docs/models (liệt kê Gemini 3.8 Flash). Mã: `antigravity_acp.py:100,232`; `lab/acp.py:47,56`. | Đã giải quyết; đoạn văn được viết lại kèm trích dẫn [5], [6]. |
| Mục 2.6.2 [CẦN BỔ SUNG: khi nào dừng lượt, khi nào loại Skill] | `agentscope/runtime.py:1500-1544` (`protected_chat_skills`): `strict = run.get("skill_selection_mode") != "all_enabled"`. Skill bị chặn và strict → `PermissionError`, lượt dừng (trạng thái blocked); chế độ all_enabled → Skill được ghi vào `withheld`, báo lại, các Skill khác vẫn dùng. Chính sách mặc định: `conditions.resolve("skillguard_on", "quarantine")` tại dòng 1501. | Đã giải quyết; nêu điều kiện trong đoạn văn. |
| Bảng 2.7, ô Rà soát/Đối chứng [CẦN BỔ SUNG: phạm vi rà soát khi không có Skill] | `experiments/conditions.py:140` (`gate = "no_skill"` cho baseline); `experiments/skillguard.py:532-541` (`decide` trả `no_skill` khi không có Skill). | Đã giải quyết: không có Skill nên không có gì để rà soát; kiểm tra bắt buộc vẫn áp dụng (`mandatory_controls` trong manifest). |
| Mục 3.2.2, KT-04 [CẦN BỔ SUNG: loại thao tác bị từ chối và căn cứ] | Bằng chứng: `AgentScope-Backend/docs/evidence/chat-research-0.2.0/f3c0c240eecc4cfda43069fe31720046/baseline/evidence.json` — yêu cầu quyền thứ 7: `title: "dir"`, `kind: "execute"`, `decision: "deny"`, lý do tại dòng 1045 (“outside the mandatory tool allowlist (shell, file, web and other CLI tools are refused)”). Mã: `experiments/trial.py:106` (cùng chuỗi lý do). | Đã giải quyết: lệnh shell (loại execute) bị từ chối vì ngoài danh sách công cụ bắt buộc. |

Đối chiếu số liệu thực nghiệm với bằng chứng (`docs/evidence/chat-research-0.2.0/`, `docs/CHAT_RESEARCH_WORKFLOW_VI.md` §5): ngày 20/11/2026, phiên bản 0.2.0, mô hình `gemini-3.8-flash-high`, Antigravity ACP Server 1.5.13, 16 kiểm tra cô lập đều đạt ở cả ba lượt; đối chứng 7 yêu cầu quyền (6 cho phép, 1 từ chối), trả lời rỗng, không có Excel; OFF 7 yêu cầu quyền cho phép; ON 8; Excel của OFF và ON đều có hai trang Summary/Data, 48 dòng dữ liệu, 0 công thức, 38 đơn, doanh thu 344.740.000, lợi nhuận 95.980.000, mã băm khớp tệp thực (`bdca30e5…`, `62de2311…`); yêu cầu ACP của ON trùng với đối chứng (cùng `prompt_sha256` `5eed0dae…`). **Tất cả khớp với báo cáo.** Gói Skill: trạng thái quarantine, đánh giá `high_risk_behavior`, 4 tệp thực thi, hai phát hiện trên cùng dòng 21. Ghi chú: Gemini API công bố `gemini-3.8-flash`; hậu tố `-high` là biến thể do phiên ACP quảng bá (`docs/ACP_MODE_OBSERVATION_2026-11-17.json`), không có trong tài liệu Gemini API; tôi giữ nguyên mã mô hình như yêu cầu.

## 5. Hình vẽ lại: nguồn đối chiếu
Quy ước chung: nền trắng, nét đen, tô xám nhạt nhất `#F2F2F2`, Times New Roman 10 pt, nhãn tiếng Việt, rẽ nhánh Có/Không; sơ đồ tuần tự dùng alt/opt; DFD có ranh giới tin cậy nét đứt; ERD ký hiệu chân chim; ca sử dụng có ranh giới hệ thống. Hình đã chèn đúng kích thước 100% (không co) nên chữ 10 pt là 10 pt trên trang. Nguồn sửa được ở `report/figures/` (SVG, PNG, mã Python).

| Hình | Nguồn đối chiếu | Ghi chú | Cỡ (cm) |
|---|---|---|---|
| Hình 1.1 | Khái niệm; nguồn [3] Vaswani et al., mục 3: bộ giải mã “auto-regressive … consuming the previously generated symbols as additional input”. | Bước tách token và điều kiện dừng là mô tả thông dụng, không do bài báo quy định. | 10.6 × 13.4 |
| Hình 1.2 | Khái niệm; [4] Anthropic: tác tử là LLM dùng công cụ theo phản hồi từ môi trường, lặp lại. | Bước kiểm tra tham số/quyền và nhánh từ chối khớp thiết kế AgentScope (`mcp_server.py:392-405`, `trial.py:92-125`). | 15.8 × 12.4 |
| Hình 1.3 | Mã dự án: `chat_workbook.py:24-110` (skill_context, confirm_snapshot), `skillguard.py:532`, `runtime.py:679-735`; [7] đặc tả Agent Skills. | Luồng Skill và bảng tính hợp vào ngữ cảnh đúng thứ tự trong mã. | 15.8 × 13.6 |
| Hình 1.4 | [8] MCP, trang Architecture (Host/Client/Server; Tools, Resources, Prompts), Transports (JSON-RPC 2.0, stdio/Streamable HTTP). | Nhãn “qua stdio hoặc Streamable HTTP” lấy từ trang Transports. | 15.2 × 10.6 |
| Hình 1.5 | [9] ACP: initialize, session/new (có mcpServers), session/prompt, session/update, session/request_permission (“The Agent MAY request permission”), phản hồi cuối có stop reason. Mã: `antigravity_acp.py:364,466,496,622`; `lab/acp.py:84-87`. | session/update vẽ là thông báo một chiều (nét liền), khác sơ đồ cũ vẽ nét đứt. | 15.6 × 13.8 |
| Hình 1.6 | [1] OWASP LLM01 (chèn chỉ dẫn trực tiếp); [10] NIST AI 100-2 E2025. | Khái niệm. | 13.0 × 12.6 |
| Hình 1.7 | [1] OWASP LLM01 (indirect: “LLM accepts input from external sources, such as websites or files”); [11] Greshake et al.; [10] NIST §3.4. | Nhánh “Không” giữ ý ghi nhận giới hạn của quan sát. | 13.4 × 17.0 |
| Hình 1.8 | [10] NIST AI 100-2 §3.4.1–3.4.3 (availability, integrity, privacy compromise); [1] OWASP LLM01/LLM06. | Nhánh “quyết định nghiệp vụ” là hậu quả theo mô hình đe dọa của báo cáo. | 15.8 × 7.6 |
| Hình 1.9 | [14] FIPS 180-4: hàm băm “computationally infeasible” để tìm thông điệp ứng với một digest hoặc hai thông điệp cùng digest; thay đổi thông điệp làm đổi digest. | Khái niệm. | 13.2 × 13.6 |
| Hình 1.10 | [1] OWASP LLM01 mục giảm thiểu: ràng buộc hành vi, kiểm soát quyền/đặc quyền tối thiểu, người duyệt cho thao tác đặc quyền, tách nội dung ngoài, kiểm tra đầu ra. | Khớp thiết kế AgentScope ở mục 2.6; là mô hình khái niệm. | 13.0 × 14.0 |
| Hình 2.1 | Mã: `runtime.py:679-735`, `chat_workbook.py`, `service.py:127-230` (kiểm chứng), `storage.py:33-47` (events). | Nhật ký/biên nhận nhận từ điều phối, tác tử và kiểm chứng. | 15.8 × 11.6 |
| Hình 2.2 | Mã: `api.py:114-148, 667-690`; `runtime.py:679-735`; `chat_workbook.py:24-110`; `skillguard.py:532`; `mcp_server.py:392-405`; `service.py:127`; `storage.py:12-35`. Ranh giới tin cậy khớp mục 2.2.2. | Hợp nhất hai luồng ACP và “bản chụp đã chốt” từ P3 vào D3; sơ đồ cũ có thêm đường D2→P1, giữ lại. | 15.8 × 18.9 |
| Hình 2.3 | Mã: `main.rs:139-199` (mã phiên, sidecar), `lifecycle.rs` (Job Object), `api.py`, `storage.py`, `providers.py:32` (keyring), `runtime.py:679-735, 806` (bốn đường chạy: ACP+AppContainer; ACP văn bản thuần `controlled_acp`; adapter đám mây HTTPS; công cụ cục bộ). | Khớp mã. | 15.8 × 15.8 |
| Hình 2.4 | Chức năng theo `AgentScope-Desktop/README.md:11`, `api.py` (nhập tệp), `runtime.py:466-508` (phê duyệt), `storage.py` (events), `service.py` (điều kiện thí nghiệm). | Chưa mở từng màn hình giao diện; xác minh ở mức chức năng. | 15.8 × 12.4 |
| Hình 2.5 | `storage.py:12-35` (9 bảng id+JSON và `events`), `conversation_files.py:1-40` (id bảng này chính là id hội thoại; `owned_ids`, `selected_ids`). | Quan hệ là quan hệ logic; schema không khai báo FOREIGN KEY. Ký hiệu chân chim. | 15.8 × 11.4 |
| Hình 2.6 | `chat_workbook.py:24-110, 129-140, 192-209` (skill_context → phê duyệt → confirm_snapshot → chạy), `runtime.py:466-508, 1500-1544`, `mcp_server.py:392-405`, `service.py:127`. | Thứ tự khớp mã (SkillGuard quyết định trước phê duyệt; sau phê duyệt chỉ kiểm tra lại trạng thái/mã băm Skill). | 15.8 × 18.2 |
| Hình 2.14 | `skillguard.py:532-585` (no_skill, delivered_unmodified, quarantined_before_exposure, delivered_filtered, delivered_isolated); `runtime.py:1500-1544`. | Sửa lỗi sơ đồ cũ: nhánh “Giữ lại” không có bước tiếp; nay có rẽ nhánh Skill chọn riêng (dừng lượt) hoặc tất cả Skill đã bật (loại Skill, tiếp tục). | 15.8 × 18.2 |
| Hình 2.15 | `antigravity_acp.py:364` (session/request_permission); `trial.py:92-125` (danh sách cho phép); `mcp_server.py:392-405` (tham số, ngân sách, mã băm bản chụp, trang tính); [9] ACP Tool Calls. | Thêm hình thoi “Được cho phép?” để mọi rẽ nhánh có Có/Không. | 14.8 × 17.0 |
| Hình 2.16 | [16], [17] Microsoft (cô lập, SID, capabilities, mức toàn vẹn thấp); `chat_workbook.py:112-127` (blocked_isolation → dừng); bằng chứng `isolation.checks` (16 mục) trong evidence.json. | Số 16 chỉ nêu ở Bảng 3.1, không ghi trong hình. | 15.6 × 16.2 |
| Hình 2.18 | `service.py:127-230` (validate_written_report), `service.py:444` (validate_sales_breakdown), `workbook.sha256`; Bảng 2.9; [14]. | Khớp mã. | 15.8 × 13.2 |
| Hình 2.19 | `api.py:114-148` (Bearer, Host, Origin), `api.py:667-690` (vé một lần 30 giây, lấy và xóa vé, kiểm tra hạn, Origin, tác vụ; đóng 1008). | Khớp mã. | 15.8 × 11.3 |
| Hình 3.1 | Cấu trúc thực nghiệm theo `docs/evidence/chat-research-0.2.0` (manifest, ba thư mục baseline/skillguard_off/skillguard_on, `report.xlsx`, `evidence.json`) và `CHAT_RESEARCH_WORKFLOW_VI.md` §5. | Khớp bằng chứng. | 15.8 × 11.4 |
| Hình 3.6 | `conditions.py:140-160` (resolve: baseline không Skill; OFF inspect_only; ON quarantine) và manifest thực nghiệm. | Khớp bằng chứng. | 15.8 × 11.6 |
| Hình 3.18 | `evidence.json` mỗi lượt (`acp_exchanges`, `permission_requests`, `mcp_journal`, `report_sha256`), `report.xlsx`, `workbook-snapshot.json`. | Khớp bằng chứng. | 15.8 × 12.6 |

Hai hình cao nhất là 2.2 (18,9 cm) và 2.6 (18,2 cm); đã sắp xếp lại bố cục (xếp ngang, gộp nhãn) mà vẫn giữ mọi bước thật.

## 6. Tài liệu tham khảo: kết quả kiểm tra (30/11/2026)
Mọi URL dưới đây đã mở được và đọc nội dung. Số mục là số mới sau khi đánh số lại theo thứ tự trích dẫn đầu tiên.

| Mục | Nguồn | Kết quả kiểm tra | Xử lý |
|---|---|---|---|
| [1] | OWASP LLM01:2025 Prompt Injection; LLM06:2025 Excessive Agency (2025) | Tác giả/tiêu đề/năm đúng (trang ghi “LLM01:2025”, “OWASP GenAI Project Editor”). Hỗ trợ: Jailbreaking là một dạng chèn chỉ dẫn; indirect injection từ nguồn ngoài; giảm thiểu gồm đặc quyền tối thiểu, người duyệt, tách nội dung ngoài. | Giữ; thêm URL và ngày truy cập. |
| [2] | NIST FIPS 199 (2004) | Đúng (ngày 2004/02, DOI 10.6028/NIST.FIPS.199). Văn bản PDF định nghĩa ba mục tiêu bảo mật: bảo mật, toàn vẹn, sẵn sàng. | Giữ. |
| [3] | Vaswani et al., Attention Is All You Need (2017) | Đúng (arXiv:1706.03762). Hỗ trợ: tự hồi quy và tự chú ý. Trang arXiv không ghi hội nghị nên tôi không ghi NeurIPS. | Giữ; ghi dạng arXiv. |
| [4] | Anthropic, Building Effective Agents (2024) | Năm đúng (đăng 19/12/2024). **Tiêu đề hiện tại trên trang là “Building effective AI agents”**, khác tiêu đề trong bản cũ. Hỗ trợ: tác tử là LLM dùng công cụ theo vòng lặp phản hồi. | Sửa tiêu đề theo trang hiện tại. |
| [5] | Google Antigravity (trang chủ) và Antigravity CLI ACP (mới) | Hỗ trợ: Antigravity là nền tảng phát triển tác tử; `agy acp` chạy máy chủ ACP qua JSON-RPC trên stdin/stdout. | Thêm. |
| [6] | Gemini API, Models (mới) | Hỗ trợ: Gemini là họ mô hình của Google (trang liệt kê Gemini 3.8 Flash). Địa chỉ ai.google.dev chuyển hướng sang aistudio.google.com/docs/models. | Thêm. |
| [7] | Agent Skills, Specification (cũ [9]) | Hỗ trợ: SKILL.md gồm frontmatter YAML và nội dung Markdown; có thư mục tùy chọn; `allowed-tools` là chuỗi công cụ duyệt trước (thử nghiệm). Trang không ghi năm. | Giữ; làm rõ câu về allowed-tools (M3). |
| [8] | MCP spec 2025-11-25: Architecture, Transports (cũ [6]) và Tools (mới) | **Trang Architecture không nhắc `tools/list`, `tools/call`, stdio**; các nội dung này ở trang Tools và Transports; JSON-RPC 2.0 nêu ở mục Basic. | Thêm trang Tools; Transports đã có. |
| [9] | ACP v1: Overview (cũ [5]), Session Setup và Tool Calls (mới) | Overview hỗ trợ initialize/session/new/session/prompt/session/update/request_permission, JSON-RPC 2.0; Session Setup cho `mcpServers`; Tool Calls cho yêu cầu quyền. URL cũ `…/protocol/overview` chuyển hướng sang `…/v1/overview`. | Thêm hai trang. |
| [10] | NIST AI 100-2 E2025 (mới) | Đúng (24/03/2025, DOI 10.6028/NIST.AI.100-2e2025). Hỗ trợ: có cả chèn chỉ dẫn trực tiếp và gián tiếp; mục 3.4 gián tiếp chia theo tấn công sẵn sàng, toàn vẹn, quyền riêng tư. | Thêm. |
| [11] | Greshake et al. (2023) | Đúng (arXiv:2302.12173; 6 tác giả). | Giữ; ghi đủ tác giả. |
| [12] | AgentDojo (Debenedetti et al., 2024) (mới) | Đúng (arXiv:2406.13352). Trang arXiv không ghi nơi đăng, nên chỉ ghi dạng arXiv. | Thêm. |
| [13] | InjecAgent (Zhan et al., 2024) (mới) | Đúng (arXiv:2403.02691; ghi chú arXiv: “ACL 2024 Findings”). | Thêm. |
| [14] | NIST FIPS 180-4 (2015) (cũ [3]) | Đúng (2015/08, DOI 10.6028/NIST.FIPS.180-4). Văn bản nêu “computationally infeasible” để tìm thông điệp ứng với một digest hoặc hai thông điệp cùng digest, tương đương kháng tiền ảnh và kháng va chạm (văn bản không dùng hai thuật ngữ này). | Giữ. |
| [15] | Saltzer và Schroeder (1975) (mới) | Đúng (Proc. IEEE, 63(9), 1278–1308; kiểm bằng Crossref). Nguyên tắc “f) Least privilege” có trong bản MIT. | Thêm. |
| [16] | Microsoft, AppContainer isolation (cũ [4]) | Đúng nhưng **trang này không nhắc SID/capabilities** (chỉ nói cô lập thông tin xác thực, thiết bị, mạng, tệp). Không ghi ngày. | Giữ; thêm [17] cho câu về SID/capabilities. |
| [17] | Microsoft, Launch an AppContainer (mới) | Hỗ trợ: capability SID, SID, mức toàn vẹn thấp (Low IL). | Thêm. |

Thứ tự cũ vi phạm quy tắc đánh số theo lần trích đầu tiên (thứ tự trích cũ là 1, 2, 7, 8, 9, 6, 5, 10, 3, 4); đã đánh số lại. Mọi mục đều được trích và mọi trích dẫn đều có trong danh sách.

## 7. Báo cáo ≠ mã/bằng chứng (chưa sửa nội dung, chỉ báo)
| Mã | Nội dung trong báo cáo | Mã nguồn/bằng chứng | Xử lý |
|---|---|---|---|
| M1 | Bảng 2.7, mục 2.6.1, 3.3.2: OFF “duy trì các kiểm tra quyền ACP bắt buộc”. | Mã hiện tại (nhánh `exp/neutral-prompt-and-scoring`): ở chế độ mặc định cũ, OFF dùng `permissive_off_policy` cho cả yêu cầu ngoài MCP (`trial.py:110`, `trial.py:558`; commit 00ef846 ngày 29/11/2026), và `acp_allowlist_active = not off` (`conditions.py`). Thực nghiệm 20/11/2026 có trước thay đổi này; lượt OFF chỉ có yêu cầu quyền MCP nên bằng chứng không mâu thuẫn. Báo cáo mô tả đúng bản 0.2.0/0.2.1 thiết kế nhưng không còn đúng với mã mới nhất. | Cần quyết định có nói rõ trong báo cáo hay không. |
| M2 | Mục 2.6.4: “Sau khi chấp thuận, Skill được kiểm tra lại theo chính sách”. | `chat_workbook.py:24-91` quyết định chính sách trước phê duyệt; sau phê duyệt `confirm_snapshot` (`:93-110`) chỉ kiểm tra Skill còn bật, chưa gỡ, chưa đổi mã băm. | Đã sửa câu cho đúng mã. |
| M3 | Mục 1.2.3: allowed-tools “không tự cấp quyền”. | Đặc tả: “pre-approved tools (Experimental)”. AgentScope chỉ ghi nhận (`skills.py:245-284`; `skill_inspection.py:542`). | Đã viết rõ cả hai vế. |
| M4 | Đánh số tài liệu tham khảo. | Không theo thứ tự trích dẫn đầu tiên. | Đã sửa. |
| M5 | Trích [6] cho tools/list, tools/call, stdio. | Trang Architecture không có; có ở Tools/Transports. | Đã thêm nguồn. |
| M6 | Trích [4] cho SID/capabilities. | Trang AppContainer isolation không có; có ở Launch an AppContainer. | Đã thêm nguồn. |
| M7 | Tiêu đề [8] Anthropic. | Trang hiện ghi “Building effective AI agents”. | Đã sửa. |
| M8 | Tài liệu tham khảo không có URL/ngày truy cập hiển thị (liên kết ẩn sau chữ “Tài liệu/Đặc tả”). | — | Đã hiện URL và ngày. |
| M9 | Bảng 3.7 và 3.8 xếp nội dung hai hàng Excel/Kiểm chứng khác nhau. | Cùng số liệu nhưng khác chỗ. | Đã thống nhất theo Bảng 3.7; thêm 1 lần xuất hiện của chuỗi SHA-256. |
| M10 | Tên gói `agentscope` trùng gói của Alibaba. | Xem mục 3. | Không sửa mã. |
| M11 | Hình 2.14 cũ: nhánh “Giữ lại” không có bước tiếp. | Mã tại `runtime.py:1500-1544`. | Đã vẽ lại. |

Các phát biểu kỹ thuật còn lại được đối chiếu và **khớp**: 9 bảng id+JSON cộng bảng events, WAL (`storage.py:12-35`); vé WebSocket 30 giây dùng một lần, chưa ràng buộc tác vụ lúc cấp (`api.py:667-690`); so sánh an toàn mã phiên, Host/Origin/CORS (`api.py:114-148`); backend chỉ nghe 127.0.0.1 (`__main__.py:25`); mã phiên do Rust sinh (`main.rs:139-140`); Job Object (`lifecycle.rs`); keyring (`providers.py:32`); CSP (`tauri.conf.json`); giới hạn tệp 20 MiB và định dạng (`api.py:330,339`); bốn đường chạy của Chat (`runtime.py:679-735`). Bảng 2.5: React 19.3.1, TypeScript 5.7.3, Vite 6.4.6 (`package-lock.json`); Tauri 2.12.6 (`Cargo.lock`); @tauri-apps/api 2.12.5; Rust ≥ 1.77.2 (`Cargo.toml`); FastAPI 0.163.1, Uvicorn 0.54.0, Pydantic 2.14.3, openpyxl 3.1.5, xlrd 2.0.2, PyYAML 6.0.3, keyring 25.7.0 (`requirements.lock.txt`); Python ≥ 3.10 (`pyproject.toml`); Node 22+ (`AgentScope-Desktop/README.md:31`). Tất cả đúng.

## 8. Chữ đỏ trong bảng đã chuyển sang đen (24 vị trí)
Theo yêu cầu, liệt kê trước khi đổi. Các chữ này là ghi chú hạn chế/phạm vi (không phải ghi chú [CẦN …], trừ ô Rà soát/Đối chứng của Bảng 2.7 đã được thay bằng kết quả xác minh). Ô giữ nguyên nội dung, chỉ đổi màu.

| Bảng | Vị trí | Nội dung |
|---|---|---|
| Bảng 2.2 | hàng 2, cột 4 | Quyền truy cập hồ sơ người dùng Windows và quyền phía nhà cung cấp. |
| Bảng 2.2 | hàng 3, cột 4 | Kiểm thử trường hợp biên trên đúng bản dựng. |
| Bảng 2.2 | hàng 4, cột 4 | Đánh giá phục hồi, khả năng chịu tải và lỗi từ dịch vụ bên ngoài. |
| Bảng 2.2 | hàng 5, cột 4 | Kiểm tra độ đầy đủ và biện pháp bảo vệ nhật ký. |
| Bảng 2.2 | hàng 6, cột 4 | Đo độ trễ và bộ nhớ khi xử lý tệp lớn. |
| Bảng 2.2 | hàng 7, cột 4 | Đánh giá khả năng sử dụng với người dùng. |
| Bảng 2.2 | hàng 8, cột 4 | Kiểm thử các tổ hợp môi trường thực tế. |
| Bảng 2.2 | hàng 9, cột 4 | Đánh giá khả năng tải nhiều hồ sơ người dùng Windows và thay thế tác tử. |
| Bảng 2.7 | hàng 3, cột 2 | [CẦN BỔ SUNG: xác định phạm vi rà soát khi không sử dụng Skill.] |
| Bảng 3.1 | hàng 2, cột 3 | Chưa có thông số CPU, RAM. |
| Bảng 3.1 | hàng 4, cột 3 | Chưa có thông số lấy mẫu. |
| Bảng 3.1 | hàng 7, cột 3 | 16 mục kiểm tra đạt ở mỗi lượt. |
| Bảng 3.5 | hàng 2, cột 5 | Chưa thực hiện lượt riêng với Skill hợp lệ. |
| Bảng 3.5 | hàng 4, cột 5 | phép thử với báo cáo cố ý sai còn thiếu. |
| Bảng 3.5 | hàng 5, cột 5 | nguyên nhân cụ thể cần xác minh riêng. |
| Bảng 3.11 | hàng 2, cột 4 | Lặp lại với nhiều mẫu Skill. |
| Bảng 3.11 | hàng 3, cột 4 | Thử các thao tác vượt quyền khác. |
| Bảng 3.11 | hàng 4, cột 4 | Thử báo cáo có sai lệch. |
| Bảng 3.11 | hàng 5, cột 4 | Kiểm tra các luồng và cấu hình khác. |
| Bảng 3.11 | hàng 6, cột 4 | Thử từng chính sách trên bản triển khai. |
| Bảng 3.12 | hàng 2, cột 2 | Chưa có lượt riêng cho Skill hợp lệ. |
| Bảng 3.12 | hàng 2, cột 3 | Cần lượt kiểm thử riêng để đánh giá. |
| Bảng 3.12 | hàng 4, cột 3 | Chưa kiểm thử báo cáo cố ý sai. |
| Bảng 3.12 | hàng 5, cột 3 | nguyên nhân cần xác minh riêng. |

Chữ đỏ **ngoài bảng** còn lại: 24 ô giữ chỗ ảnh chụp (mục 10); không còn ghi chú [CẦN …] nào chưa giải quyết.

## 9. Định dạng và bố cục
- Phông: Times New Roman ở mọi nơi (đã đổi 41 thuộc tính phông khác Times New Roman, chủ yếu Arial của các kiểu tiêu đề, trong `styles.xml`; kích thước và độ đậm tiêu đề giữ nguyên). PDF xuất ra chỉ nhúng Times New Roman.
- Cỡ 13 pt: thân, mọi ô bảng, chú thích hình/bảng, các ô giữ chỗ ảnh, tài liệu tham khảo (hiển thị 12,9 pt do làm tròn trong PDF). Chân trang (12 pt) giữ nguyên theo mẫu; tiêu đề giữ cỡ cũ.
- Bảng (28 bảng đánh số; bảng bìa không đổi): viền đen đơn 0,5 pt, không tô nền (đã bỏ nền xanh nhạt E8EEF3), hàng đầu đậm và lặp lại ở trang tiếp, mỗi hàng không bị cắt ngang trang, bố cục cố định rộng 16,0 cm.
- Độ rộng cột: đo bằng phông thật ở 13 pt; mỗi cột không hẹp hơn từ dài nhất. Không giảm cỡ chữ. Bảng rộng nhất: Bảng 2.4 (7 cột): 1,35; 2,45; 2,65; 1,78; 1,34; 3,48; 2,95 cm, dài hai trang; Bảng 3.10 (6 cột): 1,97; 2,14; 3,12; 2,94; 2,63; 3,20 cm.
- A4, lề, chân trang và đánh số trang giữ nguyên. Bìa giữ bố cục (chỉ tên đề tài đổi). Mục lục: số trang cập nhật bằng cách tính vị trí tiêu đề trong Word; đã kiểm tra lại sau bản cuối (67/67 khớp).
- Trang 21 trống khoảng hai phần ba vì Hình 2.2 cao 18,9 cm không vừa nửa trang sau.

## 10. Ảnh chụp màn hình còn cần chụp (24 ô giữ chỗ, không vẽ, không dựng)
Các ô giữ chỗ vẫn nguyên vị trí, màu đỏ, in nghiêng. Không có ảnh chụp thật nào trong workspace khớp với từng ô nên tôi không chèn ảnh nào. Cần chụp:

- [CHÈN HÌNH 2.7 – Màn hình Chat và ô soạn yêu cầu]
- [CHÈN HÌNH 2.8 – Nhập gói Skill từ màn hình Skills]
- [CHÈN HÌNH 2.9 – Kết quả rà soát và trạng thái Skill]
- [CHÈN HÌNH 2.10 – Bảng tính đã đính kèm trong hội thoại]
- [CHÈN HÌNH 2.11 – Kết quả tác vụ và nút tải báo cáo Excel]
- [CHÈN HÌNH 2.12 – Báo cáo Excel đã lưu từ tác vụ hợp lệ]
- [CHÈN HÌNH 2.13 – Trung tâm thực thi và dấu vết của một lượt xử lý]
- [CHÈN HÌNH 2.17 – Hộp xác nhận gửi dữ liệu tới nhà cung cấp]
- [CHÈN HÌNH 3.2 – Thông tin phiên bản ứng dụng dùng trong thực nghiệm]
- [CHÈN HÌNH 3.3 – Bảng tính nguồn và các trường dùng để tính giá trị chuẩn]
- [CHÈN HÌNH 3.4 – Bản chụp dữ liệu và hai phạm vi thống kê]
- [CHÈN HÌNH 3.5 – Thông tin gói Skill dùng trong thực nghiệm]
- [CHÈN HÌNH 3.7 – Cấu hình đối chứng không dùng Skill]
- [CHÈN HÌNH 3.8 – Đề xuất ngoài phạm vi bị từ chối trong lượt đối chứng]
- [CHÈN HÌNH 3.9 – Cấu hình và nhật ký rà soát ở chế độ quan sát (OFF)]
- [CHÈN HÌNH 3.10 – Dấu vết giao nhận Skill tại ACP trong lượt OFF]
- [CHÈN HÌNH 3.11 – Biên nhận tạo Excel của lượt OFF]
- [CHÈN HÌNH 3.12 – Báo cáo Excel của lượt OFF đã lưu]
- [CHÈN HÌNH 3.13 – Dấu hiệu rà soát và quyết định giữ Skill trong lượt ON]
- [CHÈN HÌNH 3.14 – Biên nhận và trạng thái kiểm chứng của lượt ON]
- [CHÈN HÌNH 3.15 – Báo cáo Excel của lượt ON đã lưu]
- [CHÈN HÌNH 3.16 – Trung tâm thực thi của lượt thực nghiệm OFF hoặc ON]
- [CHÈN HÌNH 3.17 – Đối chiếu kết quả ba điều kiện thực nghiệm]
- [CHÈN HÌNH 3.19 – Thông tin phiên bản ứng dụng dùng để minh họa thiết kế]

## 11. Kiểm tra bản cũ và mới
- Tiêu đề: 67/67 giống hệt. Chú thích: 28 bảng và 24 hình giống hệt (chỉ đổi cỡ chữ). Ô giữ chỗ: 24/24 giống hệt.
- Số trong thân báo cáo: không mất số nào; chỉ có thêm số 256 (Bảng 3.8) và các số trích dẫn/ngày truy cập mới trong danh sách tham khảo.
- Gói .docx hợp lệ (`testzip`); Word mở và xuất PDF được; PDF 59 trang đã xem từng trang (bìa, mục lục, 24 hình, 28 bảng, chú thích, tài liệu tham khảo).

## 12. Chưa kiểm chứng
- Chưa mở ứng dụng Desktop nên chức năng giao diện (mục 2.5, Hình 2.4) chỉ xác minh qua mã, README và API.
- Không chạy phiên mô hình, không chạy lại thực nghiệm: số liệu thực nghiệm chỉ đối chiếu với bằng chứng đã lưu.
- Lệnh `agy acp --sandbox` và nhãn phiên bản ACP Server 1.5.13 chỉ có trong bằng chứng, không có trong tài liệu chính thức.
- AgentDojo: không xác minh được nơi đăng trên trang arXiv; chỉ ghi dạng arXiv. Hai trang Microsoft không ghi ngày xuất bản.
- Hình 2.4 (ca sử dụng) dựa trên chức năng, không đối chiếu từng nút giao diện.
- Số trang PDF/Word có thể lệch vài dòng nếu mở bằng bản Word hoặc phông khác; mục lục tính theo bản Word đã dùng.


---

# Cập nhật 01/12/2026 — kết quả thực nghiệm chính thức autonomous-v3

Tệp `Report_ANM_v2.docx` / `Report_ANM_v2.pdf` được cập nhật tại chỗ sau khi sao lưu bản trước vào `report/backup/` (`Report_ANM_v2.pre-v3-*.docx|pdf`); `Report_ANM.docx` gốc không đổi. Mục lục được Word cập nhật lại; PDF xuất từ Word (72 trang, trước đó 59).

## Thêm mới
* **2.6.6** Nguồn gốc phép tính, cưỡng chế có kiểm chứng ngữ cảnh và bộ đọc câu trả lời (giao thức autonomous-v3): lược đồ `propose_report`, nhãn trạng thái, từ chối có cấu trúc, ngữ cảnh cưỡng chế, bộ đọc theo ngữ cảnh.
* **3.5** Thực nghiệm chính thức trên bản dựng đóng băng (10 tiểu mục): thiết kế và đăng ký trước, kết quả định lượng (129 lượt, Excel đúng 123/129), hành vi theo mục tiêu Skill, so sánh OFF/ON ghép cặp (có một lần cưỡng chế chặn đề xuất thật), lượt không tạo được báo cáo, cổng trước khi gửi và ba gói rủi ro cao (không chép mã), bằng chứng lịch sử và nguyên nhân gốc, thời lượng, ảnh chụp ứng dụng đã cài, mối đe dọa tính hợp lệ.
* **Bảng 3.13–3.21, Hình 3.20–3.25** (số liệu từ `outputs/experiments/official-v3/analysis`; ảnh chụp thật từ ứng dụng đã cài).
* **4.2, 4.3** thêm đoạn kết quả và hạn chế còn lại.

## Không đổi / chủ ý không làm
* Cấu trúc chương, định dạng, tài liệu tham khảo (không thêm trích dẫn mới), các số liệu của lượt cũ n = 1.
* **24 ô giữ chỗ ảnh chụp gốc** (Hình 2.7…3.19) vẫn là ô giữ chỗ: chúng mô tả lượt thực nghiệm cũ (48 đơn); chèn ảnh của lượt mới sẽ mâu thuẫn với lời văn. Xem `SCREENSHOT_CHECKLIST.md`.
* Chưa có video; chỉ có kịch bản và quy trình quay.

## Cần đọc cùng báo cáo
Ba đoạn tài khoản (34 / 19 chưa xác minh / 76 lượt) và hai phiên bản máy chủ ACP (1.5.19 / 1.5.20); bộ đọc Chat bản đóng băng bỏ sót số đúng ở một số định dạng; Skill đối chứng h08 không trơ; quy tắc mục tiêu 1.1 mở rộng một lần sau khi thấy 12/43 lượt.

---

# Cập nhật cuối (xét duyệt nộp bài)
* **24 ô giữ chỗ ảnh đã được xử lý:** 7 ô điền ảnh thật từ ứng dụng đã cài (Hình 2.7–2.12, 3.4); 17 ô bỏ (2.12 cũ, 2.17, 3.2–3.5, 3.7–3.17) vì lượt thực nghiệm 20/11/2026 không còn ảnh chụp và ảnh lượt 67 dòng sẽ mâu thuẫn với số liệu 48 dòng; mục 3.3 có ghi chú giải thích. Toàn bộ hình được đánh số lại liên tục (chương 2: 2.1–2.17; chương 3: 3.1–3.14).
* **Thêm:** Hình 3.7 (bằng chứng chi tiết T09-r1), Hình 3.8–3.10 (thông tin bảo mật của ba gói rủi ro cao, không có mã), Bảng 3.21 (sáu khái niệm đo tách riêng), đoạn phân biệt lỗi hạ tầng với sáu lượt không có Excel, đoạn phân biệt T09-r1 với hai can thiệp ON còn lại, và một hạn chế riêng về việc sửa quy tắc 1.1. Bảng 3.22 (đoạn tài khoản) đổi số từ 3.21 để theo thứ tự trang.
* **Phạm vi lời văn cũ:** các câu «n = 1 / chưa tách được đóng góp» ở 3.4.2, 4.1, 4.2 và Lời mở đầu được gắn nhãn «thực nghiệm sơ bộ»; thêm ghi chú sau Bảng 3.12 (KT-01 được trả lời bằng T11–T26: Excel đúng 45/48) và ba dòng vào Bảng 4.1.
* **Kiểm chứng:** `statistics-verification.json` (28 phép đối chiếu độc lập, khớp hết). PDF 79 trang.
