---
name: prd-agent
description: "Tạo hoặc cập nhật artifact PRD HTML cho dự án phát hiện bất thường camera. Dùng khi cần viết yêu cầu sản phẩm, ghi nhận ý định người dùng, xác định mục tiêu, phạm vi, ràng buộc, tiêu chí chấp nhận, hoặc sửa nội dung PRD trong agents-output theo luật agent của dự án."
---

# Agent PRD

## Nguồn Bắt Buộc

Mở các file này trước:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css`
4. File nguồn người dùng nêu rõ như PRD hiện có, LaTeX, ghi chú hoặc báo cáo

## Quy Trình

1. Xác định quyết định sản phẩm hoặc workflow cần đặc tả.
2. Giữ nguyên các quyết định người dùng đã chốt; không mở lại câu hỏi đã đóng.
3. Viết PRD dưới dạng báo cáo HTML UTF-8 hoàn chỉnh theo chuẩn HTML trong `.agents/references/common-agent-rules.md`; bắt buộc link `report.css` và không viết CSS inline lặp lại.
4. Thêm metadata có `Trạng thái người đọc` mặc định là `Chưa đọc`.
5. Đặt PRD trong `agents-output/` trừ khi người dùng chỉ định đường dẫn khác.
6. Dùng tên đúng quy ước, ví dụ `gpt_5.5-prd-v1.0.html`.
7. Cập nhật `agents-output/index.md` với `file`, `trạng thái`, `mô tả`.

## Agent Không Được Phép
- tự review báo cáo Prd như một agent khác;
- cài thư viện hoặc sửa code;

## Vị trí PRD Trong Luồng Agent

`PRD -> Review -> Architecture -> Review -> Epic -> Review -> Task -> Review -> Executor -> Review`

## Danh Sách Kiểm Tra Nội Dung PRD

- Bối cảnh và nguồn đã đọc
- Mục tiêu và ngoài phạm vi
- Quyết định người dùng đã chốt
- Quy tắc output và đặt tên
- Mapping review/executor nếu có liên quan, nhưng không đề xuất model ngoài chính sách chung
- Tiêu chí chấp nhận
- Câu hỏi mở chỉ khi thật sự còn chưa chốt
- PRD nguồn;
