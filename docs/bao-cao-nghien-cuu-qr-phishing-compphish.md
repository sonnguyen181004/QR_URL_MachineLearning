# Phát hiện website phishing từ URL và HTML sau khi giải mã mã QR

Báo cáo nghiên cứu và triển khai ứng dụng cục bộ, phiên bản thực nghiệm CompPhish v4, cập nhật ngày 08/12/2026.

## Tóm tắt

Một ảnh QR có thể che địa chỉ website cho đến khi được giải mã. Ứng dụng trong nghiên cứu này nhận ảnh QR hoặc URL nhập trực tiếp, đưa cả hai về một địa chỉ thống nhất, rồi phân tích bằng hai mô hình học máy. Mô hình A sử dụng 47 đặc trưng URL. Mô hình B sử dụng cùng 47 đặc trưng đó và thêm 23 đặc trưng HTML nếu tải được trang. Random Forest và XGBoost được huấn luyện trong bốn tổ hợp để tách tác động của nhóm đặc trưng khỏi tác động của thuật toán.

CompPhish v4 cung cấp 15.358 URL có nhãn và HTML tương ứng. Sau khi loại 8 bản HTML rỗng và 7 URL trùng, thí nghiệm dùng 15.343 mẫu, chia train 9.207, validation 3.068 và test 3.068 theo tên miền đăng ký. Trên test này, XGBoost-B đạt F1 95,96%, recall 96,46% và FPR 4,05%. XGBoost-A đạt F1 93,67% và FPR 7,61%. Kết quả ủng hộ việc bổ sung HTML trên bộ dữ liệu và giao thức hiện tại. Nó chưa chứng minh hiệu quả tương đương trên các website mới hoặc khi HTML không tải được.

Ứng dụng web cục bộ đã có luồng nhập URL hoặc tải ảnh QR, hai kết quả A và B, giải thích TreeSHAP, biểu đồ đối chứng mô hình, từ điển 70 đặc trưng và lịch sử chỉ lưu tên miền. Báo cáo mô tả thiết kế, bằng chứng thực nghiệm, cách đọc điểm, các giới hạn và kế hoạch đánh giá tiếp theo.

## 1. Bối cảnh và vấn đề

Xét một tình huống sử dụng giả định: người dùng nhận ảnh QR trong một thông báo, nhưng chưa biết địa chỉ đích. Nếu chỉ mở liên kết sau khi quét, họ đã chuyển sang trang trước khi có cơ hội đánh giá URL. Báo cáo của APWG ghi nhận 655.673 mã QR độc hại duy nhất trong dữ liệu Mimecast quý IV năm 2025. Con số đó là phạm vi quan sát của nhà cung cấp trong báo cáo, không phải tổng số mã QR lừa đảo toàn cầu.[[FN1]] Hướng dẫn của Canadian Centre for Cyber Security cũng mô tả QR có thể chứa liên kết đưa người dùng tới trang yêu cầu thông tin đăng nhập hoặc thông tin cá nhân.[[FN2]]

Đề tài đặt điểm kiểm tra trước khi người dùng truy cập website. Ảnh QR được đọc thành URL, nhưng QR không mang nhãn phishing và không phải tín hiệu mà mô hình học. Thông tin để phân loại đến từ cấu trúc URL và, khi có thể, nội dung HTML của trang đích. Điều này cho phép URL nhập trực tiếp và URL đọc từ QR đi qua cùng một bộ xử lý, cùng mô hình và cùng cách giải thích.

Vấn đề khó của một ứng dụng dùng được là HTML không phải lúc nào cũng sẵn có. Website có thể chuyển hướng, từ chối kết nối, dùng chứng chỉ không hợp lệ, yêu cầu JavaScript hoặc đưa nội dung không phải HTML. Vì vậy hệ thống công bố riêng kết quả A và B. Khi B không chạy, màn hình nêu nguyên nhân thay vì biến điểm A thành kết luận chắc chắn về an toàn.

