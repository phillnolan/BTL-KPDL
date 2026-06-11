# Luật Chung Cho Agent

Mở reference này trước khi bất kỳ skill vai trò cục bộ nào lập kế hoạch, bàn giao, ghi file, thực thi hoặc review.

## Ngữ Cảnh Dự Án

- Dự án: phát hiện hành vi bất thường theo ngữ cảnh trên camera giám sát.
- Ý tưởng chính: học hành vi bình thường từ đặc trưng lưới không gian - thời gian, phân cụm hành vi theo từng ô, khai phá luật kết hợp, tính điểm bất thường và giải thích cảnh báo bằng heatmap.
- đọc chi tiết hơn tại `README.md`

## Hợp Đồng UTF-8

Với Windows PowerShell, mọi lệnh đọc/ghi text dự án đầu tiên phải khởi tạo UTF-8:

```powershell
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom
[Console]::InputEncoding = $utf8NoBom
```

Dùng UTF-8 rõ ràng cho text dự án:

- Đọc: `Get-Content -LiteralPath <path> -Encoding UTF8`
- Tìm: `Select-String -LiteralPath <path> -Encoding UTF8 -Pattern ...`
- Python: đặt `PYTHONUTF8=1` và dùng `encoding="utf-8"`
- Sau khi ghi tiếng Việt, đọc lại file vừa chạm bằng UTF-8.

Nếu text có dấu hiệu mojibake, bỏ kết quả đọc đó và đọc lại bằng UTF-8 trước khi hành động.

## Rule đọc/ghi file lớn cho Agent trên Windows, Terminal, Git Bash, PowerShell, ...

### 1. Mục tiêu

Bộ rule này dùng để hướng dẫn các agent như **Gemini CLI**, **Codex** hoặc các AI coding agent khác khi thao tác với file trên **Windows**, đặc biệt trong các môi trường như:

* Terminal
* VS Code Terminal
* Command Prompt
* PowerShell
* Git Bash
* Các CLI agent có giới hạn context hoặc giới hạn command length

Mục tiêu là tránh các lỗi thường gặp như:

* Lệnh quá dài
* Terminal bị treo
* File bị ghi thiếu
* File bị ghi đè sai
* Nội dung bị cắt giữa chừng
* Lỗi encoding tiếng Việt
* Đọc file quá lớn làm tràn context của agent

---

### 2. Nhận thức về giới hạn hệ thống

Agent **không được giả định** rằng terminal có thể nhận một câu lệnh rất dài.

Trên Windows, giới hạn có thể đến từ nhiều lớp khác nhau:

* `cmd.exe`
* PowerShell
* Git Bash
* VS Code Terminal
* Shell wrapper
* Chính CLI agent như Gemini CLI hoặc Codex
* Giới hạn context của model

Vì vậy, agent **không được nhét toàn bộ nội dung file lớn trực tiếp vào một câu lệnh**.

#### Không được dùng các kiểu lệnh sau cho nội dung dài

```bash
echo "...nội dung rất dài..." > file
```

```bash
printf "...nội dung rất dài..." > file
```

```bash
cat << 'EOF' > file
...nội dung rất dài...
EOF
```

```bash
python - << 'PY'
content = """...nội dung cực dài..."""
PY
```

Các cách trên chỉ được dùng khi nội dung ngắn, có kiểm soát và không vượt giới hạn terminal.

---

### 3. Pre-flight check trước khi đọc hoặc ghi file

Trước khi thực hiện bất kỳ thao tác **đọc**, **ghi**, **sửa**, hoặc **ghi đè** file, agent phải kiểm tra kích thước file trước.

#### Với PowerShell

`(Get-Item -LiteralPath <path> -Encoding UTF8).Length`

`(Get-Content -LiteralPath <path> -Encoding UTF8).Count`

#### Ngưỡng mặc định cần xử lý cẩn trọng

Một file được xem là cần xử lý cẩn trọng nếu có một trong các điều kiện sau:

