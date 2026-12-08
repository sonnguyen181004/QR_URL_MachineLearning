"""Read-only CompPhish v4 XLSX/ZIP audit; export a clean numeric CSV."""
import csv,json,hashlib
from pathlib import Path
from zipfile import ZipFile
import openpyxl
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'data/raw/CompPhish/CompPhish'
OUT=ROOT/'data/processed/compphish';OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
map_sheet=openpyxl.load_workbook(SOURCE/'Mapping_File.xlsx',read_only=True,data_only=True).active
mapping={int(s):(u,int(y)) for s,u,y in list(map_sheet.values)[1:]}
with ZipFile(SOURCE/'All_HTML.zip') as z:
    sizes={int(Path(i.filename).stem):i.file_size for i in z.infolist() if i.filename.endswith('.txt')}
sheet=openpyxl.load_workbook(SOURCE/'All_Features_threshold90.xlsx',read_only=True,data_only=True).active
rows=iter(sheet.values);header=list(next(rows));cols=header[3:]
assert len(cols)==70 and len(set(cols))==70 and len(mapping)==len(sizes)==15358
seen={};excluded=[];kept=[]
for row in rows:
    sid,url,label=row[:3];sid=int(sid);label=int(label)
    assert mapping[sid]==(url,label) and sid in sizes
    features=row[3:]
    assert len(features)==70 and all(isinstance(v,(int,float)) for v in features)
    if sizes[sid]==0:excluded.append({'serial_number':sid,'reason':'empty_html'});continue
    if url in seen:excluded.append({'serial_number':sid,'reason':'duplicate_url','kept_serial':seen[url]});continue
    seen[url]=sid;kept.append((sid,url,label,*features))
with (OUT/'all_features.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['serial_number','url','label',*cols]);w.writerows(kept)
summary={'source':'CompPhish v4','raw_count':len(mapping),'kept':len(kept),'excluded':excluded,'feature_count_A':47,'feature_count_B':70,'label_counts':{'0':sum(r[2]==0 for r in kept),'1':sum(r[2]==1 for r in kept)},'source_sha256':{n:sha(SOURCE/n) for n in ['Mapping_File.xlsx','All_Features_threshold90.xlsx','All_HTML.zip','Data_Dictionary.xlsx']},'feature_columns':cols,'html_over_app_limit_2MiB':sum(n>2*1024*1024 for n in sizes.values())}
(OUT/'preparation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:summary[k] for k in ('raw_count','kept','feature_count_A','feature_count_B','label_counts')},ensure_ascii=False))
