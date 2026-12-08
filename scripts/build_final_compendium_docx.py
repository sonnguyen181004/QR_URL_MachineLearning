"""Build the final Vietnamese concepts, implementation, and results guide."""
import json
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/tong-hop-cuoi-cung-qr-url-html-phishing.docx"
FIG = ROOT / "reports/figures"
METRICS = json.loads((ROOT / "reports/experiment_compphish_v2/test_metrics.json").read_text(encoding="utf-8"))
FEATURES = json.loads((ROOT / "src/app/static/features.json").read_text(encoding="utf-8"))
assert len(FEATURES) == 70
assert sum(item["group"] == "URL" for item in FEATURES) == 47

TOC_TITLES = [
    "Tóm tắt và cách đọc tài liệu",
    "1. Mục đích, phạm vi và sản phẩm",
    "2. URL là gì và gồm những phần nào",
    "3. HTML là gì và mô hình đọc gì từ trang",
    "4. Phishing, mã QR và nhãn dữ liệu",
    "5. Bộ dữ liệu CompPhish v4",
    "6. Đặc trưng dùng để học",
    "7. Pipeline nghiên cứu và pipeline ứng dụng",
    "8. Mô hình, ngưỡng và giải thích SHAP",
    "9. Cách đánh giá và đọc ma trận lỗi",
    "10. Kết quả thực nghiệm",
    "11. Bốn câu hỏi nghiên cứu và câu trả lời",
    "12. Dashboard và cách sử dụng",
    "13. Giới hạn và hướng phát triển",
    "14. Cấu trúc dự án và tái lập",
    "Phụ lục. Danh mục 70 đặc trưng",
    "Tài liệu tham khảo",
]
TOC_PAGES = [3, 3, 3, 4, 4, 5, 5, 6, 7, 7, 7, 9, 9, 9, 9, 11, 12]
assert len(TOC_PAGES) == len(TOC_TITLES)

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
section.top_margin, section.bottom_margin = Cm(2.2), Cm(2.0)
section.left_margin, section.right_margin = Cm(2.6), Cm(2.2)
section.header_distance, section.footer_distance = Cm(1.0), Cm(1.0)

styles = doc.styles
for name in ("Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Caption"):
    style = styles[name]
    style.font.name = "Times New Roman"
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal = styles["Normal"]
normal.font.size = Pt(11.5)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15
for name, size in (("Heading 1", 15), ("Heading 2", 12.5)):
    style = styles[name]
    style.font.size = Pt(size)
    style.font.bold = True
    style.paragraph_format.space_before = Pt(11)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.keep_with_next = True
styles["Title"].font.size = Pt(20)
styles["Title"].font.bold = True
styles["Caption"].font.size = Pt(9.5)
styles["Caption"].font.italic = True
for border in styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
    border.set(qn("w:val"), "nil")
code_style = styles.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
code_style.font.name = "Consolas"
code_style.font.size = Pt(9.5)
code_style.font.color.rgb = RGBColor(0, 0, 0)
code_style.paragraph_format.space_after = Pt(4)
reference_style = styles.add_style("Reference", WD_STYLE_TYPE.PARAGRAPH)
reference_style.font.name = "Times New Roman"
reference_style.font.size = Pt(9)
reference_style.font.color.rgb = RGBColor(0, 0, 0)
reference_style.paragraph_format.space_after = Pt(2)
reference_style.paragraph_format.line_spacing = 1.0

header = section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
header.add_run("TỔNG HỢP ĐỀ TÀI  |  QR, URL VÀ HTML").font.size = Pt(8)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run("Tổng hợp cuối cùng  |  Trang ")
page_field = OxmlElement("w:fldSimple")
page_field.set(qn("w:instr"), "PAGE")
footer._p.append(page_field)
for paragraph in (header, footer):
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.font.size = Pt(8)

def H(text, level=1):
    return doc.add_heading(text, level=level)

def P(text):
    return doc.add_paragraph(text)