* Lớn hơn `30KB`
* Nhiều hơn `400 dòng`
* Là file minified hoặc có dòng rất dài
* Là file JSON lớn
* Là file log dài
* Là file build/generated
* Là file có nguy cơ chứa nhiều nội dung không cần đọc hết

Nếu file vượt ngưỡng trên, agent **không được đọc toàn bộ file một lần**.

---

### 4. Rule đọc file lớn

Nếu file vượt ngưỡng, agent **không được đọc toàn bộ file** bằng:

```bash
cat path/to/file
```

Thay vào đó, phải đọc theo đoạn hoặc đọc có mục tiêu:

#### Đọc bằng PowerShell:

Đọc phần đầu file: `Get-Content -LiteralPath <path> -Encoding UTF8 -TotalCount 50`
Đọc phần cuối file: `Get-Content -LiteralPath <path> -Encoding UTF8 | Select-Object -Last 50`
Đọc một đoạn cụ thể: `Get-Content -LiteralPath <path> -Encoding UTF8 | Select-Object -Skip 100 -First 80`
Tìm keyword: `Select-String -LiteralPath <path> -Encoding UTF8 -Pattern "keyword"`
Tìm keyword kèm context: `Select-String -LiteralPath <path> -Encoding UTF8 -Pattern "keyword" -Context 3,3`

### 5. Nguyên tắc đọc file của agent

Khi cần hiểu một file lớn, agent phải làm theo thứ tự:

1. Kiểm tra kích thước file.
2. Đọc phần đầu file để hiểu import, config, khai báo.
3. Tìm keyword, function, class, component hoặc đoạn liên quan.
4. Đọc đúng vùng liên quan bằng `sed`, `grep`, hoặc `Select-String`.
5. Chỉ đọc thêm các phần cần thiết.
6. Không đọc toàn bộ file nếu không thật sự cần.

Agent phải ưu tiên câu hỏi:

> “Mình cần sửa hoặc hiểu đoạn nào?”

thay vì:

> “Mình đọc hết file này trước.”

---

### 6. Rule ghi hoặc sửa file

Agent **không được ghi đè file lớn bằng một câu lệnh chứa toàn bộ nội dung file**.

Không dùng:

```bash
echo "...toàn bộ file..." > file
```

Không dùng:

```bash
printf "...toàn bộ file..." > file
```

Không dùng heredoc cực dài:

```bash
cat << 'EOF' > file
...toàn bộ file rất dài...
EOF
```

---

### 7. Thứ tự ưu tiên khi sửa file

Khi cần sửa file, agent phải ưu tiên theo thứ tự sau:

1. Dùng công cụ chỉnh file chính thức của agent nếu có.
2. Dùng `apply_patch` nếu chỉ sửa một đoạn nhỏ.
3. Dùng script Python, Node.js hoặc PowerShell để sửa đúng block cần thay.
4. Nếu cần tạo file mới lớn, chia nội dung thành nhiều chunk nhỏ.
5. Nếu file quá lớn, cân nhắc tách module thay vì tạo một file khổng lồ.

---

### 8. Patch có mục tiêu

Khi chỉ cần sửa vài dòng hoặc một block nhỏ, agent **không được viết lại toàn bộ file**.

Agent nên dùng phương pháp thay thế có kiểm soát.

#### Ví dụ với Python

```bash
python - << 'PY'
from pathlib import Path

path = Path("path/to/file")
text = path.read_text(encoding="utf-8")

old = """đoạn cũ cần thay"""
new = """đoạn mới"""

if old not in text:
    raise SystemExit("Không tìm thấy đoạn cần thay. Dừng để tránh sửa sai.")

path.write_text(text.replace(old, new, 1), encoding="utf-8")
PY
```

Nguyên tắc bắt buộc:

* Phải kiểm tra đoạn cũ có tồn tại.
* Nếu không tìm thấy đoạn cần thay, phải dừng lại.
* Không được thay thế mù.
* Không được replace toàn bộ nếu chỉ cần replace một lần.
* Sau khi sửa phải kiểm tra lại diff hoặc đọc lại đoạn vừa sửa.

---

### 9. Tạo file mới theo chunk

