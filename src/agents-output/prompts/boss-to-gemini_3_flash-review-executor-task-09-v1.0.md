# Lượt Bàn Giao: Review Executor task-09

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-09-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-09: hợp nhất contribution giải thích từ distance, component và rule.

Hãy tập trung vào:
- Contract <code>explanation_contributions</code> có đủ schema version, type, score name, contribution score và reason không.
- Distance contribution có đủ cell, cluster distance, threshold, distance score, temporal score và nearest cluster không.
- Component contribution có đủ component id, cells, area, status và component score không.
- Rule contribution có đủ rule id, antecedent, consequent, missing, support, confidence, lift, weight mode và contribution score không.
- <code>frame_scores.csv</code> có cột explanation mới nhưng vẫn giữ tương thích các cột cũ không.
- Alert JSON có mang explanation của peak frame và không làm reason bị nhiễu quá mức không.
- Evaluation reader parse explanation bằng helper JSON chuẩn, tránh đoán schema từ chuỗi không.
- Test contract trong <code>tests/test_explanation_contract.py</code> và assert bổ sung trong <code>tests/test_scoring_filtering.py</code> có đủ bao phủ không.
- Quy ước artifact HTML, UTF-8 và index.

## Quy tắc output
- QUAN TRỌNG: chỉ trả về đúng một tài liệu HTML hoàn chỉnh. Ký tự đầu tiên phải là `<!doctype html>` và phần cuối phải là `</html>`.
- Không trả lời bằng Markdown, không bọc HTML trong code fence, không thêm lời chào hoặc giải thích ngoài HTML.
- Không cần gọi tool bên ngoài. Hãy review dựa trên các file đã được wrapper nhúng vào prompt.
- Đưa finding lên trước, phân loại từng finding là `thấp`, `trung bình`, `cao`, hoặc `cực kỳ khó/không thể tự quyết`.
- Nếu không có finding, nói rõ không có finding và nêu rủi ro/test gap còn lại.
- Không sửa code. Chỉ tạo review report.
- Report phải dùng `<link rel="stylesheet" href="report.css">`, không dùng CSS inline hoặc block `<style>`.
- Metadata đầu report phải có artifact id, model, vai trò agent, trạng thái người đọc mặc định `Chưa đọc`, nguồn đã đọc và output path.

## Nguồn được nhúng kèm
Wrapper sẽ nhúng README, common rules, task artifact, executor report, code và test liên quan.
