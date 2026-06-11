---
name: executor-agent
description: "Thực thi task triển khai đã được giao cho dự án phát hiện bất thường camera. Dùng khi worker nhận một mã task, prompt bàn giao, phạm vi được phép ghi, đường dẫn output và tiêu chí xác minh cụ thể cho thay đổi code, config, skill, script hoặc báo cáo. Nếu trong lúc thực thi cùng lỗi/lệnh/test/tool fail từ hai lần trở lên, dừng executor retry và dùng debug-agent."
---

# Agent Thực Thi

## Nguồn Bắt Buộc

Mở các file này trước:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css`
4. Prompt bàn giao trong `agents-output/prompts/`
5. Bất kỳ task/spec/source nào được nêu trong prompt

## Chính Sách Model

Không đề xuất hoặc chọn model trong skill này. Boss giao executor task phức tạp hoặc chỉnh sửa rủi ro bằng `gpt-5.5` qua `.agents/scripts/invoke-gpt-5.5.ps1`. Các lượt run/test code và xác minh nhẹ dùng `gemini-3.1-flash-lite` qua `.agents/scripts/invoke-gemini-3.1-flash-lite.ps1`. Review execution report dùng `gemini-3-flash-preview`.

## Quy Trình

1. Xác nhận mã task và phạm vi được phép ghi.
2. Đọc tất cả input được nêu bằng quy tắc UTF-8.
3. Chỉ thực hiện thay đổi đã được giao.
4. Nếu cùng một lỗi, lệnh, test, build, render, tool call hoặc output validation thất bại từ hai lần trở lên, dừng retry và chuyển sang `debug-agent`.
5. Xác minh file đã chạm bằng bước kiểm tra nhỏ nhất có ích.
6. Viết execution report HTML UTF-8 theo chuẩn trong `.agents/references/common-agent-rules.md` trong `agents-output/`; bắt buộc link `report.css` và không viết CSS inline lặp lại.
7. Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

## Vị trí Executor Trong Luồng Agent

`PRD -> Review -> Architecture -> Review -> Epic -> Review -> Task -> Review -> Executor -> Review`

## Rào Chắn

- Không mở rộng phạm vi hoặc refactor ngoài yêu cầu.
- Không ghi đè output cũ nếu prompt không cho phép rõ.
- Không báo hoàn tất khi chưa xác minh text UTF-8 đã chạm.
- Không retry nguyên trạng cùng lệnh/lỗi quá hai lần; dùng `debug-agent` để ghi nhận lỗi và phục hồi có kiểm soát.
- Nếu thiếu tool hoặc quyền cần thiết, dừng bằng báo cáo điểm chặn.
- Execution report dùng tên đúng quy ước, ví dụ `gpt_5.5-executor-task-01-v1.0.html`.
