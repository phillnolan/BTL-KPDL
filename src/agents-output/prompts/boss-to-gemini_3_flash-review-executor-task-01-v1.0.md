# Lượt Bàn Giao: Review Executor task-01

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-01-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-01 cho dự án phát hiện bất thường camera.

Hãy tập trung vào:
- Tính đúng đắn của schema cấu hình mới trong `kpdl_anomaly/config.py`.
- Khả năng giữ tương thích ngược với YAML/config cũ.
- Việc đáp ứng AC trong prompt executor task-01.
- Rủi ro validation, default preset baseline/improved, Dynamic K, cell filtering, weighted rules, evaluation và `no_validation_mode`.
- Chất lượng test trong `tests/test_anomaly_config.py`.
- Quy ước artifact HTML, UTF-8 và cập nhật index.

## Quy tắc review
- QUAN TRỌNG: chỉ trả về đúng một tài liệu HTML hoàn chỉnh. Ký tự đầu tiên của câu trả lời phải là `<!doctype html>` và phần cuối phải là `</html>`.
- Không trả lời bằng Markdown, không bọc HTML trong code fence, không thêm lời chào hoặc giải thích ngoài HTML.
- Không cần gọi tool bên ngoài. Hãy review dựa trên các file đã được wrapper nhúng vào prompt.
- Đưa finding lên trước, phân loại từng finding là `thấp`, `trung bình`, `cao`, hoặc `cực kỳ khó/không thể tự quyết`.
- Nếu không có finding, nói rõ không có finding và nêu rủi ro/test gap còn lại.
- Không sửa code. Chỉ tạo review report.
- Report phải là HTML hoàn chỉnh, bắt đầu bằng `<!doctype html>`, có `<meta charset="utf-8">`, viewport meta và `<link rel="stylesheet" href="report.css">`.
- Metadata đầu report phải có artifact id, model, vai trò agent, trạng thái người đọc mặc định `Chưa đọc`, nguồn đã đọc và output path.
- Không dùng CSS inline hoặc block `<style>`.

## Nguồn được nhúng kèm
Wrapper sẽ nhúng các file nguồn cần đọc, gồm README, common rules, task artifact, execution report, code config và test.
