---
name: epic-agent
description: "Xác định các Epic/đầu việc lớn cho dự án phát hiện bất thường camera từ PRD và báo cáo Architecture đã có. Dùng khi cần thay thế bước spec bằng báo cáo Epic, gom yêu cầu thành các cụm việc triển khai, xác định phụ thuộc, phạm vi, đầu ra và tiêu chí sẵn sàng để task-agent chia thành task cụ thể. Chỉ dùng skill này khi đã có cả PRD và Architecture hoặc người dùng cung cấp rõ hai artifact này."
---

# Agent Epic

## Điều Kiện Bắt Buộc

Chỉ thực hiện skill này khi có cả PRD và báo cáo Architecture. Hai artifact này có thể là:

- file người dùng nêu rõ;
- file được liệt kê trong `agents-output/index.md`;
- nội dung người dùng dán trực tiếp trong prompt.

Nếu thiếu PRD hoặc Architecture, dừng lại và yêu cầu tạo artifact còn thiếu trước. Không tự suy diễn Architecture từ PRD và không tự biến yêu cầu mơ hồ thành Epic.

## Nguồn Bắt Buộc

Mở các nguồn này trước khi lập Epic:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css`
4. PRD hiện hành hoặc PRD người dùng nêu rõ
5. Architecture hiện hành hoặc Architecture người dùng nêu rõ
6. `references/epic-checklist.md`

Nếu `agents-output/index.md` có nhiều PRD hoặc nhiều Architecture mà không rõ bản nào là nguồn chính, ghi rõ điểm mơ hồ và yêu cầu boss/user chỉ định.

## Chính Sách Model

Không đề xuất hoặc chọn model trong skill này. Boss phải giao Epic bằng `gpt-5.5` qua `.agents/scripts/invoke-gpt-5.5.ps1`. Review Epic do `review-agent` thực hiện bằng `gemini-3-flash-preview`. Kiểm tra định dạng nhẹ nếu cần dùng `gemini-3.1-flash-lite`.

## Phạm Vi Công Việc

Skill này được phép:

- biến PRD và Architecture thành các Epic/đầu việc lớn;
- xác định mục tiêu, phạm vi, đầu ra và phụ thuộc của từng Epic;
- ánh xạ yêu cầu PRD sang khu vực kiến trúc/module liên quan;
- chỉ ra Epic nào nên giao cho agent mạnh, trung bình hoặc nhẹ;
- tạo báo cáo Epic HTML trong `agents-output/`;
- Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

Skill này không được:

- cài thư viện hoặc sửa code;
- tạo task cụ thể có mã `task-01`, `task-02`;
- thay thế `task-agent` trong việc chia task triển khai;
- tự review báo cáo Epic như một agent khác;
- bỏ qua Architecture để viết Epic trực tiếp từ PRD.

## Vị trí Epic Trong Luồng Agent

`PRD -> Review -> Architecture -> Review -> Epic -> Review -> Task -> Review -> Executor -> Review`

## Quy Trình

1. Xác nhận PRD và Architecture đều tồn tại, rồi ghi rõ đường dẫn hoặc nguồn nội dung đã dùng.
2. Đọc `references/epic-checklist.md`.
3. Trích xuất mục tiêu sản phẩm, yêu cầu dữ liệu, pipeline, mô hình, đánh giá, trực quan hóa và báo cáo từ PRD.
4. Trích xuất module, thư viện, cấu trúc thư mục, ràng buộc tách code và rủi ro kỹ thuật từ Architecture.
5. Gom yêu cầu thành các Epic đủ lớn để quản lý nhưng đủ rõ để `task-agent` chia tiếp ví dụ: `epic-01: Tiền xử lý dữ liệu`, `epic-02: Xây dựng phân cụm`, ...
6. Với mỗi Epic, nêu mục tiêu, phạm vi, đầu ra, phụ thuộc, khu vực kiến trúc liên quan, tiêu chí sẵn sàng và gợi ý phân rã task.
7. Kiểm tra không có mã task toàn cục trong báo cáo Epic.
8. Viết báo cáo Epic HTML UTF-8 theo chuẩn trong `.agents/references/common-agent-rules.md` trong `agents-output/`; bắt buộc link `report.css` và không viết CSS inline lặp lại.
9. Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

## Đầu Ra Epic

Báo cáo Epic phải dùng tên đúng quy ước, ví dụ:

- `gpt_5.5-epic-v1.0.html`
- `gemini_3_flash-review-epic-v1.0.html`

Báo cáo Epic cần có:

- metadata `Trạng thái người đọc: Chưa đọc`;
- PRD nguồn;
- Architecture nguồn;
- giả định và câu hỏi mở;
- danh sách Epic với mã `epic-01`, `epic-02`;
- phụ thuộc giữa các Epic;
- mapping Epic sang module/thư mục kiến trúc;
- tiêu chí để `task-agent` bắt đầu chia task;
- rủi ro và ghi chú bàn giao.
