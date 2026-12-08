# Chạy ứng dụng CompPhish v2

Chạy `python scripts/run_web.py --port 8768` trong thư mục dự án, rồi mở http://127.0.0.1:8768. Nếu server cũ đang giữ cổng, dừng cửa sổ cũ bằng Ctrl+C trước khi chạy lại. Mô hình đã đóng gói ở `models/app_compphish_v2` và nạp khi khởi động.

Nhập URL trực tiếp hoặc tải ảnh QR PNG/JPEG. Cả hai cách đưa URL vào cùng luồng. XGBoost-A dùng 47 đặc trưng URL và ngưỡng 0,39. Nếu tải được HTML phù hợp, XGBoost-B tính thêm 23 đặc trưng HTML, dùng đủ 70 cột và ngưỡng 0,40. Giao diện hiện hai kết quả riêng cùng đặc trưng SHAP nổi bật. Điểm chưa hiệu chỉnh thành xác suất rủi ro thực tế.

Dashboard gồm bốn mục: **Tổng quan** (thống kê dùng ứng dụng, biểu đồ RF/XGBoost trên tập test và xu hướng kiểm tra cục bộ), **Phân tích liên kết** (URL hoặc QR, điểm A/B, SHAP và bảng đối chiếu), **Lịch sử kiểm tra** (lọc theo tên miền và xóa theo thao tác của người dùng), **Đặc trưng & giải thích** (47 URL, 23 HTML, tên kỹ thuật, diễn giải tiếng Việt và định nghĩa gốc). Biểu đồ hiệu năng dùng số liệu của `reports/experiment_compphish_v2/test_metrics.json`; đây là số liệu nghiên cứu trên tập test, không phải chất lượng của những URL người dùng vừa nhập. Từ điển đặc trưng ở `src/app/static/features.json` được tạo từ Data Dictionary CompPhish bằng `scripts/build_feature_catalog.py`.

Lịch sử lưu tối đa 1.000 lượt trong `data/app/history.sqlite3`, chỉ gồm thời gian, tên miền, nguồn URL/QR, điểm/nhãn A và B, trạng thái tải HTML. Không lưu URL đầy đủ, đường dẫn, truy vấn, thông tin đăng nhập hay HTML. Bảng hiển thị 50 lượt gần nhất. Xóa lịch sử cần người dùng xác nhận trong giao diện.

HTML bị chặn, chứng chỉ lỗi, trang chuyển hướng hoặc vượt giới hạn: A vẫn có thể hiện; B báo lý do chưa chạy. A không xác nhận website an toàn. Với URL có cấu trúc hostname không phân tích được, ứng dụng báo lỗi cấu trúc thay vì đưa ra kết luận mô hình.

Kiểm thử: `python -m unittest discover -s tests -q`. Báo cáo huấn luyện và giới hạn nằm trong `docs/bao-cao-thuc-nghiem-compphish.md`. Để tái tạo gói mô hình mới, chạy `python scripts/train_compphish.py` rồi `python scripts/package_compphish_app.py` sau khi đã chuẩn bị bảng bằng bundled Python trong `scripts/prepare_compphish.py`.
