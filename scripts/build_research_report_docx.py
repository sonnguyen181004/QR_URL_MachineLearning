"""Convert the reviewed Vietnamese research manuscript into a Word report."""
import re,os
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'docs/bao-cao-nghien-cuu-qr-phishing-compphish.md'
OUT=ROOT/'docs/bao-cao-nghien-cuu-qr-phishing-compphish.docx'
lines=SRC.read_text(encoding='utf-8').splitlines()
headings=[line[3:].strip() for line in lines if line.startswith('## ')]

doc=Document();section=doc.sections[0]
section.page_width=Cm(21);section.page_height=Cm(29.7)
section.top_margin=Cm(2.25);section.bottom_margin=Cm(2.1);section.left_margin=Cm(2.8);section.right_margin=Cm(2.2)
section.header_distance=Cm(1.1);section.footer_distance=Cm(1.1)
styles=doc.styles
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption']:
    s=styles[name];s.font.name='Times New Roman';s._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
normal=styles['Normal'];normal.font.size=Pt(11.5);normal.font.color.rgb=RGBColor(0,0,0)
normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.line_spacing=1.15
for name,size,before,after in [('Heading 1',15,14,7),('Heading 2',12.5,10,5)]:
    s=styles[name];s.font.size=Pt(size);s.font.bold=True;s.font.color.rgb=RGBColor(0,0,0)
    s.paragraph_format.space_before=Pt(before);s.paragraph_format.space_after=Pt(after);s.paragraph_format.keep_with_next=True
styles['Title'].font.size=Pt(22);styles['Title'].font.bold=True;styles['Title'].font.color.rgb=RGBColor(0,0,0)
for border in styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
styles['Caption'].font.size=Pt(9.5);styles['Caption'].font.italic=True;styles['Caption'].font.color.rgb=RGBColor(0,0,0)
styles['Caption'].paragraph_format.space_after=Pt(9)
note_style=styles['Footnote Text'] if 'Footnote Text' in styles else styles.add_style('Footnote Text',WD_STYLE_TYPE.PARAGRAPH)
note_style.font.name='Times New Roman';note_style.font.size=Pt(9);note_style.font.color.rgb=RGBColor(0,0,0)

header=section.header.paragraphs[0];header.text='BÁO CÁO NGHIÊN CỨU  |  QR PHISHING VÀ COMPPHISH'
header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
for run in header.runs:run.font.name='Times New Roman';run.font.size=Pt(8);run.font.color.rgb=RGBColor(0,0,0)
footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Báo cáo nghiên cứu và triển khai ứng dụng  |  Trang ')
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
for run in footer.runs:run.font.name='Times New Roman';run.font.size=Pt(8);run.font.color.rgb=RGBColor(0,0,0)

# Cover. No invented author, institution, or advisor details.
cover=doc.add_paragraph();cover.paragraph_format.space_before=Pt(112)
cover.add_run('BÁO CÁO NGHIÊN CỨU VÀ TRIỂN KHAI').bold=True
cover.runs[0].font.size=Pt(12);cover.runs[0].font.color.rgb=RGBColor(0,0,0)
title=doc.add_paragraph(style='Title');title.text=lines[0][2:];title.paragraph_format.space_before=Pt(20)
sub=doc.add_paragraph();sub.add_run('Đối chứng Random Forest và XGBoost trên CompPhish v4').bold=True
sub.runs[0].font.size=Pt(14);sub.paragraph_format.space_before=Pt(16)
meta=doc.add_paragraph('Phiên bản thực nghiệm: CompPhish v4\nCập nhật: 08/12/2026\nPhạm vi: ứng dụng web cục bộ trên máy tính')
meta.paragraph_format.space_before=Pt(25);meta.paragraph_format.line_spacing=1.5
doc.add_page_break()

doc.add_heading('Mục lục',level=1)
toc=doc.add_table(rows=0,cols=2);toc.alignment=WD_TABLE_ALIGNMENT.CENTER;toc.autofit=False
toc.columns[0].width=Cm(14.8);toc.columns[1].width=Cm(1.2)
page_numbers=[3,3,3,4,5,6,6,7,9,10,10,11,11]
assert len(page_numbers)==len(headings)
for h,page in zip(headings,page_numbers):
    row=toc.add_row();row.cells[0].text=h;row.cells[1].text=str(page)
    for cell in row.cells:
        for p in cell.paragraphs:
            p.paragraph_format.space_after=Pt(3)
            for r in p.runs:r.font.size=Pt(10.5);r.font.name='Times New Roman'
    row.cells[1].paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.RIGHT
doc.add_page_break()

def add_text(paragraph,text):
    for part in re.split(r'(\[\[FN\d+\]\])',text):
        if not part:continue
        match=re.fullmatch(r'\[\[FN(\d+)\]\]',part)
        if match:
            ref=OxmlElement('w:footnoteReference');ref.set(qn('w:id'),match.group(1))
            paragraph.add_run()._r.append(ref)
        else:paragraph.add_run(part)

def set_cell_shading(cell,fill):
    tcPr=cell._tc.get_or_add_tcPr();shd=OxmlElement('w:shd');shd.set(qn('w:fill'),fill);tcPr.append(shd)

