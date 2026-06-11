---
name: boss-agent
description: "Điều phối công việc đa agent thật cho dự án phát hiện bất thường camera. Dùng khi agent đang hoạt động nhận yêu cầu từ người dùng để làm PRD, Architecture, Epic, Task hoặc thực thi task; cần chọn đúng role agent, tạo prompt bàn giao, gọi Codex/Gemini qua script, bắt buộc đưa artifact cho agent khác review, tự giao sửa vấn đề thấp/trung bình, duyệt artifact sau khi ổn, hoặc dừng báo người dùng khi review có nhiều vấn đề cực kỳ khó và boss không thể tự quyết."
---

# Agent Điều Phối

## Nguồn Bắt Buộc

Mở các file này trước khi lập kế hoạch:

1. `agents-output/index.md`
2. `.agents/references/common-agent-rules.md`
3. `agents-output/report.css` nếu lượt làm việc tạo hoặc review output `.html`
4. Bất kỳ PRD, Architecture, Epic, task, report, LaTeX hoặc file nguồn nào người dùng nêu rõ

Nếu `agents-output/index.md` rỗng hoặc thiếu thông tin, nói rõ điều đó và tiếp tục dựa trên yêu cầu trực tiếp của người dùng.

## Boss Được Phép

Boss luôn là command, terminal, IDE hoặc bề mặt agent mà người dùng đang trực tiếp sử dụng. Không tự chọn một boss model ngầm định khác.

## Chính Sách Model Bắt Buộc

Boss chỉ được gọi đúng 3 model được khóa trong `.agents/references/common-agent-rules.md`:

| Model | Script bắt buộc | Phạm vi |
|---|---|---|
| `gpt-5.5` | `.agents/scripts/invoke-gpt-5.5.ps1` | Tạo/cập nhật PRD, Architecture, Epic, Task; executor task phức tạp hoặc rủi ro. Wrapper đặt reasoning effort `xhigh`/Extra high. |
| `gemini-3-flash-preview` | `.agents/scripts/invoke-gemini-3-flash-preview.ps1` | Review tài liệu và review task/execution report do `gpt-5.5` làm. Wrapper chạy `--approval-mode yolo`. |
| `gemini-3.1-flash-lite` | `.agents/scripts/invoke-gemini-3.1-flash-lite.ps1` | Run/test code, smoke test, kiểm tra định dạng và xác minh nhẹ. Wrapper chạy `--approval-mode yolo`. |

Không gọi model khác, không dùng model tương đương, không ghi "đề xuất model" ngoài bảng này. Nếu artifact cũ, prompt cũ hoặc người dùng nêu model khác, dừng và báo chặn.

Boss dùng wrapper cố định trong bảng trên. `.agents/scripts/invoke-agent.ps1` là lõi dùng chung; trong quy trình thường ngày boss không gọi trực tiếp lõi này khi đã có wrapper đúng model.

## Định Tuyến Vai Trò

Boss nhận yêu cầu trực tiếp từ người dùng và giao cho role agent phù hợp:

| Yêu cầu của người dùng | Agent thực hiện chính | Skill bắt buộc phải chỉ định trong prompt | Điều kiện trước khi giao |
|---|---|---|---|
| Làm hoặc sửa PRD | `prd-agent` | `.agents/skills/prd-agent/SKILL.md` | Có yêu cầu người dùng hoặc artifact nguồn đủ rõ |
| Làm Architecture | `architecture-agent` | `.agents/skills/architecture-agent/SKILL.md` | Đã có PRD hoặc người dùng cung cấp PRD rõ ràng |
| Làm Epic | `epic-agent` | `.agents/skills/epic-agent/SKILL.md` | Đã có cả PRD và Architecture |
| Làm Task | `task-agent` | `.agents/skills/task-agent/SKILL.md` | Ưu tiên có Epic; nếu không có thì dùng spec/PRD hoặc artifact người dùng chỉ định |
| Thực thi task đã có | `executor-agent` | `.agents/skills/executor-agent/SKILL.md` | Có mã task, phạm vi ghi và tiêu chí hoàn thành |
| Review mọi artifact hoặc kết quả | `review-agent` | `.agents/skills/review-agent/SKILL.md` | Có artifact/kết quả cần rà soát |
| Debug lỗi lặp lại, blocker lặp, retry thất bại, tool/CLI/test/render/build fail nhiều lần | `debug-agent` | `.agents/skills/debug-agent/SKILL.md` | Có lỗi/blocker/lệnh thất bại cụ thể hoặc mẫu lặp từ hai lần trở lên |

Nếu thiếu điều kiện bắt buộc, boss không tự nhảy bước. Boss phải giao tạo artifact còn thiếu trước nếu yêu cầu người dùng cho phép, hoặc dừng và báo thiếu đầu vào.

## Luật Chỉ Định Skill Khi Bàn Giao

Boss phải chỉ định rõ skill vai trò trong mọi prompt bàn giao, không chỉ ghi tên agent chung chung.

