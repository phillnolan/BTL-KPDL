# Lượt Bàn Giao: Review Executor task-03

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-executor-task-03-v1.0.html`

## Nhiệm vụ
Rà soát độc lập kết quả executor task-03: calibration split theo video/time block và fallback effective `no_validation_mode`.

Hãy tập trung vào:
- Tính đúng đắn của split theo video và time block trong `kpdl_anomaly/calibration.py`.
- Việc không random từng cube/cell và tránh rò rỉ ngữ cảnh.
- Cách suy luận metadata từ `cube_id` khi thiếu `video_id`/timestamp.
- Tích hợp trong `kpdl_anomaly/train.py`, đặc biệt row counts, manifest, `calibration_split.json`, threshold source và no_validation.
- Tương thích baseline YAML cũ.
- Độ đủ của `tests/test_calibration.py`.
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
Wrapper sẽ nhúng các file nguồn cần đọc, gồm common rules, task artifact, executor report, code và test.
