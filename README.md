# QR & URL Phishing Detection

Ứng dụng web cục bộ kiểm tra một URL nhập trực tiếp hoặc giải mã từ ảnh QR. Cùng URL được đưa vào hai nhánh: **XGBoost-A** dùng 47 đặc trưng URL; **XGBoost-B** dùng thêm 23 đặc trưng HTML nếu tải được trang. Dashboard trình bày hai kết quả riêng, đóng góp TreeSHAP có dấu, từ điển 70 đặc trưng, biểu đồ đánh giá và lịch sử kiểm tra cục bộ.

![Pipeline ứng dụng](reports/figures/pipeline.png)

## Kết quả thực nghiệm

Kết quả dưới đây được tính trên **3.068 mẫu test CompPhish v4** gồm 1.629 website hợp lệ và 1.439 website phishing. Các tập train, validation và test không giao nhau theo tên miền đăng ký. Cấu hình và ngưỡng dự đoán được chọn trên validation trước khi đánh giá test.

| Mô hình | Đầu vào | Ngưỡng | Precision | Recall | F1 | FPR | FP | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| RF-A | 47 đặc trưng URL | 0,45 | 92,28% | 93,82% | 93,04% | 6,94% | 113 | 89 |
| XGBoost-A | 47 đặc trưng URL | 0,39 | 91,74% | 95,69% | 93,67% | 7,61% | 124 | 62 |
| RF-B | 47 URL và 23 HTML | 0,41 | 94,61% | 96,39% | 95,49% | 4,85% | 79 | 52 |
| XGBoost-B | 47 URL và 23 HTML | 0,40 | **95,46%** | **96,46%** | **95,96%** | **4,05%** | **66** | **51** |

FP là website hợp lệ bị cảnh báo nhầm; FN là website phishing bị bỏ sót. So với XGBoost-A, XGBoost-B tăng F1 **2,28 điểm phần trăm**, giảm FPR **3,56 điểm**, giảm FP từ 124 xuống 66 và FN từ 62 xuống 51 trên cùng tập test. Trên validation, F1 của XGBoost-B là 96,36%; mô hình này được chọn cho nhánh B trước khi xem test. Ứng dụng chạy **XGBoost-A và XGBoost-B**; hai Random Forest là đối chứng nghiên cứu.

![Đối chiếu F1 và FPR trên test](reports/figures/f1_fpr.png)

Số liệu đầy đủ nằm trong [test_metrics.json](reports/experiment_compphish_v2/test_metrics.json) và [báo cáo nghiên cứu](reports/bao-cao-nghien-cuu-qr-phishing-compphish.pdf). Đây là kết quả trên phép chia CompPhish, **chưa phải hiệu năng đã kiểm chứng trên website mới**. B chỉ chạy khi lấy được HTML phù hợp, nên cần đo thêm tỷ lệ bao phủ B khi dùng thực tế.

## Chạy ứng dụng

Yêu cầu Python 3.11 trở lên. Mở PowerShell tại thư mục dự án:

```powershell
git lfs install
git clone https://github.com/sonnguyen181004/QR_URL_MachineLearning.git
cd QR_URL_MachineLearning
git lfs pull
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-web.txt
python scripts/run_web.py
```