## 2. Mục tiêu, phạm vi và câu hỏi nghiên cứu

Nghiên cứu cần trả lời bốn vấn đề theo thứ tự từ dữ liệu đến sử dụng. Trước hết, dữ liệu và phép chia phải đủ rõ để người khác kiểm tra lại. Tiếp đó, kết quả phải cho biết HTML và thuật toán thay đổi số ca phát hiện, báo nhầm và bỏ sót như thế nào. Hai vấn đề còn lại thuộc ứng dụng: luồng QR hoặc URL có hoạt động nhất quán khi HTML thiếu hay không, và người dùng đọc được căn cứ cùng giới hạn của dự đoán đến mức nào.

| Câu hỏi | Cách kiểm tra | Bằng chứng cần đọc |
|---|---|---|
| RQ1. Dữ liệu, đặc trưng và phép chia có đủ nhất quán để đánh giá và tái lập không? | Kiểm tra mẫu loại, phân bố nhãn, giao nhau theo tên miền, thứ tự 47/70 cột và hai thống kê chỉ học từ train. | Báo cáo chuẩn bị dữ liệu, số mẫu từng tập, kiểm tra bộ trích và tệp cấu hình phép chia. |
| RQ2. HTML và lựa chọn Random Forest hay XGBoost ảnh hưởng thế nào đến chất lượng phân loại? | So bốn tổ hợp trên cùng test; đặt kết quả validation cạnh test và xét các loại lỗi cụ thể. | Precision, recall, F1, FPR, AUROC, FP, FN và ngưỡng của từng mô hình. |
| RQ3. Luồng ứng dụng từ QR hoặc URL trực tiếp có cho kết quả sử dụng được khi HTML thiếu không? | Kiểm tra giải mã QR, dự đoán A/B, trường hợp bộ tải bị chặn và phản hồi giao diện. | Kiểm thử tự động, kiểm tra API và ví dụ chạy trực tiếp; nêu rõ chỉ số vận hành còn thiếu. |
| RQ4. Kết quả có đủ căn cứ để người dùng kiểm tra và hiểu giới hạn của nó không? | Đối chiếu đóng góp TreeSHAP với điểm thô, hiển thị giá trị đầu vào và định nghĩa đặc trưng; kiểm tra cách diễn đạt điểm số. | Kiểm thử tính cộng SHAP, từ điển 70 đặc trưng và giới hạn của điểm mô hình. |

Phạm vi là phân loại website dựa trên URL và HTML tĩnh. Ứng dụng không tự mở trang trong trình duyệt của người dùng, không chạy JavaScript từ website đích, không chấm điểm giao diện ảnh của trang và không tự huấn luyện lại sau từng lần dự đoán. Đề tài không đo khả năng nhận diện mọi loại QR độc hại như mã dẫn tới ứng dụng, Wi-Fi hay số điện thoại.

## 3. Dữ liệu và khả năng truy vết

CompPhish v4 do Richa Goenka công bố trên Mendeley Data. Trang dữ liệu mô tả 15.358 mẫu gồm 7.204 phishing và 8.154 hợp lệ, có URL, HTML cùng mã mẫu và bảng đặc trưng. Phishing được thu thập từ PhishTank và OpenPhish; mẫu hợp lệ lấy từ danh sách DataForSEO Top-1000. Đây là thông tin do tác giả bộ dữ liệu công bố, không phải quy trình thu thập lại của dự án.[[FN3]]

Từ dữ liệu gốc, dự án loại 8 mẫu có HTML rỗng và 7 bản URL trùng, còn 15.343 mẫu. Dữ liệu sau xử lý có 7.196 phishing và 8.147 hợp lệ. Danh sách loại cùng lý do, dấu băm tệp gốc và thứ tự 70 cột được lưu trong báo cáo chuẩn bị dữ liệu. Việc loại mẫu chỉ áp dụng cho thí nghiệm này; tệp gốc vẫn giữ để kiểm tra lại.

