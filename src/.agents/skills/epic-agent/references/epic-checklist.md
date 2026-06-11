# Checklist Epic

## Input

- PRD đã tồn tại và được trích dẫn rõ.
- Architecture đã tồn tại và được trích dẫn rõ.
- `agents-output/index.md` đã được đọc trước khi chọn artifact nguồn.
- Nếu thiếu PRD hoặc Architecture, dừng lại thay vì tự suy diễn.

## Phạm vi Epic

Một Epic hợp lệ phải lớn hơn một task triển khai đơn lẻ nhưng nhỏ hơn toàn bộ dự án. Epic nên đại diện cho một cụm năng lực có thể chia tiếp thành nhiều task cụ thể.

Tránh các lỗi sau:

- Epic quá rộng, ví dụ "xây toàn bộ hệ thống";
- Epic quá nhỏ, ví dụ "sửa một hàm";
- Epic trùng với tên module mà không có mục tiêu nghiệp vụ;
- Epic chứa mã `task-01`, `task-02` hoặc danh sách task cuối cùng.

## Trường Cho Mỗi Epic

Mỗi Epic nên có:

- mã Epic: `epic-01`, `epic-02`;
- tiêu đề ngắn;
- mục tiêu;
- yêu cầu PRD liên quan;
- khu vực Architecture/module liên quan;
- đầu ra mong muốn;
- phụ thuộc trước/sau;
- độ khó và loại agent phù hợp;
- tiêu chí sẵn sàng để chia task;
- gợi ý phân rã cho `task-agent` nhưng chưa tạo task cụ thể.

## Phụ Thuộc Và Thứ Tự

Kiểm tra các phụ thuộc tối thiểu:

- dữ liệu và cấu trúc thư mục trước pipeline huấn luyện;
- đặc trưng trước phân cụm/luật kết hợp;
- mô hình và scoring trước heatmap/giải thích;
- metrics và prediction trước báo cáo đánh giá;
- script/CLI ổn định trước review hoặc benchmark.

## Bàn Giao Sang Task

Trước khi kết thúc báo cáo Epic, ghi rõ:

- Epic nào nên chia task trước;
- Epic nào cần agent mạnh;
- Epic nào phù hợp cho Gemini mức trung bình hoặc agent nhẹ;
- artifact nào `task-agent` phải đọc tiếp;
- điểm còn mơ hồ cần boss hoặc người dùng chốt trước khi chia task.
