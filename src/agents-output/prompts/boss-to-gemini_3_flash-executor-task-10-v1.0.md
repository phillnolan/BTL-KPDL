# Lượt Bàn Giao: Executor task-10

**Model:** Codex local execution theo chỉ đạo người dùng; không gọi gpt-5.5 do wrapper đang lỗi.
**Vai trò:** executor-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-executor-task-10-v1.0.html`

## Nhiệm vụ
Thực thi `task-10: Evaluation baseline/improved và guardrail Precision`.

Mục tiêu: mở rộng evaluation để chạy baseline và improved trên cùng protocol, so sánh metric và quyết định pass/fail guardrail Precision.

## Phạm vi được phép ghi
- `kpdl_anomaly/evaluation.py`
- `kpdl_anomaly/evaluate_cli.py`
- `evaluate.py` nếu cần giữ entrypoint tương thích
- Test evaluation/guardrail tương ứng
- Artifact executor trong `agents-output/` và cập nhật `agents-output/index.md`

## Tiêu chí xác minh
- Test metric Recall, Precision, F1, ROC-AUC, Average Precision.
- Guardrail pass khi `recall_improved >= recall_baseline` và `precision_improved >= 0.85 * precision_baseline`.
- Guardrail fail khi precision improved dưới ngưỡng nhưng recall vẫn tăng.
- Báo cáo so sánh ghi nguồn tham số calibration/default từ model manifest/scoring stats.
- CLI có option baseline/improved để chạy so sánh nhưng vẫn giữ chế độ single-result cũ.
- Chạy unit test liên quan, py_compile, full test suite và `git diff --check`.

## Nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`, vùng `task-10`
- `agents-output/gemini_3_flash-executor-task-03-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-09-v1.0.html`
- `kpdl_anomaly/evaluation.py`
- `kpdl_anomaly/evaluate_cli.py`
- `evaluate.py`

## Ghi chú điều phối
Sau executor report, boss phải gửi review-agent bằng `gemini-3-flash-preview` qua `.agents/scripts/invoke-gemini-3-flash-preview.ps1`. Nếu review chỉ có finding thấp/trung bình, boss tự quyết định sửa hoặc ghi nhận rủi ro; chỉ dừng hỏi người dùng nếu có vấn đề cực kỳ khó/không thể tự quyết.