[[FIGURE:dataset_split.png|Hình 1. Phân bố nhãn trong train, validation và test. Nguồn: reports/experiment_compphish_v2/test_metrics.json.]]

| Tập | Hợp lệ | Phishing | Tổng | Số tên miền đăng ký |
|---|---:|---:|---:|---:|
| Train | 4.889 | 4.318 | 9.207 | 7.180 |
| Validation | 1.629 | 1.439 | 3.068 | 2.397 |
| Test | 1.629 | 1.439 | 3.068 | 2.398 |

Phép chia dùng StratifiedGroupKFold với seed 42, trong đó tên miền đăng ký là khóa nhóm. Các nhóm train, validation và test không giao nhau. Dự án chọn các fold theo độ gần tỷ lệ mẫu và nhãn mong muốn, không dùng điểm mô hình để chọn fold. Cách chia này hạn chế việc cùng tên miền xuất hiện ở cả train và test. Nó không loại trừ các trang gần giống nhau trên nhiều tên miền hoặc tín hiệu bắt nguồn từ cách thu thập.

Hai đặc trưng so độ dài URL và tên miền với trung bình lớp phishing được tính lại chỉ từ train. Giá trị trung bình được cố định khi biến đổi validation, test và khi ứng dụng dự đoán. Nếu dùng trung bình tính từ toàn bộ dữ liệu, thông tin của test sẽ đi vào bộ trích đặc trưng trước khi đánh giá.

Ảnh QR không có trong bộ CompPhish và không dùng để huấn luyện. Trong ứng dụng, QR là phương thức nhập URL. Vì vậy số đo F1 của thí nghiệm là chất lượng phân loại URL và HTML đã có, không phải độ chính xác giải mã QR hoặc khả năng phát hiện phishing qua ảnh QR bị làm mờ, méo hay che khuất.

## 4. Pipeline nghiên cứu và ứng dụng

[[FIGURE:pipeline.png|Hình 2. Luồng xử lý hai nguồn nhập và hai chế độ dự đoán. Nguồn: thiết kế và mã nguồn ứng dụng của dự án.]]

Pipeline nghiên cứu bắt đầu từ URL, HTML và nhãn gốc. Bước chuẩn bị kiểm tra tính đầy đủ, URL trùng và thứ tự cột. Sau đó các mẫu được chia theo tên miền, tính lại hai ngưỡng phụ thuộc train, huấn luyện bốn mô hình, chọn cấu hình và ngưỡng trên validation, rồi đánh giá test một lần. Mã mẫu, URL văn bản, nhãn và tên miền nhóm không được đưa trực tiếp vào ma trận đặc trưng X.

Pipeline ứng dụng bắt đầu từ hai đầu vào. Với ảnh QR PNG hoặc JPEG, bộ giải mã trả một hoặc nhiều URL để người dùng xem trước. Với nhập trực tiếp, URL được lấy từ ô văn bản. Sau kiểm tra cấu trúc, bộ trích tạo 47 đặc trưng URL và XGBoost-A đưa ra điểm. Bộ tải HTML chỉ kết nối HTTP hoặc HTTPS tới đích công khai, giới hạn dữ liệu 2 MiB và kiểm tra chứng chỉ. Nếu nhận HTML phù hợp, bộ trích thêm 23 đặc trưng và XGBoost-B đưa ra kết quả riêng. Khi có chuyển hướng, ứng dụng yêu cầu người dùng kiểm tra URL đích trước khi phân tích lại.

Không có bước truy vấn danh sách phishing đã biết trong quyết định của mô hình. Việc dự đoán dựa trên các đặc trưng số đã học từ dữ liệu gắn nhãn. Nhãn của một lần dùng ứng dụng không tự xuất hiện, nên kết quả dự đoán không được dùng như nhãn mới để huấn luyện lại.

