# Lượt Bàn Giao: Review Executor task-10

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-10-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-10: Evaluation baseline/improved và guardrail Precision.

Hãy tập trung vào:
- <code>compare_evaluation_results</code> có chạy baseline/improved cùng protocol và không phá <code>evaluate_results</code> cũ không.
- Guardrail có đúng điều kiện <code>recall_improved >= recall_baseline</code> và <code>precision_improved >= 0.85 * precision_baseline</code> theo <code>precision_drop_tolerance</code> không.
- Metrics có đủ Precision, Recall, F1, ROC-AUC, Average Precision không.
- Comparison summary/report có ghi nguồn tham số calibration/default từ <code>scoring_stats.json</code>/<code>model_manifest.json</code> không.
- CLI <code>--baseline-results</code>, <code>--improved-results</code>, <code>--guardrail-threshold</code> có rõ ràng và giữ tương thích chế độ single-result không.
- Test trong <code>tests/test_evaluation_guardrail.py</code> có bao phủ pass/fail guardrail và nguồn tham số không.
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
