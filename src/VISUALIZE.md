# Đây là nơi giải thích các figures

## Giai đoạn evaluate

### * medium/high confusion (smoothed_frame_score)
#### Tên gọi: Confusion matrix (ma trận nhầm lẫn)
#### Tác dụng:
Đo lường và đánh giá chi tiết hiệu năng của một mô hình.
#### Giải thích
Ý nghĩa 4 ô:
true 0, pred 0 = đúng bình thường
true 0, pred 1 = báo nhầm, false positive
true 1, pred 0 = bỏ sót bất thường, false negative
true 1, pred 1 = bắt đúng bất thường

### * ROC/PR curves
#### Tác dụng:
Giúp chọn ra ngưỡng (threshold) tối ưu tùy thuộc vào mục đích bài toán.
#### Giải thích:
##### ROC:
Trục hoành X: FPR (False Prime Rate / False Positive Rate) — Tỷ lệ báo động giả.
Trục tung Y: TPR (True Positive Rate / Recall / Sensitivity) — Tỷ lệ nhận dạng đúng.
##### PR:
Trục hoành X: Recall (giống hệt TPR bên đường ROC) — Tỷ lệ bắt trúng sự kiện bất thường.
Trục tung Y: Precision — Độ chính xác của những gì mô hình báo cáo.

### * Score Distribution
#### Tác dụng:
Thể hiện phân phối điểm số (Score Distribution) của các khung hình (frames). 
Được chia thành hai lớp rõ rệt: normal (bình thường - màu xanh) và abnormal (bất thường - màu đỏ).
Giúp kiểm tra xem mô hình có phân biệt được rạch ròi giữa cái đúng và cái sai hay không.

### * P/FN Summary:
#### Tác dụng
Thống kê số lượng các lỗi báo nhầm (False Positives) và bỏ sót (False Negatives) theo từng nhóm hoặc khung hình.

## Giai đoạn sinh luật:

### * Top Rules by Lift: 
Hiển thị 10 luật có chỉ số Lift cao nhất. Lift > 1 cho thấy luật đó có ý nghĩa thống kê cao trong việc dự báo bất thường.
### * Rule Support/Confidence/Lift Scatter:
    * Support: Tần suất xuất hiện của luật.
    * Confidence: Độ tin cậy của luật.
    * Lift: Được biểu diễn bằng màu sắc, cho thấy sức mạnh của sự kết hợp giữa các hành vi.
### * Top Token Frequency:
Hiển thị các "token" (tổ hợp đặc trưng không gian-thời gian) xuất hiện nhiều nhất, giúp nhận diện các mẫu hành vi phổ biến.
### * rule mining summary
Biểu đồ cột này cung cấp cái nhìn tổng quan về quy mô của dữ liệu và kết quả sau khi chạy thuật toán khai phá luật liên kết (Association Rule Mining). Nó bao gồm 3 chỉ số chính:
- num_transactions (Số lượng giao dịch): Cho biết có bao nhiêu "giao dịch" đã được trích xuất từ dữ liệu video. Trong bài toán này, một giao dịch thường là một tập hợp các đặc trưng (tokens) xuất hiện cùng nhau trong một vùng không gian và thời gian nhất định.
- num_itemsets (Số lượng tập phổ biến): Số lượng các tổ hợp đặc trưng xuất hiện thường xuyên (vượt qua ngưỡng Support tối thiểu). Đây là "nguyên liệu" để tạo ra các luật.
- num_rules (Tổng số luật): Số lượng luật liên kết cuối cùng được sinh ra (thỏa mãn cả ngưỡng Support và Confidence).


==> Lưu ý: Hiện tại lượng thông tin từ video rất lớn mà luật nhiều thì hiệu năng thấp luật ít thì quá khắt khe nên luồng rule mining có thể bỏ qua

## Giai đoạn phân cụm:

### * Selected K Distribution (Phân phối giá trị K)
Ý nghĩa: Dự án sử dụng thuật toán có tham số K linh hoạt cho từng vùng (dynamic K). Biểu đồ này cho biết các giá trị K nào được chọn nhiều nhất.
Cách đọc: Nếu hầu hết các vùng chọn K thấp, nghĩa là hành vi ở đó đơn giản. Nếu K cao, vùng đó có hành vi phức tạp hơn và cần mô hình mạnh hơn để mô tả.
### * Threshold Heatmap (Bản đồ nhiệt của ngưỡng)
Ý nghĩa: Mỗi vùng (cell) trên màn hình sẽ có một "ngưỡng" (threshold) riêng để quyết định hành vi đó là bình thường hay bất thường.
Cách đọc: Các vùng màu sáng (vàng/trắng): Có ngưỡng cao, thường là những nơi có nhiều hoạt động (ví dụ: lối đi chính).
Các vùng màu tối (đen/tím): Có ngưỡng thấp, thường là góc khuất hoặc nơi ít người qua lại. Nếu có bất kỳ chuyển động nào ở đây, hệ thống sẽ dễ dàng báo động hơn.
### * Trained vs Fallback Cells (So sánh số lượng vùng)
Ý nghĩa: Kiểm tra xem có bao nhiêu vùng được huấn luyện thành công bằng mô hình chính và bao nhiêu vùng phải dùng mô hình "dự phòng" (fallback).
Cách đọc: Nếu cột fallback quá cao, nghĩa là dữ liệu huấn luyện của bạn ở nhiều vùng đang bị thiếu hoặc quá nhiễu, khiến mô hình chính không thể học được.
### * Calibration Split Summary (Tóm tắt phân chia hiệu chuẩn)
Ý nghĩa: Hiển thị cách dữ liệu được chia ra để huấn luyện và để "hiệu chuẩn" (cân chỉnh) các ngưỡng.
Cách đọc: Đảm bảo số lượng dòng (rows) được nạp vào là hợp lý và không có quá nhiều invalid_rows (dòng lỗi).

## Giai đoạn tiền xử lý
### *  Preprocess Split Stats (Thống kê phân chia dữ liệu)
Ý nghĩa: So sánh quy mô dữ liệu giữa tập Train (Huấn luyện) và tập Test (Kiểm thử).
Các chỉ số hiển thị:
    num_videos: Số lượng video mỗi tập.
    num_frames: Tổng số khung hình.
    num_cubes: Số lượng "khối" không gian - thời gian được trích xuất (đây là đơn vị dữ liệu cơ bản).
    num_feature_rows: Tổng số dòng đặc trưng cuối cùng sẽ đưa vào mô hình.
Đảm bảo sự cân bằng giữa tập huấn luyện và kiểm thử, đồng thời xác nhận dữ liệu không bị mất mát quá nhiều trong quá trình tiền xử lý.
### * Cell Heatmaps (Bản đồ nhiệt đặc trưng vùng)
Hệ thống có thể tạo ra các bản đồ nhiệt dựa trên các đặc trưng trung bình của từng ô lưới (cell) như:
- Motion Magnitude Heatmap: Cho biết vùng nào trên camera thường xuyên có chuyển động mạnh (màu sáng) và vùng nào tĩnh (màu tối).
- Foreground Ratio Heatmap: Cho biết vùng nào hay có vật thể xuất hiện (tiền cảnh).
### * Train motion density by cell (Mật độ chuyển động theo vùng)
Ý nghĩa: Biểu đồ này hiển thị mức độ "nhộn nhịp" của từng vị trí trên camera.
Cách đọc:
    Vùng có mật độ cao (sáng): Là nơi thường xuyên có chuyển động (ví dụ: vỉa hè, lòng đường).
    Vùng có mật độ thấp (tối): Là những nơi tĩnh lặng (ví dụ: tường nhà, bầu trời, góc khuất).
Tác dụng: Giúp kiểm tra xem Grid có đang bắt đúng các luồng giao thông chính hay không.
### * Train brightness by cell (Độ sáng trung bình theo vùng)
Ý nghĩa: Hiển thị mức độ ánh sáng trung bình của từng ô lưới.
Cách đọc:
    Vùng sáng: Những nơi có đèn chiếu trực tiếp hoặc ngoài trời nắng.
    Vùng tối: Những nơi có bóng râm hoặc góc khuất ánh sáng.
Tác dụng: Trong bài toán phát hiện bất thường, sự thay đổi độ sáng đột ngột (như đèn pin quét qua, lửa cháy) là một dấu hiệu quan trọng. Biểu đồ này thiết lập một "mức nền" (baseline) về ánh sáng để hệ thống biết đâu là độ sáng bình thường của từng khu vực.