## 5. Đặc trưng và mô hình

Chế độ A dùng 47 cột URL. Chúng mô tả độ dài, thành phần hostname, đường dẫn, tham số truy vấn, dấu câu, tỷ lệ chữ số, mức hỗn loạn ký tự và dấu hiệu như IP, mã Punycode hoặc dịch vụ rút gọn. Ví dụ, no_of_at là số ký tự @ trong URL, url_length là độ dài chuỗi, uses_https cho biết URL dùng HTTPS. Một đặc trưng đơn lẻ không khẳng định website là phishing. Trang hợp lệ cũng có thể chứa @, tham số dài hoặc liên kết rút gọn.

Chế độ B giữ nguyên 47 cột của A và thêm 23 cột từ HTML. Nhóm này gồm số form, ảnh và liên kết; tỷ lệ liên kết rỗng; script từ miền ngoài; thành phần ẩn; tiêu đề thiếu hoặc không khớp; biểu tượng trang; và đích gửi form. Bộ từ điển trong dashboard hiển thị tên kỹ thuật, diễn giải tiếng Việt, mô tả và quy tắc từ Data Dictionary. Một số quy tắc là phép đo theo mã trích gốc; cần đọc cùng mã khi diễn giải giá trị cụ thể.

Random Forest dùng 300 cây, trọng số lớp cân bằng và một lưới nhỏ gồm độ sâu tối đa 12 hoặc không giới hạn, số mẫu tối thiểu ở lá 1 hoặc 3. XGBoost thử độ sâu 3 hoặc 5, 200 hoặc 400 cây, learning rate 0,05, subsample 0,9, colsample_bytree 0,9 và trọng số lớp tính từ train. Đây là ngân sách so sánh có kiểm soát, không phải tìm kiếm siêu tham số tối ưu toàn cục.

Ứng dụng hiện đóng gói XGBoost-A và XGBoost-B. Random Forest còn trong bộ thí nghiệm để đối chứng, không chạy trên giao diện. A và B là hai mô hình khác nhau dùng chung nhãn và 47 cột đầu, không phải một mô hình được bật hoặc tắt HTML tùy ý. Không thể đưa 47 giá trị vào mô hình B vốn được huấn luyện với 70 cột.

## 6. Giao thức đánh giá

Train chỉ dùng để học tham số và các thống kê phụ thuộc dữ liệu. Validation dùng để chọn cấu hình và ngưỡng cắt điểm cho từng mô hình. Ngưỡng được thử từ 0,05 đến 0,95 với bước 0,01, ưu tiên F1 lớp phishing và dùng average precision để phân xử khi cần. Quyết định chọn XGBoost-B cho B được ghi trước khi chạy test. Test dùng để báo kết quả cuối của phiên bản này, không dùng để chỉnh lại ngưỡng.

Precision là tỷ lệ mẫu phishing thật trong các mẫu bị gắn cờ. Recall là tỷ lệ phishing được phát hiện. FPR là số website hợp lệ bị gắn cờ chia cho tổng số website hợp lệ. F1 là trung bình điều hòa của precision và recall. Ma trận nhầm lẫn dùng TN là hợp lệ đúng, FP là hợp lệ bị gắn cờ, FN là phishing bị bỏ sót và TP là phishing được phát hiện.

Đánh giá A và B trên cùng 3.068 mẫu test để so nhóm đặc trưng. Điều này tạo một so sánh có kiểm soát trong bộ dữ liệu. Khi triển khai, B chỉ có điểm nếu trang tải được HTML đáp ứng điều kiện, nên hiệu năng thực tế của toàn hệ thống còn phụ thuộc tỷ lệ bao phủ HTML. Bộ dữ liệu có 118 HTML lớn hơn giới hạn 2 MiB của ứng dụng; đây là một dấu hiệu cần đo bao phủ riêng, không được âm thầm bỏ qua.

