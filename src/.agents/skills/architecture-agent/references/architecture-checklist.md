# Danh Sách Kiểm Tra Kiến Trúc

Mở file này khi dùng `architecture-agent` để đề xuất thư viện, kiến trúc hệ thống, tổ chức file và cách chia module.

## Điều Kiện Đầu Vào

- Phải có PRD trước khi đề xuất kiến trúc.
- Nếu PRD chưa xác định dữ liệu, đầu ra hoặc metric, ghi rõ giả định thay vì chốt kiến trúc cứng.
- Nếu PRD mâu thuẫn với README hoặc báo cáo LaTeX, ghi rõ điểm mâu thuẫn.

## Nhóm Thư Viện Cần Xem Xét

Đề xuất thư viện theo nhu cầu thực tế, không liệt kê cho đủ số lượng.

| Nhu cầu | Nhóm thư viện gợi ý |
|---|---|
| Đọc video/ảnh và xử lý khung hình | `opencv-python`, `Pillow`, `imageio` |
| Tính toán mảng và bảng dữ liệu | `numpy`, `pandas`, `pyarrow` |
| Học máy cổ điển và clustering | `scikit-learn`, `joblib` |
| Khai phá luật kết hợp | `mlxtend` hoặc triển khai nội bộ nếu cần kiểm soát định dạng |
| Đánh giá metric | `scikit-learn`, module evaluator riêng |
| Trực quan hóa | `matplotlib`, `seaborn`, `opencv-python` overlay |
| Cấu hình | `PyYAML`, `pydantic` nếu cần validate config |
| CLI/script | `argparse`, `typer` nếu CLI lớn |
| Kiểm thử | `pytest` |
| Báo cáo | template HTML nội bộ, LaTeX hiện có, hoặc script report riêng |

Khi đề xuất thư viện, nêu:

- thư viện dùng cho bước nào;
- lý do chọn;
- lựa chọn nhẹ hơn nếu muốn giảm phụ thuộc;
- rủi ro cài đặt trên Windows;
- thư viện nào chưa nên cài ngay.

## Nguyên Tắc Chia Module

Không để toàn bộ pipeline trong một file duy nhất. Tách theo trách nhiệm:

- `src/data/`: đọc dữ liệu, manifest, preprocess, trích xuất đặc trưng.
- `src/features/`: biến đổi đặc trưng, rời rạc hóa token, schema feature.
- `src/models/`: chuẩn hóa, clustering, lưu/tải model.
- `src/rules/`: frequent itemsets, association rules, rule evidence.
- `src/scoring/`: cell score, frame score, smoothing, alert segments.
- `src/evaluation/`: metric, ground truth, báo cáo đánh giá.
- `src/visualization/`: heatmap, overlay, casebook figures.
- `src/configs/`: file YAML cấu hình dataset/pipeline.
- `scripts/`: entrypoint CLI mỏng, chỉ gọi module trong `src/`.

## Quy Tắc Chống File Đơn Khối

- File entrypoint chỉ parse tham số, đọc config và gọi service/module.
- Logic preprocess không nằm chung với training/evaluation/report.
- Không trộn vẽ biểu đồ EDA với pipeline sản xuất.
- Không để notebook hoặc script thử nghiệm trở thành nguồn logic chính.
- Mỗi module nên có đầu vào/đầu ra rõ ràng và có thể test độc lập.

## Kiến Trúc Đầu Ra

Đề xuất đầu ra theo nhóm:

- dữ liệu trung gian;
- model;
- rules;
- scores;
- metrics;
- visualizations;
- reports;
- logs/manifests.

Với đầu ra agent, vẫn theo luật chung:

- báo cáo `.html` trong `agents-output/`;
- prompt `.md` trong `agents-output/prompts/`;
- cập nhật `agents-output/index.md`.

## Danh Sách Kiểm Tra Báo Cáo Kiến Trúc

Báo cáo kiến trúc đạt yêu cầu khi có:

- PRD nguồn và giả định;
- sơ đồ hoặc mô tả pipeline;
- bảng thư viện đề xuất;
- cấu trúc thư mục;
- danh sách module và trách nhiệm;
- luồng dữ liệu qua các module;
- entrypoint script dự kiến;
- chiến lược kiểm thử;
- rủi ro kỹ thuật;
- việc cần chuyển sang spec/task tiếp theo.
