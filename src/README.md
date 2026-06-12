# KPDL Video Anomaly Detection

## 1. Giới thiệu dự án

Video Anomaly Detection là đề tài xây dựng pipeline phát hiện bất thường trong video giám sát bằng cách học mẫu hành vi bình thường theo từng vùng ảnh.

Dự án chia mỗi khung hình thành lưới không gian, gom nhiều khung hình liên tiếp thành cube thời gian, trích xuất đặc trưng chuyển động và độ sáng, sau đó huấn luyện mô hình **MiniBatchKMeans** riêng cho từng ô lưới. Khi mẫu mới khác xa các cụm bình thường đã học, hệ thống sinh điểm bất thường, làm mượt theo thời gian và phát cảnh báo.

Các bộ dữ liệu được hỗ trợ trong cấu hình hiện tại:

* UCSD Ped1
* UCSD Ped2
* CUHK Avenue

Các thành phần chính của dự án:

* Tiền xử lý video hoặc chuỗi frame
* Trích xuất đặc trưng không gian - thời gian
* Huấn luyện MiniBatchKMeans theo từng cell
* Sinh token và luật kết hợp để hỗ trợ giải thích
* Tính điểm bất thường trên tập test
* Đánh giá frame-level bằng ground truth

---

## 2. Mục tiêu nghiên cứu

### Mục tiêu tổng quát

Xây dựng hệ thống phát hiện bất thường trong video giám sát với pipeline đầy đủ từ tiền xử lý dữ liệu, huấn luyện mô hình, chấm điểm đến đánh giá kết quả.

### Mục tiêu cụ thể

* Chuẩn hóa dữ liệu UCSD Pedestrian và CUHK Avenue về cùng schema.
* Chia frame thành lưới và tạo cube thời gian cho từng vùng ảnh.
* Trích xuất đặc trưng chuyển động, mật độ foreground, hướng chuyển động và độ sáng.
* Huấn luyện mô hình MiniBatchKMeans theo từng cell để học mẫu bình thường.
* Tính điểm bất thường dựa trên khoảng cách cụm, thay đổi thời gian và luật rời rạc.
* Phát hiện các đoạn cảnh báo có điểm bất thường liên tiếp.
* Đánh giá mô hình bằng các chỉ số frame-level.

---

## 3. Workflow nghiên cứu

```text
Chuẩn bị bộ dữ liệu video
            ↓
Tiền xử lý frame/video
            ↓
Chia lưới không gian và tạo cube thời gian
            ↓
Trích xuất đặc trưng chuyển động, độ sáng
            ↓
Huấn luyện MiniBatchKMeans theo từng cell
            ↓
Sinh token và luật kết hợp
            ↓
Chấm điểm bất thường trên tập test
            ↓
Đánh giá frame-level
```

---

## 4. Cấu trúc dự án

```text
Project/
│
├── src/
│   ├── configs/
│   │   ├── avenue.yaml
│   │   ├── ucsd_ped1.yaml
│   │   ├── ucsd_ped2.yaml
│   │   └── ucsd_ped2_optical_flow.yaml
│   │
│   ├── kpdl_preprocess/
│   │   ├── config.py
│   │   ├── datasets.py
│   │   ├── pipeline.py
│   │   ├── readers.py
│   │   ├── features.py
│   │   ├── grid.py
│   │   ├── records.py
│   │   └── schema.py
│   │
│   ├── kpdl_anomaly/
│   │   ├── config.py
│   │   ├── modeling.py
│   │   ├── train.py
│   │   ├── test.py
│   │   ├── scoring.py
│   │   ├── evaluation.py
│   │   ├── evaluate_cli.py
│   │   ├── tokenization.py
│   │   ├── rule_model.py
│   │   ├── rule_scoring.py
│   │   ├── association.py
│   │   ├── alerts.py
│   │   └── schema.py
│   │
│   ├── tool/
│   │   ├── preprocess_avenue.py
│   │   └── preprocess_ucsd.py
│   │
│   ├── train.py
│   ├── rules.py
│   ├── test.py
│   ├── evaluate.py
│   └── requirements.txt
│
├── README.md
├── thamkhao.md
└── .gitignore
```

Các thư mục dữ liệu và kết quả thường được sinh trong quá trình chạy:

```text
src/outputs/preprocessed/
src/outputs/models/
src/outputs/rules/
src/outputs/results/
src/outputs/evaluation/
```

---

## 5. Bộ dữ liệu

### UCSD Pedestrian

* Bộ dữ liệu: UCSD Ped1 và UCSD Ped2
* Dạng đầu vào: chuỗi frame `.tif`
* Chia tập: giữ nguyên thư mục `Train` và `Test`
* Ground truth: dùng mask hoặc interval ở bước đánh giá, không dùng khi trích đặc trưng đầu vào

Cấu hình tương ứng:

```text
src/configs/ucsd_ped1.yaml
src/configs/ucsd_ped2.yaml
src/configs/ucsd_ped2_optical_flow.yaml
```

### CUHK Avenue

* Bộ dữ liệu: CUHK Avenue
* Dạng đầu vào: video `.avi`
* Chia tập: `training_videos` và `testing_videos`