## 7. Kết quả và trả lời RQ

### 7.1. RQ1. Tính nhất quán của dữ liệu và đặc trưng

Từ 15.358 mẫu gốc, bước chuẩn bị loại 8 HTML rỗng và 7 URL trùng, giữ 15.343 mẫu. Tập train có 4.889 hợp lệ và 4.318 phishing; validation và test mỗi tập có 1.629 hợp lệ và 1.439 phishing. Ba tập có lần lượt 7.180, 2.397 và 2.398 tên miền đăng ký, không có tên miền đăng ký trùng giữa các tập. Mã mẫu và nhãn không nằm trong ma trận đặc trưng. Hai ngưỡng so độ dài với trung bình lớp phishing được tính từ train rồi giữ cố định. Những kiểm tra này cho phép đọc số đo test mà không có lỗi lộ nhãn từ hai thống kê đó.

Để kiểm tra đường trích đặc trưng, dự án đối chiếu 70 giá trị của 8 mẫu phân tán với bảng CompPhish công bố; cả 8 mẫu khớp. Điểm dự đoán của 8 mẫu test đầu cũng khớp giữa bộ trích trực tiếp và gói mô hình được lưu. Đây là kiểm tra điểm rơi của mã triển khai, chưa phải phép xác minh độc lập toàn bộ 15.343 dòng. Kết luận của RQ1 là phép chia và thứ tự cột có thể truy vết, còn độ đúng tuyệt đối của dữ liệu gốc vẫn phụ thuộc nguồn công bố.

### 7.2. RQ2. Chất lượng phân loại và các loại lỗi

Trên validation, mỗi tổ hợp được chọn cấu hình và ngưỡng riêng trước khi mở test. Bảng sau cho thấy căn cứ chọn mô hình và mức biến động khi chuyển sang test. F1 và FPR của test không được dùng để chọn lại ngưỡng.

| Mô hình | Ngưỡng | F1 validation | FPR validation | F1 test | FPR test |
|---|---:|---:|---:|---:|---:|
| RF-A | 0,45 | 93,29% | 5,89% | 93,04% | 6,94% |
| XGBoost-A | 0,39 | 93,54% | 7,31% | 93,67% | 7,61% |
| RF-B | 0,41 | 95,60% | 4,97% | 95,49% | 4,85% |
| XGBoost-B | 0,40 | 96,36% | 3,50% | 95,96% | 4,05% |

[[FIGURE:f1_fpr.png|Hình 3. F1 và FPR của bốn tổ hợp trên cùng tập test. F1 cao hơn và FPR thấp hơn là mong muốn. Nguồn: reports/experiment_compphish_v2/test_metrics.json.]]

| Mô hình | Cột | Precision | Recall | F1 | FPR | AUROC |
|---|---:|---:|---:|---:|---:|---:|
| RF-A | 47 | 92,28% | 93,82% | 93,04% | 6,94% | 98,11% |
| XGBoost-A | 47 | 91,74% | 95,69% | 93,67% | 7,61% | 98,46% |
| RF-B | 70 | 94,61% | 96,39% | 95,49% | 4,85% | 99,25% |
| XGBoost-B | 70 | 95,46% | 96,46% | 95,96% | 4,05% | 99,32% |

Với Random Forest, thêm 23 đặc trưng HTML làm F1 tăng 2,45 điểm phần trăm và FPR giảm 2,09 điểm. Với XGBoost, F1 tăng 2,28 điểm và FPR giảm 3,56 điểm. Trên 1.629 trang hợp lệ của test, XGBoost-B gắn cờ nhầm 66 trang, ít hơn XGBoost-A 58 trang. Trên 1.439 trang phishing, B bỏ sót 51 trang, ít hơn A 11 trang. HTML giúp cải thiện kết quả trong so sánh có kiểm soát này, nhưng bảng test không cho biết đóng góp riêng của từng cột HTML.

