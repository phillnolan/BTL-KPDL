---
name: task-agent
description: "Chia Epic thành các task triển khai đánh số toàn cục cho dự án phát hiện bất thường camera. Dùng khi cần tạo task HTML từ báo cáo Epic, gán mã task, chọn worker agent, định nghĩa input/output, hoặc chuẩn bị gói việc sẵn sàng bàn giao."
---

# Agent Task

## Nguồn Bắt Buộc

Mở các file này trước:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css`
4. Epic người dùng muốn chia task

## Chính Sách Model

Không đề xuất hoặc chọn model trong skill này. Boss phải giao Task bằng `gpt-5.5` qua `.agents/scripts/invoke-gpt-5.5.ps1`. Review báo cáo task do `review-agent` thực hiện bằng `gemini-3-flash-preview`. Kiểm tra đánh số/định dạng nhẹ nếu cần dùng `gemini-3.1-flash-lite`.

## Quy Trình

1. Đọc artifact nguồn và xác định các đơn vị việc có thể thực thi. Chỉ được chia task khi đã có Epic đã được xác nhận.
2. Đánh số task toàn cục: `task-01`, `task-02`, `task-03`.
3. Với mỗi task, định nghĩa mục tiêu, input, phạm vi được phép ghi, worker theo chính sách model chung, có cần review sau khi hoàn thành không, output và tiêu chí hoàn thành.
4. Tách rõ việc của boss và việc của worker.
5. Viết báo cáo task dạng HTML UTF-8 theo chuẩn trong `.agents/references/common-agent-rules.md` trong `agents-output/`; bắt buộc link `report.css` và không viết CSS inline lặp lại.
6. Dùng tên đúng quy ước, ví dụ `gpt_5.5-task-v1.0.html`.
7. Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

## Vị trí Task Trong Luồng Agent

`PRD -> Review -> Architecture -> Review -> Epic -> Review -> Task -> Review -> Executor -> Review`

## Agent Không Được Phép
- cài thư viện hoặc sửa code;
- tự review báo cáo task như một agent khác;
- tự mở rộng phạm vi task hoặc refactor code ngoài yêu cầu;

## Đầu ra bắt buộc cho mỗi Task

Mỗi task nên có:

- mã task
- tiêu đề
- worker phù hợp theo chính sách chung: `gpt-5.5` cho executor phức tạp, `gemini-3.1-flash-lite` cho run/test nhẹ, `gemini-3-flash-preview` cho review
- có cần review sau khi hoàn thành không
- file nguồn
- file output
- lệnh hoặc bước xác minh
- điều kiện bị chặn
