# Kế hoạch và pipeline hiện hành

Cập nhật 08/12/2026. Nguồn dữ liệu huấn luyện và đánh giá của phiên bản đang chạy là CompPhish v4. Ứng dụng nhận URL trực tiếp hoặc ảnh QR trên web cục bộ. Ảnh QR chỉ cung cấp URL; mô hình học từ đặc trưng URL và HTML.

## 1. Câu hỏi và tiêu chí đánh giá

| Câu hỏi | Phép so sánh | Chỉ số |
|---|---|---|
| RQ1. Dữ liệu, đặc trưng và phép chia có đủ nhất quán để đánh giá và tái lập không? | Kiểm tra mẫu loại, giao tên miền, thứ tự cột và thống kê chỉ học từ train. | Báo cáo chuẩn bị, số mẫu từng tập và kiểm tra bộ trích. |
| RQ2. HTML và lựa chọn RF hay XGBoost ảnh hưởng thế nào đến chất lượng phân loại? | So bốn tổ hợp trên cùng test và đặt validation cạnh test. | Precision, recall, F1, FPR, AUROC, FP, FN và ngưỡng. |
| RQ3. Luồng QR hoặc URL trực tiếp có hoạt động khi HTML thiếu không? | Kiểm tra giải mã, A/B, lỗi tải và phản hồi giao diện. | Kiểm thử chức năng; tỷ lệ bao phủ HTML còn cần đo. |
| RQ4. Kết quả có căn cứ để người dùng kiểm tra và hiểu giới hạn không? | Đối chiếu TreeSHAP với điểm thô, hiển thị giá trị và định nghĩa đặc trưng. | Tính cộng SHAP, từ điển 70 cột và giới hạn điểm mô hình. |

## 2. Pipeline dữ liệu và thí nghiệm

```text
CompPhish v4: URL + HTML + nhãn + 70 đặc trưng công bố
    |
    v
Kiểm tra mã mẫu, HTML rỗng, URL trùng, dấu băm và thứ tự cột
    |
    v
15.343 mẫu hợp lệ cho thí nghiệm; chia theo tên miền đăng ký
    |
    +-- Train 9.207: học tham số và thống kê phụ thuộc lớp train
    +-- Validation 3.068: chọn cấu hình và ngưỡng cho từng tổ hợp
    +-- Test 3.068: đánh giá một lần, không chọn lại ngưỡng
    |
    v
RF-A, XGBoost-A: 47 cột URL
RF-B, XGBoost-B: cùng 47 cột URL + 23 cột HTML
    |
    v
Lưu quyết định validation, mô hình JSON, test metrics và manifest
```

Hai đặc trưng so với độ dài trung bình của phishing được tính lại từ train rồi cố định cho validation, test và ứng dụng. Các tập không giao nhau theo tên miền đăng ký. QR không được tính là đặc trưng và không có trong dữ liệu huấn luyện.

## 3. Pipeline ứng dụng

```text
Nhập URL -----------------------+
                               v
Tải ảnh QR -> giải mã URL -> kiểm tra địa chỉ và hiển thị cho người dùng
                               |
                               v
                     47 đặc trưng URL -> XGBoost-A -> điểm A, ngưỡng 0,39
                               |
                               v
             thử tải HTML qua HTTP/HTTPS, giới hạn 2 MiB
                   |                          |
             HTML phù hợp                Không có HTML phù hợp
                   |                          |
                   v                          v
          23 đặc trưng HTML              báo lý do B chưa chạy
                   |
                   v
       70 đặc trưng -> XGBoost-B -> điểm B, ngưỡng 0,40
                   |
                   v
       TreeSHAP, đối chiếu A/B, lịch sử chỉ lưu tên miền
```

Với URL có cấu trúc lạ, A vẫn có thể phân tích chuỗi nếu bộ trích tạo đủ 47 giá trị. Bộ tải HTML áp dụng kiểm tra kết nối nghiêm hơn; không cố truy cập IP nội bộ, không bỏ qua lỗi chứng chỉ và không tự kết luận B từ HTML rỗng. URL chuyển hướng được hiển thị để người dùng chủ động phân tích đích. Điểm A hoặc B là điểm mô hình, chưa được hiệu chỉnh thành xác suất rủi ro thực tế.

## 4. Trạng thái và tệp chính

| Bước | Trạng thái | Đầu ra |
|---|---|---|
| Chuẩn bị CompPhish | Hoàn thành | `data/processed/compphish/all_features.csv`, `preparation.json`. |
| Huấn luyện và chọn mô hình | Hoàn thành | `reports/experiment_compphish_v2/selection_before_test.json`, `test_metrics.json`. |
| Đóng gói XGBoost-A/B | Hoàn thành | `models/app_compphish_v2/` và manifest phiên bản 2.0.0. |
| QR, URL, HTML và giải thích | Hoàn thành | `src/qr`, `src/ingestion`, `src/fetcher`, `src/app`. |
| Dashboard và từ điển | Hoàn thành | `src/app/static/`, `data/app/history.sqlite3`. |
| Đánh giá ngoài dữ liệu huấn luyện | Chưa thực hiện đủ | Tập mới có nhãn xác minh, tỷ lệ bao phủ B, độ trễ toàn luồng. |

## 5. Bước phát triển có giá trị nhất

Trước khi thêm mô hình hoặc đặc trưng, hãy đóng băng phiên bản 2.0.0 và xây tập đánh giá mới theo thời gian. Mỗi mẫu cần URL, nhãn được xác minh, ngày thu thập, nguồn nhãn, HTML nếu có và lý do thiếu HTML. Loại giao với train, validation và test hiện tại theo tên miền và URL. Báo ba kết quả riêng: A trên toàn bộ URL, B trên phần có HTML, và độ bao phủ của B trên toàn bộ mẫu. Cần ghi FP, FN, độ trễ và các tình huống lỗi. Đây là bằng chứng quan trọng nhất để quyết định có nên huấn luyện lại.

Tiếp theo, tạo bộ ảnh QR từ URL trong tập đánh giá và ảnh thử thực tế với nhiều chất lượng khác nhau. Đo tỷ lệ giải mã đúng URL trước khi đo mô hình. Chỉ khi có dữ liệu mới đủ nhãn mới huấn luyện phiên bản 3, chọn ngưỡng trên validation mới và giữ test mới chưa xem. Không tự học lại từ dự đoán chưa được xác minh của ứng dụng.

## 6. Tái lập và kiểm tra

Chạy `python scripts/prepare_compphish.py` bằng môi trường có openpyxl để chuẩn bị bảng từ CompPhish gốc. Sau đó chạy `python scripts/train_compphish.py`, `python scripts/package_compphish_app.py` và `python scripts/build_feature_catalog.py`. Kiểm tra bằng `python -m unittest discover -s tests -q`. Khởi động dashboard bằng `python scripts/run_web.py --port 8768` và mở `http://127.0.0.1:8768/`.

Báo cáo học thuật và đồ thị nằm ở `docs/bao-cao-nghien-cuu-qr-phishing-compphish.docx`; hướng dẫn ứng dụng nằm ở `docs/ung-dung-compphish-v2.md`.