XGBoost-A có F1 cao hơn RF-A 0,63 điểm và bỏ sót ít hơn 27 trang phishing, đổi lại báo nhầm nhiều hơn 11 trang hợp lệ. Trong chế độ B, XGBoost có F1 cao hơn RF 0,47 điểm, báo nhầm ít hơn 13 trang và bỏ sót ít hơn 1 trang. XGBoost-B đã được chọn từ validation vì F1 đạt 96,36%, so với 95,60% của RF-B; test xác nhận cùng thứ tự trên phép chia này. Chênh lệch giữa hai mô hình B không đủ để khẳng định thuật toán nào tốt hơn trên website thu thập ở thời điểm khác.

[[FIGURE:errors.png|Hình 4. Số cảnh báo nhầm và bỏ sót trên 3.068 mẫu test. Nguồn: reports/experiment_compphish_v2/test_metrics.json.]]

| Mô hình | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| RF-A | 1.516 | 113 | 89 | 1.350 |
| XGBoost-A | 1.505 | 124 | 62 | 1.377 |
| RF-B | 1.550 | 79 | 52 | 1.387 |
| XGBoost-B | 1.563 | 66 | 51 | 1.388 |

Ma trận nhầm lẫn cho thấy một trường hợp không thể gói trong một điểm F1. XGBoost-A phát hiện thêm 27 phishing so với RF-A, nhưng đồng thời làm thêm 11 trang hợp lệ bị cảnh báo. Khi sử dụng ứng dụng, cần xem cả FP và FN theo mục tiêu kiểm tra thay vì chỉ chọn hàng có F1 lớn nhất.

### 7.3. RQ3. Hoạt động của luồng QR, URL và HTML

Ứng dụng giải mã ảnh QR mẫu thành https://example.com/ rồi đưa URL đó vào cùng hàm phân tích như URL nhập trực tiếp. Bộ kiểm thử tự động hiện có 11 ca đạt; kiểm tra API riêng xác nhận phản hồi cho JSON lỗi, token không hợp lệ, yêu cầu khác nguồn và đích IP cục bộ. Khi bộ tải HTML bị chặn, A vẫn trả điểm từ URL, còn B để trống kèm trạng thái lỗi. Khi HTML phù hợp, B nhận đủ 70 giá trị và trả kết quả riêng.

Một lần kiểm tra trực tiếp với example.com cho điểm A 0,0197 dưới ngưỡng 0,39 và B 0,0150 dưới ngưỡng 0,40. Đây là bằng chứng luồng chạy được trên một trang minh họa tại thời điểm kiểm tra. Nó không đo tỷ lệ giải mã QR thành công, độ trễ, tỷ lệ lấy được HTML hay hiệu năng phân loại trên tập website mới. Đặc biệt, 118 HTML trong dữ liệu gốc lớn hơn mức giới hạn tải 2 MiB của ứng dụng. RQ3 được trả lời về chức năng và cách báo thiếu B; độ bao phủ vận hành của B vẫn cần nghiên cứu riêng.

### 7.4. RQ4. Giải thích kết quả và giới hạn diễn giải

Với mỗi dự đoán, bộ suy luận tính đóng góp TreeSHAP theo thang log-odds và chọn năm đặc trưng có trị tuyệt đối lớn nhất. Kiểm tra trong mã xác nhận tổng các đóng góp, kể cả giá trị nền, khớp raw margin của mô hình với sai số dưới 0,0001. Dashboard hiển thị tên, giá trị trích xuất và đóng góp có dấu. Giá trị dương đẩy điểm về lớp phishing; giá trị âm đẩy về lớp hợp lệ. Từ điển 70 đặc trưng giúp người dùng xem ý nghĩa và quy tắc của giá trị đầu vào.

