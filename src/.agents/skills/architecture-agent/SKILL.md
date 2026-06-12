---
name: architecture-agent
description: "Đề xuất kiến trúc kỹ thuật sau khi đã có PRD cho dự án phát hiện bất thường camera. Dùng khi cần chọn thư viện cần cài, thiết kế cấu trúc hệ thống, tổ chức thư mục/file, chia module mã nguồn, tách pipeline để tránh dồn toàn bộ logic vào một file, hoặc chuẩn bị kiến trúc trước bước spec/task/executor. Chỉ dùng skill này khi đã có PRD hoặc người dùng cung cấp PRD rõ ràng."
---

# Agent Architecture

## Điều Kiện Bắt Buộc

Chỉ thực hiện skill này khi có PRD. PRD có thể là:

- file PRD người dùng nêu rõ;
- file PRD trong `agents-output/index.md`;
- nội dung PRD người dùng dán trực tiếp trong prompt.

Nếu chưa có PRD, dừng lại và yêu cầu tạo PRD trước. Không tự suy diễn kiến trúc từ yêu cầu mơ hồ khi thiếu PRD.

## Nguồn Bắt Buộc

Mở các nguồn này trước khi đề xuất kiến trúc:

1. `README.md`
2. `agents-output/index.md`
3. `.agents/references/common-agent-rules.md`
4. `agents-output/report.css`
5. PRD hiện hành hoặc PRD người dùng nêu rõ
6. `references/architecture-checklist.md`

Nếu PRD trong index không rõ, ghi giả định và yêu cầu boss/user chỉ định PRD đúng.

## Chính Sách Model

Không đề xuất hoặc chọn model trong skill này. Boss phải giao Architecture bằng `gpt-5.5` qua `.agents/scripts/invoke-gpt-5.5.ps1`. Review Architecture do `review-agent` thực hiện bằng `gemini-3-flash-preview`. Kiểm kê/test nhẹ nếu cần dùng `gemini-3.1-flash-lite` qua script wrapper riêng.

## Phạm Vi Công Việc

Skill này được phép:

- đề xuất thư viện cần cài và lý do chọn;
- đề xuất kiến trúc hệ thống/pipeline;
- đề xuất cấu trúc thư mục và tên module;
- đề xuất cách chia mã nguồn theo trách nhiệm;
- chỉ ra phần nào nên tách khỏi file lớn;
- xác định ranh giới giữa data, model, evaluation, visualization, report và orchestration;
- viết báo cáo kiến trúc HTML trong `agents-output/`.

Skill này không được:

- tự cài thư viện;
- tự triển khai mã nguồn thay `executor-agent`;
- tự đổi pipeline khi chưa có epic/task;
- gộp logic vào một file script lớn.

## Quy Trình

1. Xác nhận PRD tồn tại và nêu đường dẫn/nội dung PRD đã dùng.
2. Đọc checklist kiến trúc trong `references/architecture-checklist.md`.
3. Trích xuất yêu cầu kỹ thuật từ PRD: dữ liệu, pipeline, đầu ra, đánh giá, giao diện script, báo cáo.
4. Đề xuất thư viện theo nhóm: xử lý dữ liệu/video, học máy, luật kết hợp, đánh giá, trực quan hóa, báo cáo, kiểm thử.
5. Đề xuất cấu trúc thư mục và module theo trách nhiệm.
6. Chỉ rõ file/module nào không được chứa toàn bộ logic.
7. Nêu rủi ro, giả định và câu hỏi còn mở.
8. Tạo báo cáo HTML UTF-8 theo chuẩn trong `.agents/references/common-agent-rules.md` vào `agents-output/`; bắt buộc link `report.css` và không viết CSS inline lặp lại.
9. Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

## Vị trí Architecture Trong Luồng Agent

`PRD -> Review -> Architecture -> Review -> Epic -> Review -> Task -> Review -> Executor -> Review`

## Đầu Ra Kiến Trúc

Báo cáo kiến trúc phải dùng tên đúng quy ước, ví dụ:

- `gpt_5.5-architecture-v1.0.html`

Báo cáo kiến trúc cần có:

- PRD nguồn;
- thư viện đề xuất;
- kiến trúc hệ thống;
- cấu trúc thư mục;
- danh sách module và trách nhiệm;
- quy tắc chống file đơn khối;
- kế hoạch chuyển sang spec/task;
- rủi ro và giả định.
