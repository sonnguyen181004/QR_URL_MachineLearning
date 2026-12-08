import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fetcher.safe_http import fetch_html,FetchError
from ingestion.urls import InputError
try:
    data=json.loads(sys.stdin.buffer.read(65536));result=fetch_html(data['url'])
except (FetchError,InputError) as e:result={'status':e.code,'message':e.message}
except Exception:result={'status':'fetch_error','message':'Không lấy được HTML phù hợp.'}
sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode('utf-8'))
