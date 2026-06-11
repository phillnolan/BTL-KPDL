# Lượt Bàn Giao: Review Executor task-08

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-08-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-08: weighted association rules metadata và rule scoring.

Hãy tập trung vào:
- Rule scoring có tính contribution theo `rules.weight_by` đúng contract không: `confidence`, `support`, `lift`.
- Rule không đạt `min_support`, `min_confidence`, `min_lift` có bị bỏ qua trước khi đóng góp score không.
- `rule_violation_score`, `violated_rules`, `rule_contributions` có nhất quán thứ tự và top contribution không.
- Output contribution có đủ `rule_id`, `antecedent`, `consequent`, `missing`, `support`, `confidence`, `lift`, `weight_by`, `contribution_score`, `reason` không.
- `rule_manifest.json`/`selected_rules.md` có ghi metadata weight mode đủ để scorer và người đọc hiểu nguồn điểm không.
- `cell_scores.csv`, `frame_scores.csv` và `cell_contributions` có JSON contract đủ cho task-09 hợp nhất explanation không.
- Test trong `tests/test_rule_scoring.py` có đủ bao phủ confidence ordering, threshold thấp và support/lift modes không.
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