Mở [http://127.0.0.1:8768/](http://127.0.0.1:8768/). Để thử luồng QR, dùng [ảnh QR mã hóa `https://example.com/`](data/qr_tests/test-example-com-dashboard.png). Dừng máy chủ bằng `Ctrl+C` tại cửa sổ PowerShell chạy lệnh.

Các lệnh trên chạy từ **thư mục gốc dự án**, nơi có `README.md` và thư mục `scripts`. Nếu terminal đang ở thư mục `scripts`, dùng `python .\run_web.py` sau khi đã cài dependencies. Đừng thêm `scripts/` lần nữa tại vị trí này. Nếu gặp lỗi `WinError 10048`, cổng 8768 đang được một tiến trình khác dùng: mở địa chỉ trên để kiểm tra dashboard có sẵn, hoặc chạy `python .\run_web.py --port 8769` và mở `http://127.0.0.1:8769/`.

Kết quả A vẫn hiển thị khi không lấy được HTML; B sẽ báo nguyên nhân chưa chạy. Điểm mô hình chưa được hiệu chỉnh thành xác suất rủi ro thực tế. Không xem một dự đoán “hợp lệ” là chứng nhận website an toàn.

## Dữ liệu và mô hình

Thí nghiệm dùng [CompPhish v4](https://data.mendeley.com/datasets/fmbs4kp9wz/4). Sau khi loại 8 HTML rỗng và 7 URL trùng, còn 15.343 mẫu: train 9.207, validation 3.068 và test 3.068. Bốn tổ hợp dùng cùng phép chia để đối chiếu ảnh hưởng của HTML và thuật toán. Khi thiếu HTML, ứng dụng vẫn trả kết quả A và nêu rõ vì sao B không chạy.

## Cấu trúc repository

```text
data/raw/CompPhish/               Bộ dữ liệu gốc; All_HTML.zip qua Git LFS
src/app/                         API, suy luận, lịch sử và dashboard
src/features/compphish_assets/   Bộ trích đặc trưng CompPhish được điều chỉnh
src/ingestion/                    Kiểm tra và chuẩn hóa URL
src/qr/                           Giải mã ảnh QR
src/fetcher/                      Tải HTML có giới hạn
models/app_compphish_v2/          XGBoost-A/B và manifest phiên bản 2.0.0
models/experiment_compphish_v2/   Bốn mô hình RF/XGBoost của thí nghiệm
data/qr_tests/                    Ảnh QR mẫu
data/processed/compphish/         Bảng 70 đặc trưng và thống kê chuẩn bị
reports/experiment_compphish_v2/  Cấu hình, phép chia và số liệu đánh giá
reports/figures/                  Hình dùng trong báo cáo
docs/                             Báo cáo, kế hoạch và hướng dẫn chi tiết
scripts/                          Chuẩn bị dữ liệu, huấn luyện, chạy ứng dụng
tests/                            Kiểm thử tự động
```

Bộ dữ liệu gốc được giữ cùng cấu trúc phát hành. `All_HTML.zip` đã nén sẵn, dung lượng khoảng 726 MB và được lưu qua Git LFS; các tệp Excel và ZIP nhỏ hơn nằm trong Git thông thường. Sau khi clone, chạy `git lfs pull` để có nội dung thật của ZIP thay vì tệp con trỏ. Log và lịch sử SQLite không nằm trong Git. Bảng đặc trưng và bốn mô hình nghiên cứu v2 được lưu để tái lập đối chứng. Gói XGBoost-A/B cho ứng dụng có thể chạy ngay sau khi cài dependencies. Mã trích đặc trưng lấy từ bản phát hành CompPhish theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) và đã được chỉnh đường dẫn tài nguyên, danh sách hậu tố miền ngoại tuyến; chi tiết nằm trong báo cáo thực nghiệm.

## Kiểm thử và tái lập thí nghiệm

```powershell
python -m unittest discover -s tests -q
python scripts/smoke_web.py  # chạy sau khi khởi động ứng dụng; cần truy cập example.com
```

Để huấn luyện lại từ bảng 70 đặc trưng đã đưa vào repository, cài `requirements-training.txt` rồi chạy `python scripts/train_compphish.py`. Để tái tạo toàn bộ từ dữ liệu gốc, lấy đủ dữ liệu qua `git lfs pull` rồi chạy theo thứ tự dưới đây. Script chuẩn bị đọc trực tiếp `All_HTML.zip`, không cần giải nén ZIP này:

```powershell
python scripts/prepare_compphish.py
python scripts/train_compphish.py
python scripts/package_compphish_app.py
python scripts/build_feature_catalog.py
```

Lệnh đóng gói sẽ tạo lại hai model ứng dụng và manifest từ kết quả thí nghiệm. Chạy lại kiểm thử trước khi dùng gói mới. Bản phát hành trong repository đã có sẵn model và từ điển đặc trưng.

## Tài liệu

- [Tổng hợp cuối cùng: khái niệm URL/HTML, pipeline, kết quả và 70 đặc trưng (DOCX)](docs/tong-hop-cuoi-cung-qr-url-html-phishing.docx)
- [Kế hoạch và pipeline](docs/ke-hoach-va-pipeline-compphish.md)
- [Báo cáo nghiên cứu DOCX](docs/bao-cao-nghien-cuu-qr-phishing-compphish.docx) · [PDF](reports/bao-cao-nghien-cuu-qr-phishing-compphish.pdf)
- [Báo cáo kết quả và giới hạn](docs/bao-cao-thuc-nghiem-compphish.md)
- [Hướng dẫn dashboard](docs/ung-dung-compphish-v2.md)

Ứng dụng không tự học lại từ dự đoán. Bước nghiên cứu tiếp theo là đánh giá trên tập URL mới có nhãn được xác minh và đo riêng tỷ lệ lấy được HTML cho B.
