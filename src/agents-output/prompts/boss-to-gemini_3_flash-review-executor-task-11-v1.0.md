# Lượt Bàn Giao: Review Executor task-11

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-11-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-11: FP/FN analysis theo video/frame/cell/component/rule.

Hãy tập trung vào:
- <code>compare_evaluation_results</code> có tạo <code>fp_fn_analysis</code> và các file <code>fp_fn_analysis.json</code>, <code>fp_fn_analysis_rows.csv</code>, <code>fp_fn_analysis_summary.md</code> đúng thời điểm không.
- Logic Precision drop có đúng PRD AC9: dưới 5% pass, từ 5% đến 15% warning/kích hoạt FP analysis, hơn 15% fail không.
- Phân loại transition TP/FP/TN/FN giữa baseline và improved có đúng threshold guardrail và cùng protocol không.
- False Positive mới có đủ video/frame/cell/component/rule/contribution reason để phân tích nguyên nhân không.
- Trade-off F1 và Average Precision có xuất hiện trong output để hỗ trợ quyết định preset không.
- Test trong <code>tests/test_evaluation_fp_fn_analysis.py</code> có bao phủ ba mức Precision drop, FP mới và output table không.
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
Wrapper sẽ nhúng README, common rules, PRD/task artifact, executor report, code và test liên quan.
