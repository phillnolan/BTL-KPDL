# Lượt Bàn Giao: task-07 - Connected components và frame/component scoring

**Mã task:** task-07
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-07-v1.0.html`

## Mục tiêu
Gom các cell bất thường kề nhau thành component trên lưới và đưa component vào điểm frame cũng như output giải thích.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-06-v1.0.html`
- `agents-output/gemini_3_flash-review-executor-task-06-v1.0.html`
- `kpdl_anomaly/scoring.py`
- `kpdl_anomaly/schema.py`
- `kpdl_anomaly/alerts.py`
- test liên quan trong `tests/`

## Phạm vi được phép ghi
- Connected component helper trong `kpdl_anomaly/scoring.py`
- Frame/component scoring aggregation
- Output schema/test liên quan
- Alert explanation nếu cần để AC4 có component trong cảnh báo
- Output báo cáo tại `agents-output/gemini_3_flash-executor-task-07-v1.0.html`

## Tiêu chí hoàn thành
1. Cell kề nhau theo 4-neighbor trên `cell_row`/`cell_col` được gom thành component.
2. Cell tách rời tạo component riêng.
3. Output ghi component id, cell members, area/cell count, bbox và component score.
4. Frame score có nguồn từ component score.
5. Cảnh báo/giải thích có component info khi có component.
6. Có fallback khi thiếu row/col.
7. Có unit test lưới nhỏ và test fallback.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview`.
