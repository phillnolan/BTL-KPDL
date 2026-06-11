# Lượt Bàn Giao: task-04 - Dynamic K selection, sample cap, cache key

**Mã task:** task-04
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-04-v1.0.html`

## Mục tiêu
Xây dựng logic chọn K theo từng cell bằng Silhouette hoặc Elbow/WCSS, có sample cap, cache key tái lập và fallback khi metric không khả thi.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-architecture-v1.0.html`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-01-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-03-v1.0.html`
- `kpdl_anomaly/config.py`
- `kpdl_anomaly/modeling.py`

## Phạm vi được phép ghi
- Helper chọn K trong `kpdl_anomaly/modeling.py` hoặc module nhỏ mới.
- Cache key/metadata liên quan.
- Test chọn K.
- Output báo cáo tại `agents-output/gemini_3_flash-executor-task-04-v1.0.html`.

## Tiêu chí hoàn thành
1. Chọn K trong dải cấu hình.
2. Hỗ trợ Silhouette và Elbow/WCSS.
3. Có sample cap theo cell.
4. Có fallback khi quá ít mẫu hoặc metric không khả thi.
5. Cache key gồm dataset, feature config, seed, dải K, sample cap và hash dữ liệu train.
6. Không tự đổi train behavior trước task-05.
7. Chạy test và kiểm tra UTF-8.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview`.
