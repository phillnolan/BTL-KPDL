# Thiết Lập Agent Cục Bộ Cho Codex

Đọc các file này trước khi làm việc:

- `README.md`
- `.agents/references/common-agent-rules.md`
- `agents-output/index.md`

Các skill vai trò cục bộ nằm trong `.agents/skills/`:

- `architecture-agent`
- `boss-agent`
- `debug-agent`
- `epic-agent`
- `executor-agent`
- `prd-agent`
- `review-agent`
- `task-agent`

Dùng trực tiếp theo tên vai trò. Không giả định namespace riêng cho dự án.

## Vai Trò

Codex được phép tạo và sửa file khi boss-agent giao việc qua một lượt bàn giao script thật. Công việc giao cho Codex thường được xem là độ khó cao, tạo các artifact và thực thi các task có độ khó cao trong `agents-output/<model-prefix>-task-v<major>.<minor>[-r<round>].<ext>`.

Nếu Codex được yêu cầu gọi các model agent khác, dùng các scripts trong `.agents/scripts/invoke-<model-prefix>.ps1`.

## Hành Vi Boss

### Khi Codex là boss đang hoạt động, Codex phải:

1. Xác định role chính cần giao: PRD dùng `prd-agent`, Architecture dùng `architecture-agent`, Epic dùng `epic-agent`, Task dùng `task-agent`, thực thi task dùng `executor-agent`, Review dùng `review-agent`.
2. Đặt prompt bàn giao trong `agents-output/prompts/`.
3. Gọi các model agent khác, dùng các scripts trong `.agents/scripts/invoke-<model-prefix>.ps1` để giao việc.
4. Sau mỗi artifact hoặc kết quả thực thi, bàn giao cho `review-agent` review bằng một agent khác.
5. Nếu review chỉ có vấn đề thấp/trung bình, tự quyết cách sửa, giao agent phù hợp cập nhật và duyệt khi ổn; nếu review có nhiều vấn đề cực kỳ khó và không thể tự quyết, dừng để hỏi người dùng.

### Đầu Ra

- Dùng `agents-output/prompts/` cho prompt bàn giao.
- Cập nhật `agents-output/index.md` sau khi các model agent khác tạo đọc, duyệt hoặc loại bỏ 1 aftifact hoặc một bản review nào đó.


## Mã Hóa
Dùng UTF-8 rõ ràng đúng như mô tả trong `AGENTS.md` ở gốc repo.
Nếu đầu ra có dấu hiệu mojibake, đọc lại bằng UTF-8 trước khi hành động.