def add_table(block):
    rows=[[c.strip() for c in line.strip().strip('|').split('|')] for line in block]
    if len(rows)>1 and all(re.fullmatch(r':?-{3,}:?',c) for c in rows[1]):rows.pop(1)
    width=len(rows[0]);table=doc.add_table(rows=0,cols=width);table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False;table.style='Table Grid'
    available=16.0
    if width==2:widths=[5.0,11.0]
    elif width==3:widths=[3.4,6.3,6.3]
    elif width==5:widths=[3.1,2.6,2.6,2.6,5.1]
    elif width==7:widths=[3.0,1.4,2.4,2.3,2.2,2.1,2.6]
    else:widths=[available/width]*width
    for col,w in zip(table.columns,widths):col.width=Cm(w)
    for ri,row in enumerate(rows):
        cells=table.add_row().cells
        for ci,val in enumerate(row):
            cells[ci].width=Cm(widths[ci]);cells[ci].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cells[ci].text=val
            set_cell_shading(cells[ci],'FFFFFF')
            for p in cells[ci].paragraphs:
                p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.05
                for run in p.runs:
                    run.font.name='Times New Roman';run.font.size=Pt(9.1 if width>=5 else 9.8)
                    run.font.color.rgb=RGBColor(0,0,0)
                    if ri==0:run.font.bold=True
                if ci>0 and width>=5:p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        if ri==0:
            trPr=table.rows[-1]._tr.get_or_add_trPr();tblHeader=OxmlElement('w:tblHeader');tblHeader.set(qn('w:val'),'true');trPr.append(tblHeader)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)

i=4
while i<len(lines):
    line=lines[i].strip()
    if not line:i+=1;continue
    if line.startswith('## '):
        if line.startswith('## Phụ lục'):doc.add_page_break()
        doc.add_heading(line[3:].strip(),level=1);i+=1;continue
    if line.startswith('### '):
        doc.add_heading(line[4:].strip(),level=2);i+=1;continue
    if line.startswith('[[FIGURE:'):
        match=re.match(r'\[\[FIGURE:([^|]+)\|(.+)\]\]',line)
        path=ROOT/'reports/figures'/match.group(1)
        p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(path),width=Cm(15.8))
        caption=doc.add_paragraph(match.group(2),style='Caption');caption.alignment=WD_ALIGN_PARAGRAPH.CENTER
        i+=1;continue
    if line.startswith('|'):
        block=[]
        while i<len(lines) and lines[i].strip().startswith('|'):block.append(lines[i]);i+=1
        add_table(block);continue
    para=doc.add_paragraph();add_text(para,line);i+=1

doc.core_properties.title=lines[0][2:]
doc.core_properties.subject='Báo cáo nghiên cứu QR phishing và CompPhish'
doc.core_properties.keywords='QR, phishing, CompPhish, XGBoost, Random Forest, SHAP'
doc.save(OUT)

# Ghi chú chân trang là phần OOXML riêng, không phải ký hiệu văn bản trong thân bài.
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
notes={
    1:'APWG, Phishing Activity Trends Report, 4th Quarter 2025, phần QR codes. Xem liên kết đầy đủ trong Tài liệu tham khảo.',
    2:'Canadian Centre for Cyber Security, Security considerations for QR codes, ITSAP.00.141. Xem liên kết đầy đủ trong Tài liệu tham khảo.',
    3:'Richa Goenka, CompPhish, Mendeley Data, Version 4 (2026), DOI 10.17632/fmbs4kp9wz.4. Xem liên kết đầy đủ trong Tài liệu tham khảo.',
}
foot=etree.Element(f'{{{W}}}footnotes',nsmap={'w':W})
for number,kind in [(-1,'separator'),(0,'continuationSeparator')]:
    entry=etree.SubElement(foot,f'{{{W}}}footnote');entry.set(f'{{{W}}}id',str(number));entry.set(f'{{{W}}}type',kind)
    etree.SubElement(etree.SubElement(etree.SubElement(entry,f'{{{W}}}p'),f'{{{W}}}r'),f'{{{W}}}{kind}')
for number,content in notes.items():
    entry=etree.SubElement(foot,f'{{{W}}}footnote');entry.set(f'{{{W}}}id',str(number))
    p=etree.SubElement(entry,f'{{{W}}}p');ppr=etree.SubElement(p,f'{{{W}}}pPr')
    etree.SubElement(ppr,f'{{{W}}}pStyle').set(f'{{{W}}}val',note_style.style_id)
    etree.SubElement(etree.SubElement(p,f'{{{W}}}r'),f'{{{W}}}footnoteRef')
    t=etree.SubElement(etree.SubElement(p,f'{{{W}}}r'),f'{{{W}}}t')
    t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=' '+content

with ZipFile(OUT,'r') as archive:
    rels=etree.fromstring(archive.read('word/_rels/document.xml.rels'))
    ids=[int(x) for item in rels for x in re.findall(r'^rId(\d+)$',item.get('Id',''))]
    rel=etree.SubElement(rels,f'{{{REL}}}Relationship')
    rel.set('Id',f'rId{max(ids,default=0)+1}');rel.set('Type','http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes');rel.set('Target','footnotes.xml')
    types=etree.fromstring(archive.read('[Content_Types].xml'))
    override=etree.SubElement(types,f'{{{CT}}}Override')
    override.set('PartName','/word/footnotes.xml');override.set('ContentType','application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml')
    temp=OUT.with_suffix('.tmp.docx')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED) as updated:
        for info in archive.infolist():
            payload=archive.read(info.filename)
            if info.filename=='word/_rels/document.xml.rels':payload=etree.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
            if info.filename=='[Content_Types].xml':payload=etree.tostring(types,xml_declaration=True,encoding='UTF-8',standalone=True)
            updated.writestr(info,payload)
        updated.writestr('word/footnotes.xml',etree.tostring(foot,xml_declaration=True,encoding='UTF-8',standalone=True))
os.replace(temp,OUT)
print(OUT)
