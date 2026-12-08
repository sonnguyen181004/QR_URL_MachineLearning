"""Create the dashboard glossary from the published Data Dictionary."""
import json,sys
from pathlib import Path
import openpyxl
ROOT=Path(__file__).resolve().parents[1]
VI=[
'Có tên thương hiệu trong tên miền phụ','Tên miền chứa chuỗi giống thương hiệu','Tên miền giống tên thương hiệu nhưng sai chính tả','Tên thương hiệu được ghép với đuôi miền giả','Có tên thương hiệu trong đường dẫn hoặc truy vấn',
'Số dấu chấm trong đường dẫn','URL dài hơn trung bình URL phishing của tập train','Tên miền dài hơn trung bình tên miền phishing của tập train','Tên miền có chuỗi ký tự khó đọc','Độ dài tên miền',
'Độ dài toàn URL','URL chứa địa chỉ IP','URL dùng dịch vụ rút gọn liên kết','Tổng số ký tự đặc biệt trong URL','Số ký tự @',
'Số dấu phẩy','Số ký tự đô la','Số dấu chấm phẩy','Số khoảng trắng hoặc ký tự @ theo mã trích gốc','Số ký tự &',
'Số dấu chấm','Số dấu bằng','Số ký tự phần trăm','Số dấu gạch dưới','Số dấu gạch nối',
'Số dấu hỏi','Số dấu hai chấm','Số dấu gạch chéo trong đường dẫn','Có ký tự dấu sao','Có ký tự gạch đứng',
'Có dấu hiệu URL lồng trong URL','URL sử dụng HTTPS','Số tham số truy vấn','Tỷ lệ chữ số trong URL','Độ hỗn loạn ký tự URL',
'Tỷ lệ chữ số trong hostname','Có mẫu chuyển hướng trong chuỗi URL','Hostname có mã Punycode','Số lần xuất hiện www','Số lần xuất hiện com',
'URL có đuôi tệp rủi ro','URL ghi rõ số cổng','Số từ tách được trong URL','Độ dài trung bình của các từ URL','Độ dài từ dài nhất trong URL',
'Độ dài từ ngắn nhất trong URL','URL dùng dịch vụ hosting miễn phí','Số biểu mẫu trên trang','Số ảnh trên trang','Tổng số liên kết trong HTML',
'Số liên kết ra miền ngoài','Số liên kết trong cùng miền','Số liên kết không có đích hợp lệ','Số liên kết tự tham chiếu','Số liên kết rỗng',
'Tỷ lệ liên kết rỗng so với liên kết ngoài','HTML có đuôi tệp thực thi hoặc rủi ro','HTML có liên kết rút gọn','HTML có thành phần ẩn','Script tải từ miền ngoài',
'HTML có JavaScript nội tuyến đáng ngờ theo quy tắc','Nội dung chân trang không khớp tên miền','Nội dung đầu trang không khớp tên miền','Thông tin bản quyền không khớp tên miền','Liên kết mạng xã hội không khớp tên miền',
'Biểu tượng trang không khớp tên miền','Trang thiếu tiêu đề hoặc tiêu đề chung chung','Tiêu đề không chứa tên miền chính','Thẻ có sự kiện onclick hoặc onmouseover','Biểu mẫu gửi dữ liệu ra miền ngoài'
]
sheet=openpyxl.load_workbook(ROOT/'data/raw/CompPhish/CompPhish/Data_Dictionary.xlsx',read_only=True,data_only=True).active
rows=[r for r in list(sheet.values)[1:] if r[1] and str(r[0]).startswith('F')][:70]
assert len(rows)==len(VI)==70
catalog=[{'index':i+1,'name':r[1],'label_vi':VI[i],'group':'URL' if i<47 else 'HTML','category':r[3],'definition_en':str(r[4] or ''),'rule_en':str(r[5] or ''),'type':str(r[2] or '')} for i,r in enumerate(rows)]
from csv import DictReader
with (ROOT/'data/processed/compphish/all_features.csv').open(encoding='utf-8') as f:
    cols=DictReader(f).fieldnames[3:]
assert [c['name'].lower() for c in catalog]==[c.lower() for c in cols]
for c,name in zip(catalog,cols):c['name']=name
(ROOT/'src/app/static/features.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
print('Catalog entries:',len(catalog))