Cấu hình tương ứng:

```text
src/configs/avenue.yaml
```

---

## 6. Bộ đặc trưng

Pipeline trích xuất đặc trưng theo từng cube gồm nhiều frame liên tiếp trong một cell của lưới.

Các đặc trưng chính:

* foreground_ratio
* motion_magnitude_mean
* motion_magnitude_std
* motion_density
* direction_histogram
* brightness_mean
* brightness_delta
* cell_id, row, col và thông tin truy vết frame/video

Phương pháp chuyển động được cấu hình trong YAML:

* `frame_diff`: sai khác giữa các frame liên tiếp
* `farneback` hoặc `optical_flow`: optical flow Farneback của OpenCV

---

## 7. Các mô hình sử dụng

### Mô hình phát hiện bất thường

* MiniBatchKMeans theo từng cell
* StandardScaler cho chuẩn hóa feature
* Ngưỡng bất thường theo percentile khoảng cách tới cụm gần nhất

### Thành phần hỗ trợ giải thích

* Token hóa đặc trưng theo cell, cluster, độ sáng và hướng chuyển động
* Luật kết hợp bounded Apriori
* Điểm rule và rare-token hỗ trợ phát hiện các mẫu ít gặp

---

## 8. Cài đặt dự án

Clone repository:

```bash
git clone https://github.com/phillnolan/BTL-KPDL.git
cd BTL-KPDL
```

Cài đặt thư viện:

```bash
python -m pip install -r src/requirements.txt
```

---

## 9. Hướng dẫn chạy dự án

Các lệnh dưới đây chạy từ thư mục `src`.

```bash
cd src
```

### Tiền xử lý UCSD Ped2

```bash
python tool/preprocess_ucsd.py --ped ped2
```

### Tiền xử lý UCSD Ped1

```bash
python tool/preprocess_ucsd.py --ped ped1
```

### Tiền xử lý CUHK Avenue

```bash
python tool/preprocess_avenue.py
```

### Huấn luyện mô hình

```bash
python train.py --config configs/ucsd_ped2.yaml
```

### Huấn luyện luật kết hợp

```bash
python rules.py --config configs/ucsd_ped2.yaml
```

### Chấm điểm tập test

```bash
python test.py --config configs/ucsd_ped2.yaml --rules outputs/rules/ucsd_ped2
```

### Đánh giá mô hình

```bash
python evaluate.py --config configs/ucsd_ped2.yaml
```

### Trực quan hóa uotput
```
python visualize.py --config configs/ucsd_ped2.yaml --stage preprocess --max-figures 4
python visualize.py --config configs/ucsd_ped2.yaml --stage train --max-figures 4
python visualize.py --config configs/ucsd_ped2.yaml --stage rules --max-figures 4
python visualize.py --config configs/ucsd_ped2.yaml --stage test --video-id Test001 --max-figures 4
python visualize.py --config configs/ucsd_ped2.yaml --stage evaluate --score-column smoothed_frame_score --max-figures 4
```
### Lệnh chạy trực quan hóa gọn
```
python visualize.py --config configs/avenue.yaml --mode full
```

Đọc VISUALIZE.md để biết thêm về các output.

---

## 10. Đánh giá mô hình

Các kết quả chấm điểm được lưu trong:

```text
src/outputs/results/<dataset>/
```

Các kết quả đánh giá được lưu trong:

```text
src/outputs/evaluation/<dataset>/
```

Các chỉ số frame-level được hỗ trợ:

* ROC-AUC
* Average Precision
* Precision-Recall curve
* ROC curve

Pipeline có thể đánh giá nhiều cột điểm, ví dụ:

* frame_score
* smoothed_frame_score

---

## 11. Hạn chế của nghiên cứu

* Mô hình hiện chủ yếu phù hợp với camera cố định.
* Cách chia lưới cố định có thể chưa tối ưu cho mọi góc quay.
* MiniBatchKMeans là mô hình nhẹ, dễ giải thích nhưng chưa khai thác ngữ cảnh sâu như các mô hình deep learning.
* Chất lượng phát hiện phụ thuộc nhiều vào cấu hình đặc trưng, ngưỡng và dữ liệu huấn luyện bình thường.
* Ground truth của từng bộ dữ liệu có định dạng khác nhau nên bước đánh giá cần cấu hình đúng nguồn nhãn.

---

## 12. Hướng phát triển

* Bổ sung so sánh với các baseline deep learning cho anomaly detection.
* Tối ưu kích thước lưới, độ dài cube và tập đặc trưng theo từng bộ dữ liệu.
* Tự động chọn ngưỡng cảnh báo theo validation set.
* Mở rộng giải thích bằng nhiều loại luật và thống kê trực quan hơn.
* Xây dựng giao diện xem lại video và điểm bất thường.
* Hỗ trợ chạy thời gian thực trên luồng camera.

---

## 13. Công nghệ sử dụng

* Python 3.10+
* NumPy
* OpenCV
* PyYAML
* Scikit-learn
* Joblib
* MiniBatchKMeans
* Git

---