Nếu buộc phải tạo file mới bằng terminal, agent phải chia nội dung thành nhiều khối nhỏ.

Mỗi chunk nên:

* Dưới `200 dòng`
* Dưới `15KB`
* Theo từng khối logic rõ ràng

Ví dụ:

* Chunk 1: import/config
* Chunk 2: helper functions
* Chunk 3: main logic
* Chunk 4: export/render
* Chunk 5: test hoặc documentation

---

#### Ghi chunk bằng PowerShell

Tạo file mới:

```powershell
@'
# Chunk 1
# Nội dung phần đầu file
'@ | Out-File -LiteralPath <path> -Encoding Unicode
```

Ghi nối tiếp:

```powershell
@'
# Chunk 2
# Nội dung tiếp theo
'@ | Out-File -LiteralPath <path> -Encoding Unicode -Append
```

Ghi tiếp:

```powershell
@'
# Chunk 3
# Nội dung tiếp theo
'@ | Out-File -LiteralPath <path> -Encoding Unicode -Append
```

---

### 10. Không sửa file generated/build nếu không cần

Agent không nên sửa trực tiếp các file:

* `dist/`
* `build/`
* `.next/`
* `node_modules/`
* file minified
* file lock nếu không hiểu tác động
* file generated từ tool khác

Trừ khi người dùng yêu cầu rõ ràng.

Nếu thấy file có dấu hiệu generated, agent nên tìm source gốc để sửa.

---

### 11. Khi cần sửa file rất lớn

Nếu file quá lớn, agent phải cân nhắc:

* Tách module
* Tạo file helper riêng
* Tạo component riêng
* Tạo service riêng
* Tạo config riêng
* Import lại vào file chính

Không nên tiếp tục nhồi thêm code vào một file đã quá lớn nếu có thể chia nhỏ.

---

### 12. Tự sửa lỗi khi vi phạm hoặc gặp lỗi terminal

Nếu gặp các lỗi như:

* `Argument list too long`
* `The command line is too long`
* command bị cắt giữa chừng
* heredoc không đóng đúng
* terminal bị treo
* file bị ghi thiếu
* file bị hỏng encoding
* context của agent bị vượt giới hạn
* nội dung bị mất một phần

Agent phải làm ngay:

1. Dừng thao tác ghi tiếp.
2. Kiểm tra trạng thái file hiện tại.
3. Kiểm tra `git diff` hoặc so sánh với backup.
4. Khôi phục từ Git hoặc file `.bak` nếu file bị hỏng.
5. Chuyển sang đọc theo đoạn hoặc ghi theo chunk.
6. Không lặp lại lệnh lỗi cũ.
7. Báo rõ trong phản hồi cuối rằng lệnh trước đó gặp giới hạn và đã chuyển sang phương án an toàn hơn.

---


## Hợp Đồng Đầu Ra

- Mọi output agent tương lai đặt dưới `agents-output/`.
- Prompt bàn giao đặt dưới `agents-output/prompts/` và dùng `.md`.
- Báo cáo dùng `.html`: PRD, spec, task, executor, review.
- Stylesheet chung cho mọi báo cáo HTML là `agents-output/report.css`.
- `agents-output/index.md` là chỉ mục để agent đọc.
- Schema index chỉ có ba cột: `file`, `trạng thái`, `mô tả`.
- Mã task là toàn cục: `task-01`, `task-02`, `task-03`.

### Cổng Debug Động

- Nếu cùng một lỗi, lệnh, tool call, test, build, render, output validation hoặc blocker xuất hiện từ hai lần trở lên, dừng retry nguyên trạng và dùng `debug-agent` trước khi thử tiếp.
- Nếu agent đang định chạy lại cùng một lệnh mà chưa có bằng chứng mới, chưa đổi giả thuyết hoặc chưa đổi input/điều kiện môi trường, phải chuyển sang quy trình debug.
- Khi debug, ghi rõ lỗi, mẫu lặp, bằng chứng, giả thuyết nguyên nhân, hành động phục hồi nhỏ và kết quả xác minh. Nếu tạo report, đặt trong `agents-output/` và cập nhật index.
- Không xóa, reset, revert hoặc ghi đè output cũ chỉ để thử sửa lỗi nếu người dùng không yêu cầu rõ.

