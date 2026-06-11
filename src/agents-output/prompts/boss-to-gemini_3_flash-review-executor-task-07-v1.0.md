# Lượt Bàn Giao: Review Executor task-07

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-07-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-07: connected components và frame/component scoring.

Hãy tập trung vào:
- Connected components có gom đúng cell kề nhau theo 4-neighbor trên `cell_row`/`cell_col` không.
- Cell tách rời và cell thiếu row/col có fallback đúng không.
- Output component có đủ component id, cell members, area/cell count, bbox, component score và status không.
- `frame_score`/`component_score` có nhất quán với công thức đã báo cáo không.
- `cell_contributions`, `frame_scores.csv`, `scoring_stats.json` và alert JSON có component info đủ để task-09/task-11 phân tích không.
- Test trong `tests/test_connected_components.py` và phần bổ sung trong `tests/test_scoring_filtering.py` có đủ bao phủ không.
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
