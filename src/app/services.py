import base64,json,os,subprocess,sys,threading
from urllib.parse import urlsplit
from pathlib import Path
from ingestion.urls import normalize_url,url_for_model,InputError
from app.compphish_predictor import CompPhishPredictor
ROOT=Path(__file__).resolve().parents[2]

def worker(kind,payload,timeout):
    env={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA'}}
    env['PYTHONIOENCODING']='utf-8'
    try:
        result=subprocess.run([sys.executable,str(ROOT/'src'/kind/'worker.py')],input=payload,capture_output=True,timeout=timeout,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise ValueError()
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:return {'status':'processing_timeout','message':'Quá thời gian xử lý. Chưa có kết quả phân tích.'}
    except (ValueError,OSError):return {'status':'processing_error','message':'Không hoàn tất xử lý dữ liệu.'}

def decode_qr(raw):return worker('qr',base64.b64encode(raw),12)

class Analyzer:
    def __init__(self):self.predictor=CompPhishPredictor();self.lock=threading.Lock()
    def analyze(self,value,source='url'):
        try:url=url_for_model(value)
        except InputError as e:return {'status':e.code,'message':e.message}
        try:network_url=normalize_url(url)
        except InputError as e:network_url=None;network_error=e
        model_url=network_url or url
        try:
            with self.lock:a=self.predictor.predict(model_url,'','A')
        except (ValueError,UnicodeError):return {'status':'invalid_url','message':'URL có cấu trúc hostname không hợp lệ; không thể tính đặc trưng cho mô hình. Đây là dấu hiệu bất thường, không phải kết luận website an toàn.'}
        if network_url is None:
            return {'status':'ok','url':model_url,'source':source,'A':a,'B':None,'html_status':{'status':'url_not_fetchable','message':'A đã phân tích chuỗi URL. B không tải trang vì địa chỉ đích không đạt kiểm tra kết nối: '+network_error.message+' Điểm A trên URL bất thường cần được xem thận trọng.'}}
        url=network_url
        fetched=worker('fetcher',json.dumps({'url':url}).encode(),20)
        if fetched.get('status')!='ok':return {'status':'ok','url':url,'source':source,'A':a,'B':None,'html_status':fetched}
        if fetched['redirects']:
            return {'status':'ok','url':url,'source':source,'A':a,'B':None,'html_status':{'status':'redirect_review','message':'URL đã chuyển hướng. Có thể phân tích URL đích riêng.','final_url':fetched['final_url'],'redirects':fetched['redirects']}}
        with self.lock:b=self.predictor.predict(fetched['final_url'],fetched['html'],'B')
        return {'status':'ok','url':url,'source':source,'A':a,'B':b,'html_status':{'status':'ok','final_url':fetched['final_url'],'bytes_received':fetched['bytes_received'],'encoding':fetched['encoding'],'elapsed_ms':fetched['elapsed_ms']}}
