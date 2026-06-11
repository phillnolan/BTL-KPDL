# Lượt Bàn Giao: Review Executor task-06

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-06-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-06: score-based cell filtering và contract output cell contribution.

Hãy tập trung vào:
- Mode `top_k` baseline có còn giữ đúng tối đa `top_k_cells` và sort theo `cell_score` không.
- Mode `score_threshold` có giữ tất cả cell có `cell_score >= cell_score_threshold`, không bị giới hạn bởi `top_k_cells` không.
- Cột `cell_contributions` trong `frame_scores.csv` có đủ cell id, score, threshold/source chọn cell và contribution không.
- `top_cells` có còn tương thích với downstream hiện tại (`alerts.py`, `evaluation.py`) không.
- `scoring_stats.json` có metadata filtering đủ để audit không.
- Test trong `tests/test_scoring_filtering.py` có bao phủ Top-K baseline và score-threshold vượt quá Top-K không.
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