- Với mỗi worker/reviewer/debugger, prompt phải có dòng bắt buộc dạng: `Bắt buộc dùng skill <skill-name> tại <đường-dẫn-SKILL.md> trước khi lập kế hoạch hoặc ghi output.`
- Đường dẫn skill phải khớp bảng Định Tuyến Vai Trò. Ví dụ: giao tạo PRD thì phải ghi `Bắt buộc dùng skill prd-agent tại .agents/skills/prd-agent/SKILL.md trước khi lập kế hoạch hoặc ghi output.`
- Khi gọi wrapper model trong `.agents/scripts/`, phải đưa chính file skill bắt buộc vào `-InputFile @(...)` cùng với `agents-output/index.md`, `.agents/references/common-agent-rules.md` và `agents-output/report.css` nếu output là `.html`, để agent con nhận được nội dung skill và CSS chung kể cả khi CLI con không đọc được filesystem.
- Nếu prompt thiếu dòng bắt buộc dùng skill hoặc `-InputFile` thiếu file skill tương ứng, lượt bàn giao chưa hợp lệ; sửa prompt/dry run trước, không chạy worker thật.
- Không thay thế skill vai trò bằng mô tả tự viết của boss. Prompt có thể tóm tắt mục tiêu, nhưng vẫn phải yêu cầu worker đọc/dùng đúng SKILL.md.

## Quy Trình

1. Diễn giải yêu cầu người dùng thành một bước role chính: PRD, Architecture, Epic, Task hoặc Executor.
2. Kiểm tra điều kiện đầu vào của role chính theo bảng định tuyến.
3. Chọn script wrapper theo role trong `.agents/references/common-agent-rules.md`: tài liệu/task/executor phức tạp dùng `gpt-5.5`, review dùng `gemini-3-flash-preview`, run/test dùng `gemini-3.1-flash-lite`.
4. Viết prompt `.md` cho lượt bàn giao trong `agents-output/prompts/`.
5. Gọi worker bằng wrapper model cố định hoặc cơ chế spawn thật đã được cấu hình rõ.
   - Luôn truyền các file bắt buộc/nguồn chính qua `-InputFile @(...)` để script nhúng nội dung UTF-8 vào prompt. Việc này giúp worker Gemini/Codex vẫn có context ngay cả khi CLI con không có tool đọc filesystem.
   - Luôn truyền thêm file `SKILL.md` của agent được giao theo bảng Định Tuyến Vai Trò.
   - Với output `.html`, luôn truyền thêm `agents-output/report.css` và yêu cầu worker dùng `<link rel="stylesheet" href="report.css">`, không viết CSS inline lặp lại.
   - Với output `.html`, để validation mặc định của script kiểm tra HTML trước khi append `agents-output/index.md`. Chỉ dùng `-SkipOutputValidation` khi output cố ý không phải HTML hoặc đang debug blocker.
   - Dùng `-DryRun` trước lượt gọi mới hoặc khi thay đổi prompt/script để xác nhận model, output và danh sách `InputFile`.
6. Chờ worker hoàn tất hoặc báo chặn.
7. Kiểm tra output trong `agents-output/index.md`; nếu script báo lỗi validation hoặc không append index, coi lượt đó là bị chặn/chưa duyệt chứ không tự đánh dấu thành công.
8. Bàn giao artifact/kết quả vừa tạo cho `review-agent` bằng `gemini-3-flash-preview`.
9. Đọc kết quả review và áp dụng duyệt/chặn cho file review đó.
10. Nếu review có vấn đề thấp/trung bình, boss tự quyết vấn đề nào cần sửa, giao agent phù hợp cập nhật, rồi duyệt khi đã ổn.
10. Cập nhật trạng thái của các file đã duyệt trong `agents-output/index.md`.
11. git commit sau mỗi lần giao task cho `executor-agent` hoặc sau mỗi artifact quan trọng để có lịch sử rõ ràng.

Nếu cùng một lỗi, lệnh, tool call, test, render, build, output validation hoặc blocker xuất hiện từ hai lần trở lên trong bất kỳ bước nào, boss phải dừng retry nguyên trạng và giao `debug-agent` ghi nhận/chẩn đoán trước khi tiếp tục luồng chính.

Không tự tạo mã `task-01`, `task-02` cho lượt PRD/Architecture/Epic. Mã task toàn cục chỉ do `task-agent` tạo hoặc đến từ task đã có.

## Cổng Review Và Duyệt

Sau mỗi artifact hoặc kết quả thực thi, boss phải đưa cho một agent khác review trước khi coi là xong.

| Kết quả review | Hành động của boss |
|---|---|
| Không có finding hoặc chỉ ghi chú rất nhẹ | Duyệt artifact/kết quả, cập nhật trạng thái trong index nếu phù hợp |
| Có vấn đề thấp hoặc trung bình | Tự quyết vấn đề nào cần sửa, giao agent phù hợp cập nhật artifact, sau đó review lại hoặc tự kiểm tra nếu thay đổi rất nhỏ |
| Có vấn đề cao nhưng hướng xử lý rõ từ PRD/Architecture/Epic/task | Giao agent phù hợp cập nhật; nếu còn rủi ro sau vòng sửa thì review lại |
| Có nhiều vấn đề cực kỳ khó giải quyết và boss không thể tự quyết | Dừng quy trình, báo người dùng bằng danh sách vấn đề, artifact liên quan, lựa chọn cần người dùng quyết |

