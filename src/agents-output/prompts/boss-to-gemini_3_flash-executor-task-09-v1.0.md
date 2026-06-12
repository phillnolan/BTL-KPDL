# Lượt Bàn Giao: Executor task-09

**Model:** Codex local execution theo chỉ đạo người dùng; không gọi gpt-5.5 do wrapper đang lỗi.
**Vai trò:** executor-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-executor-task-09-v1.0.html`

## Nhiệm vụ
Thực thi `task-09: Hợp nhất contribution giải thích từ distance, component và rule`.

Mục tiêu: chuẩn hóa output giải thích để evaluation có thể truy vết cảnh báo theo cell, component, cụm, ngưỡng, luật và điểm thành phần.

## Phạm vi được phép ghi
- Schema/converter output contribution.
- `kpdl_anomaly/scoring.py`.
- `kpdl_anomaly/rule_scoring.py` nếu cần nối rule contribution.
- `kpdl_anomaly/alerts.py`.
- Parser/reader phục vụ evaluation nếu cần để chứng minh contract đọc được.
- Test contract cho explanation output.
- Artifact executor trong `agents-output/` và cập nhật `agents-output/index.md`.

## Tiêu chí xác minh
- Contract test tạo một frame có distance contribution, component contribution và rule contribution.
- `frame_scores.csv` có field explanation chuẩn hóa, có schema version và contribution type rõ ràng.
- Alert JSON mang explanation contribution của peak frame.
- Evaluation đọc được explanation contribution bằng parser JSON có schema, không phải đoán cấu trúc từ chuỗi.
- Chạy unit test liên quan, py_compile, full test suite và `git diff --check`.

## Nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`, vùng `task-09`
- `agents-output/gemini_3_flash-executor-task-07-v1.0.html`
- `agents-output/gemini_3_flash-executor-task-08-v1.0.html`
- `kpdl_anomaly/scoring.py`
- `kpdl_anomaly/rule_scoring.py`
- `kpdl_anomaly/alerts.py`
- `kpdl_anomaly/evaluation.py`

## Ghi chú điều phối
Sau executor report, boss phải gửi review-agent bằng `gemini-3-flash-preview` qua `.agents/scripts/invoke-gemini-3-flash-preview.ps1`. Nếu review chỉ có finding thấp/trung bình, boss tự quyết định sửa hoặc ghi nhận rủi ro; chỉ dừng hỏi người dùng nếu có vấn đề cực kỳ khó/không thể tự quyết.