def B(text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    return p

def C(text):
    return doc.add_paragraph(text, style="Code")

def T(headers, rows, widths=None, font_size=9.3):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    if widths is None:
        widths = [16.0 / len(headers)] * len(headers)
    for column, width in zip(table.columns, widths):
        column.width = Cm(width)
    for i, value in enumerate(headers):
        table.rows[0].cells[i].text = str(value)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    for row_index, row in enumerate(table.rows):
        trpr = row._tr.get_or_add_trPr()
        no_split = OxmlElement("w:cantSplit")
        trpr.append(no_split)
        if row_index == 0:
            repeat = OxmlElement("w:tblHeader")
            repeat.set(qn("w:val"), "true")
            trpr.append(repeat)
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.line_spacing = 1.05
                if row_index == 0:
                    p.paragraph_format.keep_with_next = True
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = RGBColor(0, 0, 0)
                    if row_index == 0:
                        run.font.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table

def F(filename, caption, width=15.7):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / filename), width=Cm(width))
    cap = doc.add_paragraph(caption, style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER

def hyperlink(paragraph, label, url):
    part = paragraph.part
    rid = part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    element = OxmlElement("w:hyperlink")
    element.set(qn("r:id"), rid)
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    element.append(run)
    paragraph._p.append(element)

# Cover and contents.
cover = doc.add_paragraph()
cover.paragraph_format.space_before = Pt(100)
cover.add_run("TÀI LIỆU TỔNG HỢP CUỐI CÙNG").bold = True
title = doc.add_paragraph(style="Title")
title.text = "Phát hiện website phishing từ URL và HTML, hỗ trợ đầu vào mã QR"
title.paragraph_format.space_before = Pt(20)
sub = P("Khái niệm nền tảng, dữ liệu, pipeline, mô hình, kết quả và cách sử dụng")
sub.runs[0].bold = True
sub.runs[0].font.size = Pt(13)
P("Phiên bản dự án: CompPhish v4 và gói mô hình ứng dụng 2.0.0")
P("Cập nhật: 08/12/2026")
P("Phạm vi: ứng dụng web cục bộ trên máy tính")
doc.add_page_break()
H("Mục lục")
T(["Phần", "Trang"], list(zip(TOC_TITLES, TOC_PAGES)), [14.4, 1.6], 10.0)
doc.add_page_break()

H(TOC_TITLES[0])
P("Đề tài xây một ứng dụng cho người dùng kiểm tra liên kết trước khi truy cập. Người dùng có thể nhập URL hoặc tải ảnh QR. Ứng dụng giải mã QR thành URL, tính các đặc trưng của địa chỉ và, nếu lấy được mã HTML, tính thêm đặc trưng của trang. Hai mô hình XGBoost trả kết quả riêng cho chế độ chỉ URL và chế độ URL cùng HTML.")
P("Tài liệu bắt đầu bằng khái niệm URL và HTML, sau đó giải thích dữ liệu huấn luyện, pipeline, kết quả và giới hạn. Các con số thực nghiệm lấy từ tệp test_metrics.json của dự án. Kết quả trên một tập test không phải lời bảo đảm rằng mọi website mới sẽ được phân loại đúng.")
T(["Điều cần nhớ", "Giải thích ngắn"], [
    ("QR", "Phương thức đưa URL vào ứng dụng; ảnh QR không phải đặc trưng học máy."),
    ("A", "XGBoost-A nhận 47 đặc trưng URL và luôn được thử trước."),
    ("B", "XGBoost-B nhận đủ 70 đặc trưng URL và HTML khi có HTML phù hợp."),
    ("Điểm mô hình", "Giá trị dùng so với ngưỡng đã chọn; chưa được kiểm định là xác suất rủi ro ngoài thực tế."),
], [3.1, 12.9])

H(TOC_TITLES[1])
P("Vấn đề sử dụng là URL trong ảnh QR thường không hiện rõ trước khi quét, còn URL nhập trực tiếp cũng có thể khó đọc. Một công cụ kiểm tra cần hiển thị địa chỉ sẽ phân tích, trả kết quả có căn cứ và báo rõ khi không thể lấy HTML. Người dùng vẫn là người quyết định có mở website hay không.")
P("Sản phẩm hiện có là dashboard chạy tại 127.0.0.1, hai mô hình ứng dụng, bộ trích 70 đặc trưng, ảnh QR mẫu, báo cáo thực nghiệm và từ điển đặc trưng. Nghiên cứu so sánh thêm Random Forest để đánh giá ảnh hưởng của thuật toán và của nhóm HTML.")
P("Phạm vi là website được nhận diện từ URL và HTML tĩnh tải qua HTTP hoặc HTTPS. Hệ thống không chạy JavaScript của trang đích, không phân tích ảnh chụp giao diện và không tự học lại từ một dự đoán chưa có nhãn xác minh.")

H(TOC_TITLES[2])
P("URL là Uniform Resource Locator, chuỗi chỉ vị trí một tài nguyên và cách truy cập nó. Ví dụ dưới đây chỉ dùng tên miền minh họa. Cấu trúc URL được giải thích theo các thuộc tính protocol, hostname, port, pathname, search và hash trong tài liệu MDN [1].")
C("https://accounts.example.com:443/login?next=%2Fhome#help")
T(["Thành phần", "Giá trị trong ví dụ", "Vai trò"], [
    ("Scheme", "https", "Cách truy cập tài nguyên; HTTPS dùng kết nối có mã hóa."),
    ("Hostname", "accounts.example.com", "Tên máy chủ mà trình duyệt sẽ kết nối."),
    ("Tên miền phụ", "accounts", "Phần đứng trước tên miền đăng ký."),
    ("Tên miền đăng ký", "example.com", "Tên miền dùng làm khóa nhóm khi chia dữ liệu dự án."),
    ("Đuôi miền", ".com", "Một phần của hệ thống tên miền; tự nó không xác nhận an toàn."),
    ("Port", "443", "Cổng kết nối được viết tường minh trong ví dụ."),
    ("Path", "/login", "Đường dẫn tài nguyên trên máy chủ."),
    ("Query", "next=%2Fhome", "Tham số sau dấu hỏi; có thể chứa giá trị mã hóa phần trăm."),
    ("Fragment", "help", "Phần sau dấu thăng, thường được xử lý ở phía trình duyệt."),
], [3.0, 4.9, 8.1], 9.0)
P("Host là hostname cùng cổng nếu cổng được viết trong URL. Hostname không phải toàn bộ URL. Với chuỗi có ký tự @ như https://login.example.com@example.net/, hostname thực là example.net; phần đứng trước @ thuộc vùng thông tin người dùng của URL. Vì vậy một ký tự lạ không được tự động xem là nhãn phishing, nhưng cần đọc đúng vị trí tên miền.")
P("HTTPS cho biết cách kết nối được bảo vệ bằng TLS khi chứng chỉ hợp lệ. Nó không chứng minh chủ website đáng tin. Trong dự án, các thuộc tính như độ dài URL, số tên miền phụ, ký tự đặc biệt, số tham số và mức hỗn loạn ký tự được chuyển thành các giá trị số để mô hình học. Không có một ký tự hay đặc trưng đơn lẻ nào đủ để kết luận phishing.")

H(TOC_TITLES[3])
P("HTML là HyperText Markup Language, ngôn ngữ đánh dấu cấu trúc nội dung trang web. Một tài liệu HTML gồm các phần tử như title, a, img và form; thuộc tính của phần tử mô tả liên kết, nguồn ảnh hoặc nơi gửi dữ liệu. HTML không phải ảnh chụp giao diện và cũng không đồng nghĩa với JavaScript [2].")
C("<html><head><title>Trang ví dụ</title></head>")
C("<body><a href=\"/help\">Trợ giúp</a>")
C("<form action=\"/signin\"><input name=\"account\"></form></body></html>")
P("Trong ví dụ, title cho biết tiêu đề, a chứa liên kết, form chứa ô nhập và action cho biết nơi biểu mẫu gửi dữ liệu [3]. Mô hình B có thể dùng số liên kết, liên kết ngoài, form, script, tiêu đề, favicon hoặc thành phần ẩn. Trang không có form đăng nhập vẫn tạo được nhiều đặc trưng HTML và vẫn có thể được B phân tích.")
P("HTML ứng dụng nhận là phản hồi tải được tại thời điểm kiểm tra. Trang dựng nội dung bằng JavaScript sau khi tải, yêu cầu đăng nhập, chuyển hướng hoặc chặn bot có thể làm phản hồi thiếu phần người dùng nhìn thấy. Khi HTML không đủ điều kiện, B không dự đoán; A vẫn có thể dùng URL.")

H(TOC_TITLES[4])
P("Phishing là hành vi dùng trang hoặc liên kết nhằm đánh lừa người truy cập, thường để lấy thông tin hoặc dẫn họ đến một thao tác không mong muốn. Trong thí nghiệm, nhãn 1 là phishing và nhãn 0 là hợp lệ theo bộ dữ liệu CompPhish [4]. Nhãn phục vụ huấn luyện và đánh giá; ứng dụng không biết nhãn thật của một URL mới chỉ bằng cách người dùng nhập nó.")
P("Mã QR là cách mã hóa dữ liệu để máy quét đọc. QR có thể chứa URL, nhưng bản thân hình QR không nói trang đích hợp lệ hay phishing. Ứng dụng đọc URL từ ảnh PNG hoặc JPEG, hiển thị địa chỉ để kiểm tra rồi đưa qua cùng pipeline với URL nhập tay. Chất lượng giải mã QR và chất lượng phân loại URL là hai phép đo khác nhau.")
T(["Khái niệm", "Ý nghĩa trong đề tài"], [
    ("Mẫu dữ liệu", "Một URL, HTML tương ứng khi có, nhãn và các đặc trưng đã trích."),
    ("Nhãn", "Giá trị chuẩn dùng để so dự đoán trong train, validation và test."),
    ("Dự đoán", "Kết luận của mô hình theo điểm và ngưỡng, có thể đúng hoặc sai."),
    ("Đặc trưng", "Giá trị số mô tả một khía cạnh của URL hoặc HTML."),
], [3.2, 12.8])

H(TOC_TITLES[5])
P("CompPhish v4 do Richa Goenka công bố, gồm 15.358 mẫu có URL và HTML tương ứng: 7.204 phishing và 8.154 hợp lệ. URL phishing được lấy từ PhishTank và OpenPhish; mẫu hợp lệ dựa trên DataForSEO Top-1000 theo mô tả của tác giả [4, 5]. Dự án dùng lại dữ liệu công bố và không nhận là đã tự thu thập các URL đó.")
P("Bản thí nghiệm loại 8 mẫu HTML rỗng và 7 URL trùng, còn 15.343 mẫu, gồm 7.196 phishing và 8.147 hợp lệ. Mã mẫu liên kết URL với tệp HTML trong All_HTML.zip. Bảng all_features.csv chứa URL, nhãn và 70 cột đã trích; URL và nhãn không đi trực tiếp vào ma trận X của mô hình.")
F("dataset_split.png", "Hình 1. Phân bố train, validation và test. Nguồn: test_metrics.json của dự án.")
T(["Tập", "Hợp lệ", "Phishing", "Tổng", "Tên miền đăng ký"], [
    ("Train", "4.889", "4.318", "9.207", "7.180"),
    ("Validation", "1.629", "1.439", "3.068", "2.397"),
    ("Test", "1.629", "1.439", "3.068", "2.398"),
], [3.0, 2.7, 2.7, 2.5, 5.1])
P("Các tập được chia theo tên miền đăng ký để một tên miền không nằm đồng thời trong train và test. Train học tham số; validation chọn cấu hình và ngưỡng; test chỉ dùng đánh giá cuối. Hai đặc trưng so độ dài với trung bình của lớp phishing được tính lại chỉ từ train rồi cố định cho các tập còn lại. Cách này tránh để thống kê của test đi vào quá trình chuẩn bị.")
P("Tệp gốc All_HTML.zip có dung lượng khoảng 726 MB theo đơn vị thập phân, đã là ZIP và được lưu trên GitHub qua Git LFS. Script prepare_compphish.py đọc trực tiếp ZIP. Bản dữ liệu hợp lệ của tác giả, thời điểm thu thập và cách chọn trang hợp lệ có thể khác phân bố website người dùng gặp sau này.")

H(TOC_TITLES[6])
P("Chế độ A dùng 47 đặc trưng URL. Chúng mô tả tên miền, độ dài, dấu câu, chữ số, tham số, dịch vụ rút gọn và dấu hiệu giống thương hiệu. Chế độ B giữ 47 giá trị đó và bổ sung 23 đặc trưng của HTML. Mỗi cột có thứ tự cố định trong manifest; đưa 47 giá trị vào mô hình đã học 70 cột sẽ sai cấu trúc đầu vào.")
T(["Nhóm", "Ví dụ", "Ý nghĩa"], [
    ("URL, cấu trúc", "url_length, domain_length", "Độ dài URL hoặc tên miền."),
    ("URL, ký tự", "no_of_at, numeric_proportion", "Số ký tự @ và tỷ lệ chữ số."),
    ("URL, thương hiệu", "brand_typo_dom", "Mức giống một thương hiệu nhưng sai chính tả theo bộ trích."),
    ("URL, truy vấn", "num_query_params", "Số tham số trong phần query."),
    ("HTML, liên kết", "no_of_external_links", "Số liên kết trỏ ra miền ngoài."),
    ("HTML, biểu mẫu", "no_of_forms, form_action_external", "Số form và dấu hiệu đích gửi ra miền ngoài."),
    ("HTML, tiêu đề", "has_missing_title", "Trang thiếu phần tử title theo mã trích."),
], [3.1, 5.2, 7.7], 9.0)
P("Đặc trưng không phải quy tắc cứng. Một website hợp lệ có thể có @ trong URL, nhiều liên kết ngoài hoặc không có form. Mô hình học cách nhiều giá trị phối hợp với nhau trong dữ liệu có nhãn. Phụ lục liệt kê đủ 70 tên cột và diễn giải ngắn; quy tắc gốc chi tiết có trong từ điển đặc trưng của dashboard.")

H(TOC_TITLES[7])
H("7.1. Pipeline dữ liệu và huấn luyện", 2)
T(["Bước", "Đầu vào", "Đầu ra và kiểm tra"], [
    ("1. Nạp", "Mapping_File.xlsx, All_HTML.zip, bảng 70 cột", "Ghép URL, HTML, nhãn bằng serial_number."),
    ("2. Làm sạch", "15.358 mẫu gốc", "Loại 8 HTML rỗng và 7 URL trùng; còn 15.343."),
    ("3. Chia tập", "URL, nhãn, tên miền đăng ký", "Train 9.207, validation 3.068, test 3.068."),
    ("4. Chuẩn bị", "Các cột URL và HTML", "Tính hai trung bình phụ thuộc phishing chỉ từ train."),
    ("5. Huấn luyện", "X_A gồm 47 cột; X_B gồm 70 cột", "RF-A, XGBoost-A, RF-B, XGBoost-B."),
    ("6. Chọn", "Điểm trên validation", "Chọn cấu hình và ngưỡng trước khi xem test."),
    ("7. Đánh giá", "Test chưa dùng để chọn", "Lưu precision, recall, F1, FPR và ma trận lỗi."),
], [2.4, 5.0, 8.6], 9.0)
H("7.2. Pipeline khi người dùng kiểm tra liên kết", 2)
F("pipeline.png", "Hình 2. Luồng URL hoặc QR, hai chế độ A và B. Sơ đồ đen trắng của dự án.")
P("Người dùng nhập URL hoặc tải ảnh QR. Ảnh được giải mã, URL đích được hiển thị và kiểm tra cấu trúc. Bộ trích tạo 47 đặc trưng để XGBoost-A chấm điểm. Ứng dụng thử tải HTML với giới hạn 2 MiB, kiểm tra chứng chỉ và đích IP công khai. Khi có HTML phù hợp, 23 cột bổ sung được tính và XGBoost-B chạy với đủ 70 cột. Nếu không có HTML, B báo lý do chưa chạy.")
P("Điểm A và B được so với ngưỡng riêng rồi đưa lên dashboard cùng các đóng góp SHAP. QR chỉ đổi cách lấy URL đầu vào. Không có bước tra danh sách phishing đã biết trong quyết định của hai mô hình. Ứng dụng không lấy dự đoán của chính nó làm nhãn để tự huấn luyện lại.")

H(TOC_TITLES[8])
P("Random Forest tạo nhiều cây quyết định và tổng hợp kết quả. XGBoost xây các cây theo quá trình tăng cường để giảm lỗi dần. Trong đề tài, mỗi thuật toán được thử ở A và B để tách sự khác nhau do thuật toán khỏi sự khác nhau do thêm HTML. Lưới cấu hình được giới hạn; kết quả không khẳng định đây là tham số tối ưu cho mọi dữ liệu.")
P("Điểm mô hình được so với ngưỡng lấy từ validation. Ứng dụng dùng ngưỡng 0,39 cho XGBoost-A và 0,40 cho XGBoost-B. Điểm vượt hoặc bằng ngưỡng được gắn cờ phishing. Điểm này chưa được hiệu chỉnh và xác minh thành xác suất rủi ro thực tế, nên 0,80 không được đọc thành kết luận có 80% khả năng website lừa đảo.")
P("TreeSHAP phân rã điểm thô của XGBoost thành giá trị nền và đóng góp của từng đặc trưng. Đóng góp dương làm tăng điểm về phía phishing, âm làm giảm điểm. Dashboard nêu năm đặc trưng có ảnh hưởng tuyệt đối lớn nhất, giá trị trích xuất và số đóng góp theo log-odds. SHAP giải thích phép tính của mô hình trên một mẫu, không chứng minh nguyên nhân thực tế của một website.")

H(TOC_TITLES[9])
T(["Ký hiệu", "Tên", "Cách hiểu"], [
    ("TP", "Phát hiện đúng", "Website phishing được gắn cờ phishing."),
    ("TN", "Nhận đúng hợp lệ", "Website hợp lệ không bị gắn cờ."),
    ("FP", "Cảnh báo nhầm", "Website hợp lệ bị gắn cờ phishing."),
    ("FN", "Bỏ sót", "Website phishing bị coi là hợp lệ."),
], [2.0, 4.0, 10.0])
P("Precision là TP chia tổng TP và FP: trong số website bị cảnh báo, bao nhiêu thật sự là phishing. Recall là TP chia tổng TP và FN: trong số website phishing, bao nhiêu được phát hiện. FPR là FP chia tổng FP và TN: tỷ lệ website hợp lệ bị cảnh báo nhầm. F1 là trung bình điều hòa của precision và recall. AUROC mô tả khả năng xếp điểm giữa hai lớp qua nhiều ngưỡng; nó không thay thế số FP và FN tại ngưỡng đang dùng.")
P("Một kết quả F1 cao vẫn có thể đi cùng nhiều báo nhầm hoặc bỏ sót. Trong ứng dụng cảnh báo, cần đọc ma trận lỗi và ngưỡng cùng với F1. Các chỉ số dưới đây dùng nhãn lớp phishing làm lớp dương.")

H(TOC_TITLES[10])
P("Bốn mô hình được đánh giá trên cùng 3.068 mẫu test. Bảng dưới báo các chỉ số tại ngưỡng đã chọn từ validation. RF là Random Forest; nhánh A chỉ dùng URL, nhánh B dùng URL và HTML.")
T(["Mô hình", "Ngưỡng", "Precision", "Recall", "F1", "FPR", "AUROC"], [
    ("RF-A", "0,45", "92,28%", "93,82%", "93,04%", "6,94%", "98,11%"),
    ("XGBoost-A", "0,39", "91,74%", "95,69%", "93,67%", "7,61%", "98,46%"),
    ("RF-B", "0,41", "94,61%", "96,39%", "95,49%", "4,85%", "99,25%"),
    ("XGBoost-B", "0,40", "95,46%", "96,46%", "95,96%", "4,05%", "99,32%"),
], [3.0, 1.8, 2.3, 2.1, 2.1, 2.1, 2.6], 9.0)
F("f1_fpr.png", "Hình 3. F1 và FPR của bốn mô hình trên tập test CompPhish.")
T(["Mô hình", "TN", "FP", "FN", "TP"], [
    ("RF-A", "1.516", "113", "89", "1.350"),
    ("XGBoost-A", "1.505", "124", "62", "1.377"),
    ("RF-B", "1.550", "79", "52", "1.387"),
    ("XGBoost-B", "1.563", "66", "51", "1.388"),
], [4.0, 3.0, 3.0, 3.0, 3.0])
P("Khi XGBoost chuyển từ A sang B, F1 tăng khoảng 2,28 điểm phần trăm và FPR giảm 3,56 điểm. Số báo nhầm giảm từ 124 xuống 66; số phishing bị bỏ sót giảm từ 62 xuống 51. Với Random Forest, F1 tăng từ 93,04% lên 95,49% và FPR giảm từ 6,94% xuống 4,85%. Trên cùng dữ liệu có đủ HTML, nhóm đặc trưng HTML bổ sung thông tin hữu ích cho cả hai họ mô hình.")
P("Ở A, XGBoost bỏ sót ít hơn RF 27 mẫu nhưng báo nhầm nhiều hơn 11 mẫu. Ở B, XGBoost có F1 cao hơn RF khoảng 0,47 điểm và báo nhầm ít hơn 13 mẫu. XGBoost-B được chọn từ validation, nơi F1 đạt 96,36%, so với 95,60% của RF-B. Kết quả test xác nhận lựa chọn này trong phép chia hiện tại. Chênh lệch không đủ để kết luận XGBoost luôn tốt hơn trên một tập website mới.")
F("errors.png", "Hình 4. Số cảnh báo nhầm và bỏ sót trên 3.068 mẫu test.")

H(TOC_TITLES[11])
T(["RQ", "Câu trả lời theo bằng chứng hiện có"], [
    ("RQ1. Dữ liệu có nhất quán và tái lập được không?", "15.343 mẫu sau làm sạch; chia theo tên miền; hai thống kê phụ thuộc nhãn chỉ lấy từ train. Đã đối chiếu 70 giá trị trên 8 mẫu và điểm dự đoán trên 8 mẫu test. Chưa xác minh thủ công toàn bộ dữ liệu gốc."),
    ("RQ2. HTML và thuật toán thay đổi chất lượng ra sao?", "Trên test CompPhish, B có F1 cao hơn và FPR thấp hơn A ở cả RF và XGBoost. XGBoost-B đứng đầu theo F1 nhưng vẫn có 66 FP và 51 FN."),
    ("RQ3. URL và QR có chạy được khi thiếu HTML không?", "Hai cách nhập dùng chung đường phân tích sau khi có URL. A vẫn cho điểm khi B không có HTML; B báo trạng thái thiếu. Chưa đo tỷ lệ giải mã QR, độ trễ và bao phủ HTML trên tập website mới."),
    ("RQ4. Người dùng kiểm tra được căn cứ kết quả không?", "Dashboard hiển thị đặc trưng và đóng góp TreeSHAP; tổng đóng góp được kiểm tra khớp điểm thô. Chưa có nghiên cứu người dùng để đo mức hiểu và quyết định đúng."),
], [6.1, 9.9], 8.8)

H(TOC_TITLES[12])
P("Dashboard có phần tổng quan, phân tích liên kết, lịch sử kiểm tra và từ điển đặc trưng. Ở phần phân tích, người dùng nhập URL hoặc tải PNG/JPEG có QR, xem URL giải mã rồi chạy. Hai thẻ A/B hiển thị điểm, ngưỡng và kết luận riêng. Bảng đối chiếu và biểu đồ SHAP cho biết cột nào góp nhiều vào điểm; từ điển giải thích tên kỹ thuật của 70 cột.")
P("Nếu HTML không lấy được vì chứng chỉ, chuyển hướng, giới hạn kích thước, nội dung không phù hợp hoặc đích không được phép, B báo nguyên nhân. Trạng thái này không đồng nghĩa website phishing hay an toàn. Lịch sử trên máy chỉ lưu thời gian, tên miền, nguồn URL/QR, điểm và trạng thái; không lưu toàn URL hay HTML. Người dùng có thể xóa lịch sử trong giao diện.")
P("Thử chức năng bằng URL https://example.com/ hoặc ảnh QR mẫu của dự án. Một lần kiểm tra đã cho điểm A 0,0197 và B 0,0150, đều dưới ngưỡng. Đây chỉ là minh họa luồng chạy trên một website; không phải kết quả đánh giá mô hình ngoài tập test.")

H(TOC_TITLES[13])
P("Kết quả CompPhish có thể giảm trên website mới do phishing thay đổi, nguồn trang hợp lệ trong dữ liệu gốc khác website thường gặp và cách thu thập HTML khác cách ứng dụng tải lúc chạy. B chỉ có điểm trên phần URL mà bộ tải lấy được HTML. Dữ liệu hiện chưa cung cấp phép đo bao phủ B trong sử dụng thực tế; có 118 HTML của bộ nguồn lớn hơn giới hạn tải 2 MiB đang dùng.")
P("Bước tiếp theo có giá trị nhất là giữ nguyên phiên bản mô hình hiện tại, thu một tập URL mới theo thời gian với nhãn được xác minh và ghi cả lý do thiếu HTML. Đánh giá A trên toàn bộ URL, B trên phần có HTML, tỷ lệ bao phủ B, FP/FN và độ trễ. Tạo riêng bộ ảnh QR ở nhiều chất lượng để đo tỷ lệ giải mã đúng URL. Chỉ huấn luyện lại khi có nhãn mới được xác minh; không tự học từ dự đoán của ứng dụng.")

H(TOC_TITLES[14])
T(["Thư mục", "Nội dung chính"], [
    ("data/raw/CompPhish", "Dữ liệu gốc, gồm All_HTML.zip qua Git LFS."),
    ("data/processed/compphish", "Bảng all_features.csv và báo cáo làm sạch."),
    ("src/features/compphish_assets", "Mã và tài nguyên trích 70 đặc trưng."),
    ("src/qr, src/ingestion, src/fetcher", "Giải mã QR, kiểm tra URL, tải HTML."),
    ("src/app", "Mô hình suy luận, API, dashboard và lịch sử."),
    ("models/app_compphish_v2", "Hai model XGBoost và manifest phiên bản 2.0.0."),
    ("models/experiment_compphish_v2", "Bốn mô hình dùng trong thí nghiệm."),
    ("reports/experiment_compphish_v2", "Phép chia, quyết định validation và số liệu test."),
    ("docs, scripts, tests", "Tài liệu, lệnh tái lập và kiểm thử."),
], [6.8, 9.2], 9.0)
P("Từ thư mục gốc dự án, cài requirements-web.txt rồi chạy lệnh dưới đây. Nếu terminal đang đứng trong thư mục scripts thì dùng python .\\run_web.py. Khi cổng 8768 đã được một tiến trình khác dùng, mở dashboard sẵn có hoặc chọn cổng khác.")
C("python -m pip install -r requirements-web.txt")
C("python scripts/run_web.py --port 8768")
C("Mở http://127.0.0.1:8768/")
P("Để kiểm tra mã, chạy python -m unittest discover -s tests -q. Phiên bản hiện hành có 11 kiểm thử tự động đạt. Để dựng lại từ dữ liệu gốc, dùng git lfs pull rồi chạy prepare_compphish.py, train_compphish.py, package_compphish_app.py và build_feature_catalog.py theo thứ tự. Script chuẩn bị đọc trực tiếp All_HTML.zip, không cần giải nén ZIP này.")

doc.add_page_break()
H(TOC_TITLES[15])
P("Các tên cột dưới đây được giữ nguyên như manifest mô hình. Diễn giải tiếng Việt là tóm tắt để tra cứu; quy tắc chi tiết của bộ trích nằm trong features.json và mã CompPhish được phát hành cùng dữ liệu [4].")
for group, heading in (("URL", "47 đặc trưng URL"), ("HTML", "23 đặc trưng HTML")):
    H(heading, 2)
    rows = [(str(item["index"]), item["name"], item["label_vi"]) for item in FEATURES if item["group"] == group]
    T(["Số", "Tên cột", "Ý nghĩa ngắn"], rows, [1.0, 6.2, 8.8], 8.6)

H(TOC_TITLES[16])
sources = [
    ("[1] MDN Web Docs, URL Web API", "https://developer.mozilla.org/en-US/docs/Web/API/URL"),
    ("[2] MDN Web Docs, Basic HTML syntax", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content/Basic_HTML_syntax"),
    ("[3] MDN Web Docs, Forms and buttons in HTML", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content/HTML_forms"),
    ("[4] Richa Goenka, CompPhish, Mendeley Data, phiên bản 4", "https://data.mendeley.com/datasets/fmbs4kp9wz/4"),
    ("[5] Goenka, Chawla và Tiwari, CompPhish: A comprehensive dataset for diversified phishing detection", "https://pmc.ncbi.nlm.nih.gov/articles/PMC13583946/"),
]
for label, url in sources:
    p = doc.add_paragraph(style="Reference")
    hyperlink(p, label, url)
    p.add_run(". " + url)
doc.add_paragraph("Nguồn nội bộ của kết quả: reports/experiment_compphish_v2/test_metrics.json; reports/experiment_compphish_v2/selection_before_test.json; data/processed/compphish/preparation.json; mã nguồn và manifest phiên bản 2.0.0 của dự án.", style="Reference")

doc.core_properties.title = "Tổng hợp cuối cùng về QR, URL, HTML và phát hiện phishing"
doc.core_properties.subject = "Khái niệm, dữ liệu, pipeline, kết quả và giới hạn của dự án CompPhish"
doc.save(OUT)
print(OUT)
