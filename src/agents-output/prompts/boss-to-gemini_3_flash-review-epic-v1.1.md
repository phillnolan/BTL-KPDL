# Yêu cầu Rà Soát Báo Cáo Epic v1.1

**Mã lượt bàn giao:** boss-to-gemini_3_flash-review-epic-v1.1  
**Model:** gemini-3-flash-preview  
**Skill bắt buộc:** Bắt buộc dùng skill review-agent tại `.agents/skills/review-agent/SKILL.md`.

## Mục Tiêu

Rà soát độc lập `agents-output/gpt_5.5-epic-v1.1.html` sau khi artifact này đã được cập nhật từ review Epic v1.0.

## Nguồn Tham Khảo Bắt Buộc

- `README.md`
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `.agents/skills/review-agent/SKILL.md`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-architecture-v1.0.html`
- `agents-output/gemini_3_flash-review-epic-v1.0.html`
- `agents-output/gpt_5.5-epic-v1.1.html`

## Trọng Tâm Rà Soát

1. Kiểm tra Epic v1.1 đã xử lý đủ ba finding của review Epic v1.0:
   - FP Analysis bắt buộc khi Precision giảm tương đối từ 5% đến 15%.
   - Schema cấu hình có `no_validation_mode`.
   - Calibration split nhấn mạnh bảo toàn ngữ cảnh thời gian theo video hoặc đoạn liên tục.
2. Kiểm tra Epic v1.1 vẫn khớp PRD v1.1 và Architecture v1.0.
3. Kiểm tra không có mã task toàn cục trong báo cáo Epic.
4. Kiểm tra HTML đúng chuẩn: UTF-8, dùng `report.css`, có metadata, nguồn, rủi ro, tiêu chí bàn giao.

## Đầu Ra Mong Đợi

- File review: `agents-output/gemini_3_flash-review-epic-v1.1.html`
- Định dạng: HTML UTF-8 dùng `<link rel="stylesheet" href="report.css">`.
- Metadata có `Trạng thái người đọc: Chưa đọc`.
- Cập nhật `agents-output/index.md`.
