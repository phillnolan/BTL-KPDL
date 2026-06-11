# Yêu cầu Cập Nhật Báo Cáo Epic Qua Review

**Mã lượt bàn giao:** boss-to-gpt_5.5-epic-v1.1  
**Model:** gpt-5.5 (reasoning_effort="xhigh")  
**Skill bắt buộc:** Bắt buộc dùng skill epic-agent tại `.agents/skills/epic-agent/SKILL.md` trước khi lập kế hoạch hoặc ghi output.

## Mục Tiêu

Dựa trên PRD v1.1, Architecture v1.0, Epic v1.0 và review Epic v1.0 của Gemini, hãy tạo bản Epic v1.1 đã xử lý các finding review.

## Nguồn Tham Khảo Bắt Buộc

- **Index:** `agents-output/index.md`
- **Quy tắc chung:** `.agents/references/common-agent-rules.md`
- **CSS báo cáo:** `agents-output/report.css`
- **Skill Epic:** `.agents/skills/epic-agent/SKILL.md`
- **Checklist Epic:** `.agents/skills/epic-agent/references/epic-checklist.md`
- **PRD nguồn:** `agents-output/gpt_5.5-prd-v1.1.html`
- **Architecture nguồn:** `agents-output/gpt_5.5-architecture-v1.0.html`
- **Epic cần cập nhật:** `agents-output/gpt_5.5-epic-v1.0.html`
- **Review Epic:** `agents-output/gemini_3_flash-review-epic-v1.0.html`

## Finding Review Cần Xử Lý

1. Epic 06 phải làm rõ tính bắt buộc của FP Analysis theo guardrail Precision: nếu Precision giảm tương đối từ 5% đến 15%, báo cáo phải tự động kích hoạt/yêu cầu phân tích False Positive mới theo video/frame/cell/component/rule.
2. Epic 01 phải bổ sung flag `no_validation_mode` vào schema cấu hình hoặc tiêu chí sẵn sàng liên quan.
3. Epic 02 phải nhấn mạnh calibration split ưu tiên giữ toàn vẹn ngữ cảnh thời gian, theo video hoặc đoạn thời gian liên tục, để giảm rò rỉ ngữ cảnh.

## Phạm Vi Công Việc

1. Giữ cấu trúc 6 Epic hiện có nếu vẫn phù hợp với PRD và Architecture.
2. Cập nhật nội dung Epic 01, 02 và 06 để xử lý đầy đủ các finding ở trên.
3. Cập nhật phần kết quả chính, rủi ro/bàn giao hoặc tiêu chí để `task-agent` bắt đầu chia task nếu cần.
4. Đảm bảo báo cáo vẫn có: metadata, PRD nguồn, Architecture nguồn, giả định/câu hỏi mở, danh sách Epic, phụ thuộc, mapping module, tiêu chí bàn giao sang `task-agent`, rủi ro và ghi chú bàn giao.
5. Không tạo mã task toàn cục như `task-01`, `task-02`.

## Đầu Ra Mong Đợi

- File báo cáo: `agents-output/gpt_5.5-epic-v1.1.html`
- Định dạng: HTML UTF-8 dùng `<link rel="stylesheet" href="report.css">`, không dùng CSS inline lặp lại.
- Trạng thái người đọc trong metadata: `Chưa đọc`.
- Cập nhật `agents-output/index.md` sau khi artifact hợp lệ được tạo.

## Lưu ý về UTF-8 và Windows

- Luôn sử dụng UTF-8 khi đọc/ghi file.
- Không để xảy ra lỗi mojibake tiếng Việt.
