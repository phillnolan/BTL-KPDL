# Lượt Bàn Giao: Review Test task-12

**Model:** gemini-3-flash-preview
**Vai trò:** review-agent
**Output bắt buộc:** `agents-output/gemini_3_flash-review-test-task-12-v1.0.html`

## Nhiệm vụ
Rà soát độc lập test report task-12: Smoke/integration/regression kiểm tra toàn luồng.

Hãy tập trung vào:
- Test report có đủ bằng chứng regression suite, compile/import check và smoke train/test/evaluate không.
- Smoke synthetic có kiểm tra đủ baseline fixed-K, improved calibration, improved no_validation_mode và comparison baseline/improved không.
- Kết luận guardrail/FP-FN analysis trong smoke comparison có hợp lý không, đặc biệt trường hợp fail có chủ đích do Precision drop.
- Evaluation smoke trên output thật <code>ucsd_ped2</code> có được ghi nhận đúng phạm vi không.
- Các phần chưa xác minh và rủi ro còn lại có trung thực không, nhất là việc không chạy full train/test dataset lớn.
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
Wrapper sẽ nhúng README, common rules, task artifact, task-12 test report, index và các executor/review report liên quan.
