# Lượt Bàn Giao: task-02 - Chiến lược ngưỡng percentile/sigma/adaptive

**Mã task:** task-02
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-02-v1.0.html`

## Mục tiêu
Triển khai logic tính ngưỡng theo percentile, `mu + k * sigma` và adaptive factor cho cell ít mẫu, kèm metadata đầy đủ cho AC2.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-01-v1.0.html`
- `agents-output/gemini_3_flash-review-executor-task-01-v1.0.html`
- `kpdl_anomaly/config.py`
- `kpdl_anomaly/thresholds.py`
- `kpdl_anomaly/modeling.py`
- `kpdl_anomaly/train.py`

## Phạm vi được phép ghi
- `kpdl_anomaly/thresholds.py`
- `kpdl_anomaly/modeling.py`
- `kpdl_anomaly/train.py`
- Test threshold/config liên quan.
- Output báo cáo tại `agents-output/gemini_3_flash-executor-task-02-v1.0.html`.

## Tiêu chí hoàn thành
1. Hỗ trợ threshold strategy `percentile`, `sigma`, `adaptive`.
2. Percentile 99/99.5 tiếp tục hoạt động.
3. Sigma threshold dùng `mean + sigma_k * std`.
4. Adaptive strategy mở rộng threshold bằng `adaptive_factor` khi sample count thấp hơn `min_samples_for_adaptive`.
5. Metadata mỗi cell gồm sample count, strategy, percentile hoặc sigma_k, adaptive factor, source và final threshold.
6. Scoring cũ vẫn đọc được trường `threshold`.
7. Chạy unit/import test và kiểm tra UTF-8.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview` nếu cần.