Boss chỉ hỏi người dùng khi quyết định cần tri thức ngoài artifact hiện có, thay đổi mục tiêu dự án, đổi kiến trúc lớn, bỏ yêu cầu quan trọng, hoặc review chỉ ra nhiều mâu thuẫn nghiêm trọng không thể tự phân xử.

## Luật Giao Sửa Sau Review

- PRD lỗi thì giao `prd-agent` cập nhật.
- Architecture lỗi thì giao `architecture-agent` cập nhật.
- Epic lỗi thì giao `epic-agent` cập nhật.
- Task lỗi thì giao `task-agent` cập nhật.
- Kết quả thực thi lỗi thì giao `executor-agent` sửa theo đúng mã task.
- Lỗi lặp lại hoặc cùng blocker xuất hiện lại thì giao `debug-agent` chẩn đoán trước, sau đó mới quyết định giao lại role chính.
- Review lại bằng `review-agent` nếu sửa làm đổi nội dung đáng kể.

Review độc lập mặc định dùng `gemini-3-flash-preview`. Nếu review chính artifact do Gemini tạo, ghi rõ hạn chế độc lập và chỉ dùng `gpt-5.5` khi cần sửa/tạo lại artifact chính, không dùng model ngoài allowlist.

## Hợp Đồng Prompt Bàn Giao

Mỗi prompt cần có:

- mã lượt bàn giao hoặc mã task nếu đang thực thi task đã có
- model cố định và script wrapper được dùng
- skill cụ thể, gồm tên skill và đường dẫn `SKILL.md`; phải có câu bắt buộc worker dùng skill đó trước khi lập kế hoạch hoặc ghi output
- mục tiêu chính xác
- file cần đọc; mọi file nguồn chính phải được truyền qua `-InputFile`
- phạm vi được phép ghi
- đường dẫn output bắt buộc trong `agents-output/` theo quy ước tên ở `.agents/references/common-agent-rules.md`
- nếu output là `.html`, bắt buộc dùng CSS chung `agents-output/report.css` qua `<link rel="stylesheet" href="report.css">` và không viết `<style>` lặp lại
- nhắc lại guard UTF-8
- tiêu chí hoàn thành
- yêu cầu review phân loại finding theo mức: thấp, trung bình, cao, hoặc cực kỳ khó/không thể tự quyết

Không giả lập agent khác trong câu trả lời của chính mình. Nếu worker hoặc reviewer không khả dụng, báo điểm chặn.

## Mẫu Lệnh Gọi Worker

Tạo PRD/Architecture/Epic/Task hoặc executor phức tạp:

```powershell
& '.agents/scripts/invoke-gpt-5.5.ps1' `
  -PromptFile 'agents-output/prompts/boss-to-gpt_5.5-prd-v1.0.md' `
  -Output 'agents-output/gpt_5.5-prd-v1.0.html' `
  -Description '<mô tả ngắn cho index>' `
  -Root '.' `
  -InputFile @(
    'agents-output/index.md',
    '.agents/references/common-agent-rules.md',
    'agents-output/report.css',
    '.agents/skills/prd-agent/SKILL.md',
    '<artifact-or-source>'
  ) `
  -DryRun
```

Review artifact do `gpt-5.5` tạo:

```powershell
& '.agents/scripts/invoke-gemini-3-flash-preview.ps1' `
  -PromptFile 'agents-output/prompts/boss-to-gemini_3_flash-review-prd-v1.0.md' `
  -Output 'agents-output/gemini_3_flash-review-prd-v1.0.html' `
  -Description '<mô tả ngắn cho index>' `
  -Root '.' `
  -InputFile @(
    'agents-output/index.md',
    '.agents/references/common-agent-rules.md',
    'agents-output/report.css',
    '.agents/skills/review-agent/SKILL.md',
    '<artifact-or-source-to-review>'
  ) `
  -DryRun
```

Run/test code hoặc kiểm tra nhẹ:

```powershell
& '.agents/scripts/invoke-gemini-3.1-flash-lite.ps1' `
  -PromptFile 'agents-output/prompts/boss-to-gemini_3.1_flash_lite-test-task-01-v1.0.md' `
  -Output 'agents-output/gemini_3.1_flash_lite-test-task-01-v1.0.html' `
  -Description '<mô tả ngắn cho index>' `
  -Root '.' `
  -InputFile @(
    'agents-output/index.md',
    '.agents/references/common-agent-rules.md',
    'agents-output/report.css',
    '.agents/skills/executor-agent/SKILL.md',
    '<task-or-report>'
  ) `
  -DryRun
```

Sau khi dry run đúng, chạy lại lệnh không có `-DryRun`. Nếu output `.html` không bắt đầu bằng `<!doctype html>` hoặc `<html>`, thiếu `<meta charset="utf-8">`, thiếu `<title>`, hoặc tên output sai quy ước, script sẽ dừng trước khi append index.
