import io,sys,warnings
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'.webdeps'))
from PIL import Image,ImageOps,UnidentifiedImageError
import numpy as np
import cv2
from ingestion.urls import url_for_model,InputError
MAX_IMAGE_BYTES=5*1024*1024

def decode_image(raw):
    if not raw or len(raw)>MAX_IMAGE_BYTES:raise InputError('invalid_image','Ảnh trống hoặc vượt giới hạn 5 MiB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in ('PNG','JPEG'):raise InputError('invalid_image','Chỉ nhận ảnh PNG hoặc JPEG.')
                if im.width*im.height>12_000_000 or max(im.size)>6000:raise InputError('invalid_image','Ảnh vượt giới hạn 12 megapixel hoặc cạnh 6.000 pixel.')
                im.verify()
            with Image.open(io.BytesIO(raw)) as source:
                im=ImageOps.exif_transpose(source).convert('RGBA')
                bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);im=bg.convert('RGB')
                im.thumbnail((2400,2400));pixels=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
        cv2.setNumThreads(1);detector=cv2.QRCodeDetector()
        ok,values,points,_=detector.detectAndDecodeMulti(pixels)
        payloads=[v for v in values if v] if ok else []
        if not payloads:
            value,points,_=detector.detectAndDecode(pixels)
            if value:payloads=[value]
        if not payloads:raise InputError('qr_not_found','Không đọc được mã QR. Hãy dùng ảnh rõ hơn, có đủ viền quanh mã.')
        candidates=[];invalid=0
        for value in dict.fromkeys(payloads):
            try:url=url_for_model(value)
            except InputError:invalid+=1;continue
            if url not in [r['url'] for r in candidates]:candidates.append({'url':url})
        if len(candidates)>8:raise InputError('too_many_qr','Ảnh chứa quá nhiều URL. Hãy cắt vùng chỉ chứa mã cần kiểm tra.')
        if not candidates:raise InputError('qr_not_url','Đã đọc QR nhưng không có URL HTTP hoặc HTTPS phù hợp.')
        return {'status':'ok','candidates':candidates,'selection_required':len(candidates)>1,'ignored_non_url':invalid}
    except InputError:raise
    except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning,cv2.error):raise InputError('invalid_image','Không đọc được ảnh PNG/JPEG hoặc dữ liệu QR.')