Ở ví dụ example.com, ba đóng góp đứng đầu của A gồm độ dài URL âm 1,47, độ dài tên miền âm 0,71 và entropy URL âm 0,55 log-odds. Với B, độ dài URL âm 1,64 và mức không khớp tiêu đề với tên miền âm 0,95 làm giảm điểm; số liên kết ngoài dương 0,54 làm tăng điểm. Các số này mô tả cách mô hình xử lý đúng mẫu đó, không chứng minh nguyên nhân một website an toàn hoặc nguy hiểm. Điểm 0,80 cũng không đồng nghĩa 80% xác suất lừa đảo khi chưa hiệu chỉnh xác suất và kiểm định trên dữ liệu mới. RQ4 được đáp ứng ở khả năng truy vết phép tính; mức độ người dùng hiểu và sử dụng đúng giải thích chưa được đánh giá bằng nghiên cứu người dùng.

## 8. Ứng dụng và giao diện quản lý

Ứng dụng chạy trên máy cục bộ tại 127.0.0.1. Dashboard sáng gồm tổng quan, phân tích liên kết, lịch sử kiểm tra và từ điển đặc trưng. Mục tổng quan tách số lượt người dùng đã kiểm tra khỏi biểu đồ F1, precision, recall và FPR lấy từ test CompPhish. Cách tách này tránh hiểu nhầm một bộ đếm sử dụng là bằng chứng mô hình chính xác hơn.

Màn hình phân tích đưa A và B ra hai thẻ riêng. Mỗi thẻ nêu điểm, ngưỡng và kết luận theo ngưỡng. Bảng đối chiếu ghi số cột và kết quả hai mô hình. Năm đặc trưng SHAP có thể dẫn tới mục từ điển tương ứng. Nếu B không chạy, giao diện nêu lỗi tải HTML hoặc chuyển hướng; người dùng có thể xem URL đích trước khi yêu cầu phân tích mới.

Lịch sử dùng SQLite trên máy, lưu tối đa 1.000 lượt và hiển thị 50 lượt gần nhất. Một bản ghi chỉ chứa thời gian, tên miền, kênh URL hoặc QR, điểm và nhãn A/B, trạng thái HTML. Không lưu đường dẫn, truy vấn, thông tin đăng nhập hay HTML. Người dùng có thể lọc theo tên miền và chủ động xóa lịch sử qua hộp xác nhận. Các thống kê lịch sử chỉ phản ánh việc dùng ứng dụng trên máy, không phải tỷ lệ phishing ngoài thực tế.

Máy chủ giới hạn ảnh QR ở 5 MiB, thân yêu cầu JSON ở 64 KiB và HTML ở 2 MiB. Bộ tải chỉ cho HTTP/HTTPS tới IP công khai và kiểm tra chứng chỉ. Các hạn chế này cũng khiến một số website không có kết quả B. Hệ thống chọn trả lời rõ lý do thay vì dùng HTML giả hoặc điền giá trị thiếu vào B.

## 9. Giới hạn, rủi ro suy luận và công việc tiếp theo

Kết quả CompPhish là đánh giá một lần trên một bộ dữ liệu và một phép chia theo tên miền. Nhãn lấy từ nguồn công bố; dự án chưa xác minh thủ công toàn bộ. Website phishing thay đổi theo thời gian, và nguồn hợp lệ DataForSEO Top-1000 có thể tạo khác biệt phân bố so với website người dùng kiểm tra. Vì thế điểm test không được coi là bảo đảm hiệu năng trên URL mới.

Chế độ B có điều kiện thực thi. HTML bị chặn, trang chuyển hướng, CAPTCHA, nội dung do JavaScript dựng hoặc HTML vượt giới hạn sẽ làm B thiếu. Tỷ lệ bao phủ B trên URL thực tế, độ trễ từ nhập đến kết quả và số ca lỗi theo từng loại chưa được đo bằng một tập độc lập đủ lớn. Đây là bước đánh giá cần làm trước khi phát biểu chất lượng vận hành.

