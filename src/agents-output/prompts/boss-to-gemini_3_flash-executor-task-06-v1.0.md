# Lượt Bàn Giao: task-06 - Score-based cell filtering và cell contribution contract

**Mã task:** task-06
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-06-v1.0.html`

## Mục tiêu
Thay Top-K cứng bằng chế độ giữ tất cả cell vượt `cell_score_threshold`, đồng thời giữ Top-K baseline có thể bật lại và chuẩn hóa output cell contribution.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-01-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-02-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-03-v1.0.html`
- `kpdl_anomaly/config.py`
- `kpdl_anomaly/scoring.py`
- `kpdl_anomaly/schema.py`
- test liên quan trong `tests/`

## Phạm vi được phép ghi
- `kpdl_anomaly/scoring.py`
- `kpdl_anomaly/schema.py`
- test scoring/filtering liên quan
- output báo cáo tại `agents-output/gemini_3_flash-executor-task-06-v1.0.html`

## Tiêu chí hoàn thành
1. Mode `top_k` baseline vẫn giữ đúng tối đa `top_k_cells`.
2. Mode `score_threshold` giữ tất cả cell có `cell_score >= cell_score_threshold`, kể cả khi số cell vượt ngưỡng lớn hơn `top_k_cells`.
3. Output frame có contract contribution gồm cell id, score, threshold/source chọn cell và contribution.
4. `top_cells` vẫn đủ tương thích cho downstream hiện tại.
5. Có test cho cả Top-K baseline và score-threshold.
6. Chạy test và kiểm tra UTF-8.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview`.
