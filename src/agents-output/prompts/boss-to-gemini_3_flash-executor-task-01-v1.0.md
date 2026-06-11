# Lượt Bàn Giao: task-01 - Thực thi Task 01

**Mã task:** task-01
**Model:** gemini-3-flash-preview
**Script wrapper:** .agents/scripts/invoke-gemini-3-flash-preview.ps1
**Vai trò:** executor-agent
**Bắt buộc dùng skill executor-agent tại .agents/skills/executor-agent/SKILL.md trước khi lập kế hoạch hoặc ghi output.**

## Mục tiêu
Mở rộng cấu hình trong `kpdl_anomaly/config.py` để các task sau có contract ổn định cho ngưỡng (percentile/sigma/adaptive), Dynamic K, cell filtering, weighted rules, evaluation và chế độ không validation (no_validation_mode).

## Bối cảnh điều phối
Theo quyết định tại `agents-output/gemini_3.1_flash_lite-run-coordination-v1.0.html`, model `gemini-3-flash-preview` được dùng thay thế cho `gpt-5.5` cho task này.

## File nguồn cần đọc
- agents-output/index.md
- .agents/references/common-agent-rules.md
- agents-output/report.css
- agents-output/gpt_5.5-prd-v1.1.html
- agents-output/gpt_5.5-architecture-v1.0.html
- agents-output/gpt_5.5-epic-v1.1.html
- agents-output/gpt_5.5-task-v1.0.html
- agents-output/gemini_3.1_flash_lite-run-coordination-v1.0.html
- kpdl_anomaly/config.py

## Phạm vi được phép ghi
- kpdl_anomaly/config.py
- Các file test cấu hình mới hoặc hiện có liên quan.
- Output báo cáo tại: agents-output/gemini_3_flash-executor-task-01-v1.0.html

## Tiêu chí hoàn thành (AC)
1. Mở rộng `kpdl_anomaly/config.py` để hỗ trợ:
   - Threshold strategies: `percentile`, `sigma`, `adaptive`.
   - Dynamic K settings: `min_k`, `max_k`, `selection_metric` (Silhouette/Elbow), `sample_cap`.
   - Cell filtering mode: `top_k` (baseline) và `score_threshold` (improved).
   - Weighted association rules settings: `weight_by` (confidence/support/lift).
   - `no_validation_mode` flag (bool).
   - Presets cho `baseline` (Fixed K=5, Top-K, Percentile 99) và `improved`.
2. Bảo đảm tương thích ngược với cấu hình cũ (default vẫn là baseline).
3. Chạy unit/import test cho config.
4. Báo cáo executor đúng chuẩn HTML, dùng `report.css`.
5. Guardrail UTF-8: Không mojibake tiếng Việt.

## Hướng dẫn output
- Dùng `<link rel="stylesheet" href="report.css">`.
- Ghi rõ file đã chạm, lệnh đã chạy và kết quả xác minh.
- Phân loại finding review nếu có.