Để đánh giá tiếp, cần đóng băng mô hình hiện tại, thu một tập URL và HTML mới theo thời gian với nhãn được xác minh độc lập, ghi cả trường hợp không tải được HTML, rồi báo riêng F1/FPR của A, B trên phần B có dữ liệu và hiệu quả toàn luồng. Với QR, cần thêm bộ ảnh có các mức độ khó đọc và nhãn URL đích để đo tỷ lệ giải mã thành công. Nếu dữ liệu mới cho thấy suy giảm, huấn luyện lại thành phiên bản riêng, chọn ngưỡng trên validation mới và giữ một test mới chưa xem.

## 10. Kết luận

Phép chia theo tên miền, thứ tự 47/70 cột và hai thống kê chỉ học từ train đã được ghi lại để tái lập thí nghiệm. Trên test CompPhish 3.068 mẫu, thêm HTML làm F1 tăng và FPR giảm trong cả hai họ mô hình. XGBoost-B được chọn từ validation và đạt F1 95,96%, FPR 4,05% trên test; mức này tương ứng 66 trang hợp lệ bị cảnh báo nhầm và 51 trang phishing bị bỏ sót. Các chỉ số phản ánh tập test đã cho, không phải một cam kết về website mới.

Ứng dụng đã có hai cách nhập là ảnh QR và URL trực tiếp, cùng một đường xử lý sau khi có URL. Khi tải được HTML, A và B hiện riêng; khi thiếu HTML, A vẫn hoạt động và B báo nguyên nhân. TreeSHAP cho phép truy vết đóng góp của đặc trưng vào từng điểm, nhưng chưa có đánh giá người dùng về khả năng hiểu giải thích. Phần chưa hoàn thành là đo tỷ lệ giải mã QR, độ bao phủ HTML và chất lượng phân loại trên tập website mới có nhãn được xác minh.

## Phụ lục A. Tệp và lệnh tái lập

| Vai trò | Tệp hoặc lệnh |
|---|---|
| Dữ liệu và đặc trưng | data/raw/CompPhish; data/processed/compphish/all_features.csv; data/processed/compphish/preparation.json |
| Chia tập, chọn và đánh giá | scripts/train_compphish.py; reports/experiment_compphish_v2/selection_before_test.json; reports/experiment_compphish_v2/test_metrics.json |
| Mô hình ứng dụng | models/app_compphish_v2/manifest.json; model_A.json; model_B.json |
| Dự đoán và giao diện | src/app/compphish_predictor.py; src/app/services.py; src/app/web.py; src/app/static |
| Khởi chạy | python scripts/run_web.py --port 8768 |
| Kiểm thử | python -m unittest discover -s tests -q |

## Tài liệu tham khảo

APWG. Phishing Activity Trends Report, 4th Quarter 2025. https://docs.apwg.org/reports/apwg_trends_report_q4_2025.pdf

Canadian Centre for Cyber Security. Security considerations for QR codes, ITSAP.00.141. https://www.cyber.gc.ca/en/guidance/security-considerations-qr-codes-itsap00141

Goenka, Richa. CompPhish, Mendeley Data, Version 4, 2026. DOI 10.17632/fmbs4kp9wz.4. https://data.mendeley.com/datasets/fmbs4kp9wz/4

Goenka, Richa, Meenu Chawla và Namita Tiwari. CompPhish: A comprehensive dataset for diversified phishing detection. Data in Brief, 2026. DOI 10.1016/j.dib.2026.113219. https://doi.org/10.1016/j.dib.2026.113219

Nguồn số liệu nội bộ: data/processed/compphish/preparation.json; reports/experiment_compphish_v2/selection_before_test.json; reports/experiment_compphish_v2/test_metrics.json. Các kết quả này được tạo từ mã và dữ liệu trong dự án, không phải chỉ số do nguồn bên ngoài công bố.
