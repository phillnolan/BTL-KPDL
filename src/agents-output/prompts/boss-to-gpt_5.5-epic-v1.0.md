# Yêu cầu Tạo Báo Cáo Epic

**Mã lượt bàn giao:** boss-to-gpt_5.5-epic-v1.0
**Model:** gpt-5.5 (reasoning_effort="xhigh")
**Skill bắt buộc:** Bắt buộc dùng skill epic-agent tại .agents/skills/epic-agent/SKILL.md trước khi lập kế hoạch hoặc ghi output.

## Mục Tiêu
Dựa trên PRD v1.1 và Architecture v1.0, hãy xác định các Epic (đầu việc lớn) cho dự án cải thiện mô hình phát hiện bất thường camera. Các Epic này sẽ là đầu vào để `task-agent` chia thành các task triển khai cụ thể.

## Nguồn Tham Khảo Bắt Buộc
- **PRD:** agents-output/gpt_5.5-prd-v1.1.html
- **Architecture:** agents-output/gpt_5.5-architecture-v1.0.html
- **Quy tắc chung:** .agents/references/common-agent-rules.md
- **Skill Epic:** .agents/skills/epic-agent/SKILL.md
- **Checklist Epic:** .agents/skills/epic-agent/references/epic-checklist.md

## Phạm Vi Công Việc
1. Xác nhận PRD và Architecture nguồn.
2. Trích xuất các yêu cầu kỹ thuật và cấu trúc module từ nguồn.
3. Chia dự án thành các Epic hợp lý (ví dụ: epic-01: Cấu hình và Thresholds, epic-02: Dynamic K-means, ...).
4. Với mỗi Epic, xác định: Mục tiêu, Phạm vi, Đầu ra, Phụ thuộc, Mapping module, và Tiêu chí sẵn sàng.
5. Đề xuất thứ tự ưu tiên triển khai.
6. Đảm bảo KHÔNG tạo mã task cụ thể (task-01, task-02, ...).

## Đầu Ra Mong Đợi
- File báo cáo: `agents-output/gpt_5.5-epic-v1.0.html`
- Định dạng: HTML UTF-8 dùng `report.css`.
- Cập nhật `agents-output/index.md`.

## Lưu ý về UTF-8 và Windows
- Luôn sử dụng UTF-8 khi ghi file.
- Không để xảy ra lỗi mojibake tiếng Việt.

---
**Nội dung skill epic-agent:**
(Sẽ được script tự động nhúng nội dung từ .agents/skills/epic-agent/SKILL.md)
