# Lượt Bàn Giao: Test task-12

**Model:** Codex local execution theo chỉ đạo người dùng; không gọi worker model khác.
**Vai trò:** executor-agent/test runner
**Output bắt buộc:** `agents-output/gemini_3.1_flash_lite-test-task-12-v1.0.html`

## Nhiệm vụ
Thực thi `task-12: Smoke/integration/regression kiểm tra toàn luồng`.

Mục tiêu: chạy kiểm tra nhẹ sau khi các task chính hoàn tất để xác nhận baseline, no_validation_mode, calibration mode và improved pipeline có thể chạy theo hợp đồng PRD.

## Phạm vi được phép ghi
- Chỉ tạo report kiểm tra trong `agents-output/`
- Cập nhật `agents-output/index.md`
- Không sửa code trừ khi phát hiện lỗi thật cần task sửa riêng

## Tiêu chí xác minh
- Chạy test suite có sẵn.
- Chạy compile/import check.
- Smoke train/test/evaluate nếu có fixture nhỏ hoặc dữ liệu/config phù hợp.
- Kiểm tra baseline/improved/no_validation_mode không cần sửa code thủ công giữa lượt.
- Kiểm tra comparison baseline/improved sinh guardrail và FP/FN analysis.
- Ghi rõ phần không chạy được hoặc không nên chạy nếu dữ liệu thật quá nặng.

## Nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`, vùng `task-12`
- Executor/review report từ `task-01` đến `task-11`
- README, test suite hiện có, config mẫu

## Ghi chú điều phối
Sau test report, boss phải gửi review-agent bằng `gemini-3-flash-preview` qua `.agents/scripts/invoke-gemini-3-flash-preview.ps1`. Nếu review chỉ có finding thấp/trung bình, boss tự quyết định sửa hoặc ghi nhận rủi ro; chỉ dừng hỏi người dùng nếu có vấn đề cực kỳ khó/không thể tự quyết.
