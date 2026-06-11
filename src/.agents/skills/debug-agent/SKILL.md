---
name: debug-agent
description: "Chẩn đoán và phục hồi khi agent gặp lỗi lặp lại, retry cùng lệnh, cùng blocker xuất hiện từ hai lần trở lên, tool/CLI/test/render/build/API fail liên tục, output sai định dạng nhiều lần, agent mắc vòng lặp kế hoạch, hoặc cần tạm dừng để ghi nhận lỗi trước khi thử tiếp. Dùng chủ động ngay khi có dấu hiệu lỗi gặp đi gặp lại; không chờ người dùng gọi tên skill."
---

# Agent Debug

## Mục Tiêu

Dừng retry mù quáng, ghi nhận lỗi bằng bằng chứng, tìm nguyên nhân có căn cứ, thử đúng một hành động phục hồi nhỏ, rồi báo cáo trạng thái rõ ràng.

Skill này là cổng tự bảo vệ động. Khi cùng một lỗi/lệnh/blocker xuất hiện từ lần thứ hai, agent đang làm việc phải tạm dừng luồng hiện tại và chuyển sang quy trình debug trước khi tiếp tục.

## Nguồn Bắt Buộc

Mở các file này trước khi chẩn đoán nếu chúng tồn tại hoặc được nêu trong lỗi:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css` nếu tạo hoặc sửa debug report HTML
4. Prompt bàn giao trong `agents-output/prompts/` nếu lỗi xảy ra trong lượt agent con
5. File, script, log, test, output hoặc artifact liên quan trực tiếp tới lỗi

Nếu index rỗng hoặc thiếu dòng mô tả, nói rõ điều đó thay vì suy đoán từ output cũ.

## Chính Sách Model

Không đề xuất hoặc chọn model trong skill này. Boss dùng `gemini-3.1-flash-lite` cho debug liên quan run/test/validation nhẹ, dùng `gpt-5.5` nếu debug đòi hỏi sửa code hoặc quyết định kỹ thuật phức tạp, và dùng `gemini-3-flash-preview` để review report debug khi cần. Không dùng model ngoài chính sách chung.

## Khi Nào Phải Kích Hoạt

Kích hoạt `debug-agent` ngay khi có một trong các dấu hiệu sau:

- Cùng một lệnh, tool call, test, build, render, CLI, API hoặc script thất bại từ hai lần trở lên.
- Cùng một lỗi định dạng output, encoding, path, permission, dependency, model/tool hoặc validation xuất hiện lại.
- Agent đã thử nhiều hướng nhưng trạng thái không tốt hơn hoặc chưa có bằng chứng mới.
- Agent đang định retry nguyên lệnh cũ mà chưa thay đổi giả thuyết, input hoặc điều kiện môi trường.
- Ngữ cảnh bắt đầu phình to, kế hoạch bị lặp, hoặc agent có dấu hiệu lệch khỏi mục tiêu ban đầu.
- Người dùng nói các cụm như "lỗi liên tục", "lỗi lặp lại", "gặp đi gặp lại", "đừng retry nữa", "debug", "bị kẹt", "vòng lặp".

Không dùng khi lỗi đã rõ nguyên nhân và có một sửa nhỏ trực tiếp, chưa từng lặp lại, hoặc người dùng yêu cầu dừng hẳn/chuyển việc.

## Luật Dừng Retry

- Không chạy lại cùng một lệnh quá hai lần nếu chưa có bằng chứng mới.
- Trước lần thử tiếp theo, phải ghi lại lỗi hiện tại, giả thuyết nguyên nhân, và điều kiện đã thay đổi.
- Nếu lỗi liên quan đọc/ghi file lớn, encoding, hoặc prompt dài, áp dụng chia nhỏ theo common rules thay vì lặp lại thao tác cũ.
- Không xóa, reset, revert hoặc ghi đè output cũ để "thử cho sạch" nếu người dùng không yêu cầu rõ.
- Nếu thiếu quyền, thiếu dữ liệu, thiếu credential, thiếu tool hoặc cần quyết định người dùng, báo chặn thay vì tiếp tục đoán.

## Quy Trình Debug

1. Ghi nhận lỗi:
   - Task/mục tiêu đang làm
   - Lệnh/tool gây lỗi
   - Thông báo lỗi hoặc stack trace chính
   - Lần cuối có bằng chứng chạy đúng
   - Mẫu lặp đang xảy ra

2. Khoanh vùng:
   - Kiểm tra `cwd`, đường dẫn, file tồn tại, encoding, output trước đó, trạng thái git nếu liên quan.
   - Thu nhỏ về test/lệnh/file nhỏ nhất có thể tái hiện lỗi.
   - Tách lỗi môi trường khỏi lỗi logic và lỗi dữ liệu.

3. Nêu một giả thuyết:
   - Chọn một nguyên nhân nghi ngờ rõ nhất.
   - Nêu bằng chứng ủng hộ và điều còn chưa chắc.

4. Thử một hành động nhỏ:
   - Chạy một kiểm tra quan sát hoặc patch nhỏ nhất để kiểm chứng giả thuyết.
   - Sau khi thử, đọc lại output/log/file bằng UTF-8 nếu có chạm text dự án.

5. Kết luận:
   - Thành công: ghi bước đã khắc phục và lệnh xác minh.
   - Một phần: ghi phần tốt hơn và lỗi còn lại.
   - Bị chặn: ghi điều kiện cần từ người dùng hoặc môi trường.

## Báo Cáo Debug

Nếu lỗi ảnh hưởng artifact, task, script hoặc bàn giao agent, tạo debug report trong `agents-output/` dạng `.html` hoặc `.md`.

Tên report đúng quy ước:

- `agents-output/gpt_5.5-debug-<subject>-v<major>.<minor>-r<round>.html`
- `agents-output/gemini_3.1_flash_lite-debug-<subject>-v<major>.<minor>-r<round>.html`

Report cần có:

- Lỗi gặp phải
- Mẫu lặp
- Bằng chứng đã đọc/chạy
- Nguyên nhân nghi ngờ
- Hành động phục hồi nhỏ đã thử
- Kết quả xác minh
- Trạng thái: `đã khắc phục`, `một phần`, hoặc `bị chặn`
- Bước tiếp theo

Nếu report là HTML, bắt buộc link `report.css` và không viết CSS inline lặp lại.

Cập nhật `agents-output/index.md` nếu tạo report.

## Checklist Đạt

- Không còn retry nguyên trạng.
- Lỗi được mô tả bằng bằng chứng.
- Có một giả thuyết nguyên nhân rõ nhất.
- Hành động phục hồi nhỏ và đúng phạm vi.
- Có xác minh sau hành động hoặc báo chặn rõ ràng.
- Agent khác hoặc người dùng có thể đọc report để tránh gặp lại cùng lỗi.