### Tên output bắt buộc cho artifact mới:

- Dạng: `<model-prefix>-<artifact-type>-v<major>.<minor>[-r<round>].<ext>`
- `model-prefix` chỉ được là `gpt_5.5`, `gemini_3_flash`, hoặc `gemini_3.1_flash_lite`.
- `artifact-type` chỉ dùng một trong các nhóm rõ nghĩa: `prd`, `architecture`, `epic`, `task`, `executor`, `review`, `debug`, `run`, `test`.
- Ví dụ hợp lệ:
  - `agents-output/gpt_5.5-prd-v1.0.html`
  - `agents-output/gpt_5.5-architecture-v1.0.html`
  - `agents-output/gpt_5.5-epic-v1.0.html`
  - `agents-output/gpt_5.5-task-v1.0.html`
  - `agents-output/gpt_5.5-executor-task-01-v1.0.html`
  - `agents-output/gemini_3_flash-review-prd-v1.0.html`
  - `agents-output/gemini_3.1_flash_lite-test-task-01-v1.0.html`

### Prompt bàn giao đặt trong `agents-output/prompts/` theo dạng:

- `<to-model-prefix>-<artifact-type>-v<major>.<minor>.md`
- Ví dụ: `agents-output/prompts/gpt_5.5-prd-v1.0.md`
- Prompt phải nêu output dự kiến đúng tên, model cố định và danh sách input được nhúng.

### CSS chung cho báo cáo HTML

- Mọi báo cáo HTML đặt trực tiếp trong `agents-output/` phải dùng `<link rel="stylesheet" href="report.css">`.
- Agent không được viết lại block CSS lặp trong `<style>` hoặc dùng `style="..."` cho layout báo cáo.
- Trước khi tạo hoặc sửa báo cáo HTML, đọc `agents-output/report.css` để dùng lại class chuẩn như `metadata`, `meta-item`, `section`, `summary`, `note`, `warning`, `danger`, `tag`, `status`, `two-column`, `compact-table`.
- Nếu thật sự cần class trình bày mới cho nhiều report, cập nhật `agents-output/report.css` trước rồi dùng class đó trong HTML. Không nhúng CSS riêng trong từng report.
- Không đưa `agents-output/report.css` vào `agents-output/index.md`; index chỉ liệt kê artifact đầu ra của agent.

## Luật Boss Bàn Giao

- Boss là command, terminal, IDE hoặc bề mặt agent mà người dùng đang trực tiếp sử dụng.
- Boss đọc `agents-output/index.md` trước khi lập kế hoạch.
- Boss nhận yêu cầu từ người dùng theo vai trò: PRD, Architecture, Epic, Task hoặc thực thi task đã có.
- Boss phải biết role chính cần giao: `prd-agent`, `architecture-agent`, `epic-agent`, `task-agent`, `executor-agent`.
- Boss tạo prompt `.md` cho mỗi lượt bàn giao trong `agents-output/prompts/`.
- Boss gọi agent khác bằng wrapper model cố định trong `.agents/scripts/` hoặc cơ chế spawn thật khác đã được cấu hình.
- Khi dùng wrapper model, truyền các file nguồn bắt buộc bằng `-InputFile @(...)` để script đọc UTF-8 và nhúng vào prompt. Với output `.html`, luôn truyền thêm `agents-output/report.css`. Không giả định CLI con luôn có tool đọc filesystem.
- Với output `.html`, để script validation mặc định kiểm tra HTML trước khi append `agents-output/index.md`; nếu validation lỗi thì lượt bàn giao chưa được coi là tạo artifact hợp lệ.
- Boss chờ agent con hoàn tất hoặc báo chặn, rồi báo trạng thái cùng đường dẫn báo cáo/kết quả.
- Sau mỗi artifact hoặc kết quả thực thi, boss phải đưa cho `review-agent` review bằng một lượt agent thật qua `gemini-3-flash-preview`.
- Nếu review chỉ có vấn đề thấp/trung bình, boss tự quyết vấn đề nào cần sửa, giao agent phù hợp cập nhật, rồi duyệt khi đã ổn.
- Nếu review có nhiều vấn đề cực kỳ khó giải quyết và boss không thể tự quyết, boss dừng quy trình và báo người dùng quyết định.
- Boss không được âm thầm thay Gemini hoặc agent được yêu cầu bằng kết quả tự làm.

