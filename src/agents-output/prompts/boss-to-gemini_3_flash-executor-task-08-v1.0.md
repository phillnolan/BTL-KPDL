# Lượt Bàn Giao: Executor task-08

**Model:** Codex local execution theo chỉ đạo người dùng; không gọi gpt-5.5 do wrapper đang lỗi.
**Vai trò:** executor-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-executor-task-08-v1.0.html`

## Nhiệm vụ
Thực thi `task-08: Weighted Association Rules metadata và rule scoring`.

Mục tiêu: chuyển scoring luật từ nhị phân/đơn giản sang có trọng số theo `confidence`, `support`, `lift` và ghi contribution cho từng luật bị vi phạm.

## Phạm vi được phép ghi
- `kpdl_anomaly/association.py` nếu cần chỉnh metadata luật.
- `kpdl_anomaly/rule_scoring.py`.
- `kpdl_anomaly/rule_model.py`.
- `kpdl_anomaly/scoring.py`.
- `kpdl_anomaly/schema.py`.
- Test rule scoring tương ứng trong `tests/`.
- Artifact executor trong `agents-output/` và cập nhật `agents-output/index.md`.

## Tiêu chí xác minh
- Luật confidence cao đóng góp điểm lớn hơn luật confidence thấp khi `weight_by=confidence`.
- Luật dưới ngưỡng confidence không đóng góp.
- Luật dưới ngưỡng support hoặc lift không đóng góp.
- Chế độ `weight_by=support` và `weight_by=lift` làm thay đổi contribution ordering theo đúng metric.
- Output rule có `rule_id`, `antecedent`, `consequent`, `missing`, `support`, `confidence`, `lift`, `weight_by`, `contribution_score`, `reason`.
- `frame_scores.csv`/`cell_scores.csv` và `cell_contributions` có thể serial hóa contribution bằng JSON.
- Chạy unit test liên quan, py_compile, full test suite và `git diff --check`.

## Nguồn cần đọc
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `agents-output/gpt_5.5-task-v1.0.html`, vùng `task-08`
- `agents-output/gpt_5.5-prd-v1.1.html`, FR4/AC6
- `kpdl_anomaly/association.py`
- `kpdl_anomaly/rule_scoring.py`
- `kpdl_anomaly/rule_model.py`
- `kpdl_anomaly/scoring.py`
- `kpdl_anomaly/schema.py`

## Ghi chú điều phối
Sau executor report, boss phải gửi review-agent bằng `gemini-3-flash-preview` qua `.agents/scripts/invoke-gemini-3-flash-preview.ps1`. Nếu review chỉ có finding thấp/trung bình, boss tự quyết định sửa hoặc ghi nhận rủi ro; chỉ dừng hỏi người dùng nếu có vấn đề cực kỳ khó/không thể tự quyết.
