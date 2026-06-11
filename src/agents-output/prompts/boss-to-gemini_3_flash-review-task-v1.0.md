# Bàn Giao Review: Rà Soát Báo Cáo Task v1.0

**Mã lượt:** boss-to-gemini_3_flash-review-task-v1.0
**Model cố định:** gemini-3-flash-preview
**Kỹ năng bắt buộc:** review-agent tại `.agents/skills/review-agent/SKILL.md`

Bắt buộc dùng skill review-agent tại `.agents/skills/review-agent/SKILL.md` trước khi lập kế hoạch hoặc ghi output.

## Mục Tiêu
Rà soát artifact `agents-output/gpt_5.5-task-v1.0.html`, là báo cáo chia Epic v1.1 thành task triển khai toàn cục cho dự án phát hiện bất thường camera.

## Cần Kiểm Tra
1. Task có bám Epic v1.1, PRD v1.1 và Architecture v1.0 không.
2. Có đủ mã task toàn cục `task-01` đến `task-12`, dependency rõ, không nhảy bước luồng agent.
3. Mỗi task có đủ: mã task, tiêu đề, worker, review, nguồn đọc, phạm vi ghi, output, xác minh và điều kiện bị chặn.
4. Các yêu cầu quan trọng không bị bỏ sót:
   - `no_validation_mode`.
   - Calibration split theo video/thời gian liên tục.
   - Dynamic K có sample cap, cache và fallback.
   - Score-based filtering và connected components.
   - Weighted Association Rules.
   - Guardrail Precision và FP Analysis bắt buộc.
5. HTML dùng `report.css`, không dùng CSS inline, metadata đúng chuẩn và UTF-8 toàn vẹn.
6. Index có dòng cho task artifact.

## Output Bắt Buộc
Viết review HTML UTF-8 tại `agents-output/gemini_3_flash-review-task-v1.0.html`, dùng `<link rel="stylesheet" href="report.css">` và không viết CSS inline.

## Phân Loại Finding
Mỗi finding phải có một mức: `thấp`, `trung bình`, `cao`, hoặc `cực kỳ khó/không thể tự quyết`.

Nếu không có finding, nói rõ không có finding và nêu rủi ro còn lại hoặc kiểm tra chưa chạy.

## Nguồn Tham Khảo Đã Nhúng Qua InputFile
- `README.md`
- `agents-output/index.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/report.css`
- `.agents/skills/review-agent/SKILL.md`
- `agents-output/gpt_5.5-prd-v1.1.html`
- `agents-output/gpt_5.5-architecture-v1.0.html`
- `agents-output/gpt_5.5-epic-v1.1.html`
- `agents-output/gemini_3_flash-review-epic-v1.1.html`
- `agents-output/gpt_5.5-task-v1.0.html`

## Tiêu Chí Hoàn Thành
- Review HTML đúng chuẩn.
- Findings, nếu có, được phân loại rõ.
- Review cập nhật `agents-output/index.md`.