## Chính Sách Vai Trò Và Model

Boss, worker, reviewer, debugger và mọi script gọi agent chỉ được dùng đúng 3 model dưới đây. Không tự bịa tên model, không gọi model "tương đương", không nâng/hạ version ngoài danh sách. Nếu người dùng hoặc artifact cũ yêu cầu model khác, báo chặn và không chạy lệnh.

| Provider | Model | Chỉ dùng cho |
|---|---|---|
| `codex` | `gpt-5.5` | Tạo/cập nhật tài liệu `prd`, `architecture`, `epic`, `task`; executor cho task có độ phức tạp cao hoặc chỉnh sửa rủi ro. Wrapper phải đặt `model_reasoning_effort="xhigh"` vì Codex metadata dùng `xhigh` cho Extra high. |
| `gemini` | `gemini-3-flash-preview` | Review tài liệu và review task/execution report do `gpt-5.5` tạo hoặc thực thi. Wrapper phải chạy `--approval-mode yolo`. |
| `gemini` | `gemini-3.1-flash-lite` | Các đợt run/test code, kiểm tra định dạng, smoke test, lệnh xác minh nhẹ; không chốt nội dung tài liệu chính. Wrapper phải chạy `--approval-mode yolo`. |

Không skill vai trò nào được đề xuất model riêng ngoài bảng này. Khi cần chọn model, dùng đúng mapping vai trò ở trên và gọi script wrapper tương ứng:

- `.agents/scripts/invoke-gpt-5.5.ps1` với reasoning effort `xhigh`/Extra high
- `.agents/scripts/invoke-gemini-3-flash-preview.ps1` với `--approval-mode yolo`
- `.agents/scripts/invoke-gemini-3.1-flash-lite.ps1` với `--approval-mode yolo`

## Chuẩn Báo Cáo HTML

Mọi báo cáo `.html` trong `agents-output/` phải:

- bắt đầu bằng `<!doctype html>`;
- có `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">` và `<title>`;
- có `<link rel="stylesheet" href="report.css">` trong `<head>`;
- có metadata ở đầu thân tài liệu: artifact id, model, vai trò agent, trạng thái người đọc mặc định `Chưa đọc`, nguồn đã đọc, output path;
- dùng class từ `agents-output/report.css`; không viết CSS lặp trong `<style>` và không dùng inline `style="..."` cho bố cục báo cáo;
- đưa kết quả chính lên trước phần chi tiết;
- có phần nguồn/đầu vào, quyết định hoặc finding, rủi ro/blocker, tiêu chí xác minh;
- với review, finding phải phân loại `thấp`, `trung bình`, `cao`, hoặc `cực kỳ khó/không thể tự quyết`;
- với executor/test, phải liệt kê file đã chạm, lệnh đã chạy, kết quả và phần chưa xác minh nếu có.

## Các Skill Vai Trò Hiện Có

- `architecture-agent`: đề xuất thư viện, kiến trúc hệ thống, cấu trúc file và cách chia module; chỉ dùng khi đã có PRD.
- `boss-agent`: điều phối và bàn giao agent thật.
- `debug-agent`: dừng retry lặp, ghi nhận lỗi/blocker lặp lại, chẩn đoán nguyên nhân và phục hồi có kiểm soát.
- `epic-agent`: xác định Epic/đầu việc lớn từ PRD và Architecture; làm đầu vào chính cho `task-agent`.
- `executor-agent`: thực thi task được bàn giao.
- `prd-agent`: viết hoặc cập nhật PRD.
- `review-agent`: rà soát báo cáo, mã nguồn, script hoặc đầu ra.
- `task-agent`: chia Epic được chỉ định thành task toàn cục.
