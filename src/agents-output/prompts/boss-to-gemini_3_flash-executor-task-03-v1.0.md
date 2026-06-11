# Lượt Bàn Giao: task-03 - Calibration split và no_validation_mode

**Mã task:** task-03
**Model:** gemini-3-flash-preview
**Vai trò:** executor-agent
**Output dự kiến:** `agents-output/gemini_3_flash-executor-task-03-v1.0.html`

## Mục tiêu
Tạo module calibration để tách train thành `train_core` và `calibration` theo video hoặc theo block thời gian liên tục, tránh random từng cube gây rò rỉ ngữ cảnh. Khi dữ liệu không đủ để split an toàn, bật effective `no_validation_mode` và dùng default đóng băng.

## File nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-epic-v1.1.html`
- `agents-output/gpt_5.5-task-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-01-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-02-v1.0.html`
- `kpdl_anomaly/train.py`
- `kpdl_anomaly/io.py`
- `kpdl_anomaly/schema.py`

## Phạm vi được phép ghi
- `kpdl_anomaly/calibration.py`
- Điểm tích hợp trong `kpdl_anomaly/train.py`
- Chỉnh ký hàm nhỏ trong `kpdl_anomaly/modeling.py` nếu cần truyền metadata source
- Test calibration/train liên quan
- Output báo cáo tại `agents-output/gemini_3_flash-executor-task-03-v1.0.html`

## Tiêu chí hoàn thành
1. Split theo video khi có ít nhất 2 video và đủ row.
2. Fallback split theo time block liên tục, không random từng cube/cell.
3. Nếu thiếu `video_id`/timestamp thì thử suy luận từ `cube_id` trước khi fallback.
4. Khi dữ liệu không đủ, bật effective `no_validation_mode`, train bằng toàn bộ train rows và ghi reason.
5. Metadata train không dùng test hoặc ground truth test để chọn tham số.
6. Baseline YAML cũ không tự đổi hành vi.
7. Chạy test và kiểm tra UTF-8.

## Ghi chú điều phối
Theo chỉ đạo người dùng, không gọi executor qua `gpt-5.5` do wrapper/model lỗi. Task được thực thi trực tiếp trong phiên Codex, review độc lập sẽ dùng `gemini-3-flash-preview`.
