# Lượt Bàn Giao: Executor task-11

**Model:** Codex local execution theo chỉ đạo người dùng; không gọi gpt-5.5 do wrapper đang lỗi.
**Vai trò:** executor-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-executor-task-11-v1.0.html`

## Nhiệm vụ
Thực thi `task-11: FP/FN analysis theo video/frame/cell/component/rule`.

Mục tiêu: tạo phân tích lỗi chi tiết, đặc biệt kích hoạt FP analysis khi Precision giảm tương đối từ 5% đến 15% và đánh dấu không đạt nếu giảm hơn 15%.

## Phạm vi được phép ghi
- `kpdl_anomaly/evaluation.py`
- Test evaluation/analysis tương ứng
- Artifact executor trong `agents-output/` và cập nhật `agents-output/index.md`

## Tiêu chí xác minh
- Test trường hợp Precision giảm dưới 5%, từ 5% đến 15%, và trên 15%.
- Kiểm tra False Positive mới theo video/frame/cell/component/rule.
- Kiểm tra trạng thái pass/warning/fail và trade-off F1/Average Precision.
- Xuất output phân tích dạng JSON, CSV bảng phẳng và Markdown summary.
- Chạy unit test liên quan, py_compile, full test suite và `git diff --check`.

## Nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`, vùng `task-11`
- `agents-output/gpt_5.5-prd-v1.1.html`, FR7/AC9
- `agents-output/gemini_3_flash-executor-task-09-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-10-v1.0.html`
- `kpdl_anomaly/evaluation.py`
- `kpdl_anomaly/evaluate_cli.py`
- `kpdl_anomaly/explanations.py`

## Ghi chú điều phối
Sau executor report, boss phải gửi review-agent bằng `gemini-3-flash-preview` qua `.agents/scripts/invoke-gemini-3-flash-preview.ps1`. Nếu review chỉ có finding thấp/trung bình, boss tự quyết định sửa hoặc ghi nhận rủi ro; chỉ dừng hỏi người dùng nếu có vấn đề cực kỳ khó/không thể tự quyết.
