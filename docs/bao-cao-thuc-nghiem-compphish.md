# Kết quả CompPhish và ứng dụng 47/70 đặc trưng

Cập nhật 08/12/2026. Đây là phiên bản 2 của thí nghiệm và ứng dụng. Hai đặc trưng phụ thuộc trung bình lớp phishing đã được tính lại chỉ từ tập train; các tệp trung gian của phiên bản trước đã được dọn khỏi dự án.

## Dữ liệu và cách đánh giá

CompPhish v4 có 15.358 mẫu, 47 đặc trưng URL và 23 đặc trưng HTML. Đã loại 8 HTML rỗng và 7 URL trùng, còn 15.343 mẫu (8.147 hợp lệ, 7.196 phishing). Các tập dùng cùng mẫu cho RF-A, XGBoost-A, RF-B, XGBoost-B và không giao nhau theo tên miền đăng ký:

| Tập | Hợp lệ | Phishing | Tổng |
|---|---:|---:|---:|
| Train | 4.889 | 4.318 | 9.207 |
| Validation | 1.629 | 1.439 | 3.068 |
| Test | 1.629 | 1.439 | 3.068 |

Hai cột `url_more_than_mean` và `domain_more_than_mean` trong bảng tác giả dùng trung bình độ dài URL/tên miền của toàn bộ phishing. Phiên bản 2 tính lại hai trung bình **chỉ từ train**, áp dụng cố định cho cả ba tập và lúc chạy ứng dụng. Cấu hình, ngưỡng được chọn trên validation rồi mới tính test. Không đưa URL, nhãn, mã mẫu vào X.

## Kết quả test của phiên bản 2

| Mô hình | Số đặc trưng | Ngưỡng | Precision | Recall | F1 | FPR | Báo nhầm FP | Bỏ sót FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RF-A | 47 | 0,45 | 92,28% | 93,82% | 93,04% | 6,94% | 113 | 89 |
| XGBoost-A | 47 | 0,39 | 91,74% | 95,69% | 93,67% | 7,61% | 124 | 62 |
| RF-B | 70 | 0,41 | 94,61% | 96,39% | 95,49% | 4,85% | 79 | 52 |
| XGBoost-B | 70 | 0,40 | 95,46% | 96,46% | 95,96% | 4,05% | 66 | 51 |

Ứng dụng nạp XGBoost-A và XGBoost-B phiên bản 2. Random Forest chỉ là đối chứng nghiên cứu. Các con số trên test CompPhish chỉ phản ánh phép chia và bộ đặc trưng hiện tại. Chưa đánh giá độc lập trên một tập website mới có nhãn được xác minh.

## Tích hợp và kiểm thử

Bộ trích 70 đặc trưng lấy từ mã phát hành cùng CompPhish v4 (Goenka và cộng sự, giấy phép CC BY 4.0), chỉnh đường dẫn tài nguyên và dùng danh sách hậu tố miền ngoại tuyến. Mô hình gibberish là một cấu trúc chỉ gồm số trong pickle: trước khi chuyển sang JSON, đã kiểm tra toàn bộ opcode thuộc tập cấu trúc dữ liệu cơ bản. Ứng dụng không nạp pickle. Một lỗi khác tên cột `presence_of_url_shortner` trong bảng so với `presence_of_url_shortener` trong mã đã được ánh xạ rõ ràng.

Đối chiếu 8 mẫu phân tán trong bảng gốc: cả 70 đặc trưng tái tạo khớp. Đối chiếu 8 mẫu test đầu: điểm A/B tính qua bộ trích và gói mô hình khớp điểm đã lưu. Bộ mã hiện hành chạy đạt 11 kiểm thử tự động; API và giao diện được kiểm tra riêng. Thử trực tiếp trên Chrome với `example.com`: A = 0,0197, B = 0,0150, cùng dưới ngưỡng. Đây là minh họa một trang, không chứng nhận chất lượng ngoài thực tế.

Ứng dụng chỉ tải HTML qua HTTP/HTTPS với giới hạn 2 MiB, kiểm tra chứng chỉ và IP công khai. Nếu không có HTML phù hợp, chỉ A hiển thị. Dữ liệu CompPhish có 118 HTML lớn hơn 2 MiB; độ bao phủ B trên web thực tế cần đo riêng. URL chứa `@` hoặc cấu trúc lạ có thể được A phân tích; bộ tải B vẫn giới hạn kết nối.

Tệp chính: `models/app_compphish_v2`, `src/app/compphish_predictor.py`, `src/features/compphish_assets`, `reports/experiment_compphish_v2/test_metrics.json`, `reports/experiment_compphish_v2/selection_before_test.json` và `data/processed/compphish/preparation.json`.
