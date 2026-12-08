import sys,json,base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qr.decoder import decode_image
from ingestion.urls import InputError
try:
    raw=base64.b64decode(sys.stdin.buffer.read(),validate=True)
    result=decode_image(raw)
except InputError as e:result={'status':e.code,'message':e.message}
except Exception:result={'status':'invalid_image','message':'Không thể giải mã ảnh này.'}
sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode('utf-8'))
