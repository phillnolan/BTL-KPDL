# Bàn Giao: Chia Task Dự Án Cải Thiện Mô Hình Camera Anomaly

**Mã lượt:** boss-to-gpt_5.5-task-v1.0
**Model cố định:** gpt-5.5
**Kỹ năng bắt buộc:** task-agent tại `.agents/skills/task-agent/SKILL.md`

Bắt buộc dùng skill task-agent tại `.agents/skills/task-agent/SKILL.md` trước khi lập kế hoạch hoặc ghi output.

## Mục Tiêu
Chia báo cáo Epic v1.1 (`agents-output/gpt_5.5-epic-v1.1.html`) thành các task triển khai cụ thể cho dự án. Các task phải được đánh số toàn cục (`task-01`, `task-02`, ...) và bao phủ toàn bộ 6 Epic đã đề ra.

## Yêu Cầu Chi Tiết
1. **Đánh số task:** Bắt đầu từ `task-01` theo thứ tự phụ thuộc logic.
2. **Chi tiết mỗi task:**
   - Mã task.
   - Tiêu đề.
   - Worker phù hợp (theo chính sách model: `gpt-5.5` cho executor phức tạp, `gemini-3.1-flash-lite` cho run/test/kiểm tra nhẹ).
   - Có cần review sau khi hoàn thành không (mặc định Có cho các task code/logic chính).
   - File nguồn/phạm vi đọc.
   - File output/phạm vi ghi.
   - Lệnh hoặc bước xác minh (ví dụ chạy test, kiểm tra file, hoặc smoke test).
   - Điều kiện bị chặn (ví dụ: task trước đó chưa xong).
3. **Tuân thủ Epic v1.1:** Đặc biệt chú ý đến:
   - `no_validation_mode` trong task cấu hình.
   - Tách calibration theo video/thời gian liên tục trong task data.
   - Guardrail Precision và FP Analysis trong task evaluation.
4. **Đầu ra:** File HTML UTF-8 `agents-output/gpt_5.5-task-v1.0.html` dùng `report.css`.

## Nguồn Tham Khảo (Đã nhúng qua InputFile)
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-architecture-v1.0.html`
- `agents-output/gpt_5.5-epic-v1.1.html`

## Hợp Đồng UTF-8
Bắt buộc dùng guardrail UTF-8 khi ghi file. Mọi text tiếng Việt phải toàn vẹn.

## Tiêu Chí Hoàn Thành
- Danh sách task bao phủ đủ 6 Epic.
- Task được đánh số đúng quy ước dự án.
- Báo cáo HTML đúng format và class CSS chuẩn.
- Đã cập nhật index.md.
