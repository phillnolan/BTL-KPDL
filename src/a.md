### 1. Điểm nghẽn ở bước "Thiết lập ngưỡng Phân vị thứ 99 (99th percentile)
"Bạn đang lấy phân vị thứ 99 của khoảng cách trong tập train để làm ngưỡng bình thường. 
Điều này đồng nghĩa với việc: Ngay trong tập huấn luyện (vốn được coi là toàn hành vi bình thường), bạn đã vô tình ép 1% dữ liệu có khoảng cách xa nhất thành "bất thường".
Hậu quả: Khi sang tập test, ngưỡng này quá nghiêm ngặt. Nếu một ô lưới có dữ liệu phân tán rộng (ví dụ vùng ngã tư, người đi hỗn loạn nhưng vẫn là hợp pháp), phân vị thứ 99 sẽ chặn rất sát. 
Những hành vi hơi lạ một chút sẽ có khoảng cách gần bằng hoặc vượt nhẹ ngưỡng này, nhưng do bước Smoothing (Trung bình trượt) và Top-K lọc khung hình ở phía sau ép xuống, chúng hoàn toàn bị bỏ sót 
-> Giảm Recall.

## Cách cải thiện: 
# Hạ phân vị xuống (Nới rộng ngưỡng): 
Hãy thử nâng ngưỡng lên phân vị thứ 99.5th hoặc áp dụng công thức kinh điển: Threshold = \mu + k \cdot \sigma$ (với $\mu$ là trung bình khoảng cách, $\sigma$ là độ lệch chuẩn, và $k = 3$ hoặc $3.5$).
# Ngưỡng động theo mật độ ô (Adaptive Threshold): 
Ô nào có số mẫu ít (gần mức 50 mẫu), dữ liệu chưa đủ bao quát 
-> Hãy tự động nhân thêm một hệ số mở rộng ranh giới (ví dụ Threshold \times 1.2$) để tránh việc mô hình quá nhạy cảm ở các ô ít dữ liệu.


### 2. Điểm nghẽn ở bước "Chọn Top-K ô có điểm cao nhất để tính cho khung hình"
Ở bước 4, bạn chỉ chọn ra một số ít các ô (Top-K) có điểm bất thường cao nhất để đại diện cho toàn bộ khung hình.
Hậu quả: Giả sử bạn chọn $K=3$. Nếu trong khung hình tại thời điểm đó xuất hiện các nhiễu động nhỏ (như lá cây rung, thay đổi ánh sáng đột ngột) ở 3 ô nào đó, điểm số của 3 ô nhiễu này sẽ chiếm chỗ trong Top-K. 
Hành vi bất thường thật sự (nhưng điểm tăng tiến từ từ, chưa bộc phát mạnh) ở ô thứ 4, thứ 5 sẽ bị gạt ra khỏi danh sách tính điểm khung hình. 
Kết quả là chuỗi frame đó không bao giờ kích hoạt được Alert 
-> Mất Recall.

## Cách cải thiện:
# Thay vì Top-K cố định, hãy dùng Ngưỡng Điểm Ô (Score-based Filtering): 
Không giới hạn số lượng ô $K$, mà cứ ô nào có Score > Thresh_Cell thì được giữ lại để tính tổng/trung bình cho khung hình.
# Tích hợp trọng số diện tích/vị trí: 
Nếu hành vi bất thường diễn ra đồng thời ở nhiều ô cạnh nhau (bất thường dạng đám đông hoặc một vật thể lớn di chuyển), bạn nên cộng dồn điểm của các ô liên kết này lại (Spatial Connected Components) thay vì chỉ lấy Top-K rời rạc.


### 3. Bản chất của MiniBatchKMeans với số cụm cố định ($K=5$)
MiniBatchKMeans tối ưu về tốc độ, nhưng nhược điểm lớn nhất của họ K-Means là "bị kéo tâm" bởi các điểm dữ liệu biên. 
Nếu trong tập train của một ô, hành vi bình thường chiếm 95% và có 5% hành vi "hơi hiếm nhưng vẫn bình thường", các tâm cụm của K-Means sẽ bị hút về phía 95% kia, bỏ mặc 5% dữ liệu biên có khoảng cách rất xa tới tâm cụm 
-> Gây nhiễu ngay từ bước gán nhãn Token cho cấu phần Luật kết hợp.

## Cách cải thiện:
# Tính toán số cụm K động trước khi Train (Dựa trên Silhouette hoặc Elbow)
Khuyên dùng vì giữ nguyên được thuật toán hiện tại
Trước khi gọi hàm MiniBatchKMeans cho một ô lưới cụ thể, bạn chạy một vòng lặp nhỏ để tìm ra số K tốt nhất cho riêng ô đó dựa trên lượng dữ liệu thu thập được.
Thuật toán chọn K: Sử dụng Silhouette Score (hoặc Elbow Method / WCSS) quét K chạy từ 2 đến 10 (hoặc tối đa 12).
Cơ chế hoạt động: * Ô nào ở ngã tư có dữ liệu phân tán phức tạp, Silhouette Score sẽ báo rằng K = 8 hoặc K = 9 mới tách cụm tốt nhất.
Ô nào ở góc tường chỉ có 1-2 kiểu chuyển động, thuật toán sẽ chọn K = 2 hoặc K = 3.


### 4. Tối ưu pha "Khai thác luật kết hợp" (Association Rules)
Hiện tại bạn đang bắt "Tổ hợp hiếm" và "Vi phạm luật". 
Khai phá luật kết hợp rất nhạy cảm với các Token dạng rời rạc (motion=high, cluster=C1). 
Nếu bước phân cụm gán nhãn Token bị sai lệch (do $K=5$ chưa chuẩn), luật kết hợp sẽ sinh ra rất nhiều False Negative (bỏ sót).
## Giải pháp: 
Bạn nên áp dụng trọng số cho luật (Weighted Association Rules). 
Thay vì đánh giá nhị phân (Đúng luật / Vi phạm luật), hãy tính điểm vi phạm dựa trên Confidence của luật bị vi phạm. 
Nếu vi phạm một luật có độ tin cậy $99\%$ thì điểm bất thường cực cao; 
Nhưng nếu vi phạm một luật chỉ có độ tin cậy $60\%$, điểm bất thường tăng nhẹ (hoặc bỏ qua) để tránh việc mô hình quá khắt khe làm mất Recall.

python train.py --config configs/avenue.yaml
python rules.py --config configs/avenue.yaml
python test.py --config configs/avenue.yaml --rules outputs/rules/avenue
python evaluate.py --config configs/avenue.yaml



python tool/preprocess_ucsd.py --ped ped1
python tool/preprocess_avenue.py


frame_score là điểm gốc của từng frame, tính trực tiếp từ model/scoring ở frame đó. Nó nhạy hơn, phản ứng nhanh hơn, nhưng dễ nhiễu: một frame lẻ có score cao/thấp bất thường có thể làm kết quả dao động.

smoothed_frame_score là điểm sau khi làm mượt theo cửa sổ thời gian, hiện config đang có. Tức là điểm của frame được làm ổn định hơn bằng các frame lân cận. Nó ít giật hơn, phù hợp hơn cho cảnh báo thực tế vì anomaly trong video thường kéo dài nhiều frame, không chỉ 1 frame đơn.


python train.py --config configs/ucsd_ped2.yaml
python rules.py --config configs/ucsd_ped2.yaml
python test.py --config configs/ucsd_ped2.yaml --rules outputs/rules/ucsd_ped2
python evaluate.py --config configs/ucsd_ped2.yaml

