# Lượt Bàn Giao: task-05 - Tích hợp Dynamic K vào train/model metadata

**Mã task:** task-05
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-05-v1.0.html`

## Mục tiêu
Gắn selected K từ helper Dynamic K vào huấn luyện MiniBatchKMeans theo cell, lưu metadata K trong output train/model và đảm bảo baseline fixed K vẫn chạy được.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-02-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-04-v1.0.html`
- `kpdl_anomaly/modeling.py`
- `kpdl_anomaly/train.py`
- `kpdl_anomaly/io.py`
- `kpdl_anomaly/dynamic_k.py`
- test liên quan trong `tests/`

## Phạm vi được phép ghi
- `kpdl_anomaly/modeling.py`
- `kpdl_anomaly/train.py`
- test integration nhỏ cho fixed/dynamic K
- output báo cáo tại `agents-output/gemini_3_flash-executor-task-05-v1.0.html`

## Tiêu chí hoàn thành
1. Khi `model.dynamic_k.enabled=true`, mỗi cell train dùng `selected_k` từ helper Dynamic K để fit MiniBatchKMeans.
2. Khi Dynamic K tắt, baseline vẫn dùng fixed `clusters_per_cell` như trước.
3. Output theo cell lưu selected K, metric chọn K, sample count, cache status, fallback reason và candidate scores khi có.
4. Manifest, thresholds payload và feature stats lưu summary Dynamic K đủ để audit.
5. Có smoke test cho fixed K và Dynamic K qua `run_train`.
6. Chạy test và kiểm tra UTF-8.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview`.
