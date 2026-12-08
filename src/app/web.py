import hmac,json,secrets,threading
from pathlib import Path
from fastapi import FastAPI,Request
from fastapi.responses import HTMLResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool
from app.services import Analyzer,decode_qr
from app import history
STATIC=Path(__file__).parent/'static'
TOKEN=secrets.token_urlsafe(32)
analyzer=Analyzer();slots=threading.BoundedSemaphore(2)
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost'])
app.mount('/static',StaticFiles(directory=STATIC),name='static')

@app.middleware('http')
async def protect(request,call_next):
    if request.url.path.startswith('/api/') and request.url.path!='/api/health':
        origin=request.headers.get('origin')
        if (request.method!='GET' and origin and origin!=str(request.base_url).rstrip('/')) or not hmac.compare_digest(request.headers.get('x-local-token',''),TOKEN):
            return JSONResponse({'status':'forbidden','message':'Yêu cầu không hợp lệ. Hãy tải lại trang ứng dụng.'},status_code=403)
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
    return response

@app.get('/')
def index():return HTMLResponse((STATIC/'index.html').read_text(encoding='utf-8').replace('__TOKEN__',TOKEN))

@app.get('/api/health')
def health():return {'status':'ok','model':'XGBoost-B','version':analyzer.predictor.manifest['bundle_version']}

@app.get('/api/dashboard')
def dashboard():
    root=Path(__file__).resolve().parents[2]
    metrics=json.loads((root/'reports/experiment_compphish_v2/test_metrics.json').read_text(encoding='utf-8'))
    features=json.loads((STATIC/'features.json').read_text(encoding='utf-8'))
    return {'model_version':analyzer.predictor.manifest['bundle_version'],'metrics':metrics,'features':features,'history':history.snapshot()}

@app.post('/api/history/clear')
def clear_history():
    history.clear();return {'status':'ok'}

async def body_limited(request,limit):
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>limit:raise ValueError('too large')
    return bytes(data)

@app.post('/api/decode-qr')
async def qr(request:Request):
    if not slots.acquire(False):return JSONResponse({'status':'busy','message':'Đang xử lý yêu cầu khác. Hãy thử lại.'},429)
    try:
        raw=await body_limited(request,5*1024*1024)
        return await run_in_threadpool(decode_qr,raw)
    except ValueError:return JSONResponse({'status':'invalid_image','message':'Ảnh vượt giới hạn 5 MiB.'},413)
    finally:slots.release()

@app.post('/api/analyze')
async def analyze(request:Request):
    if not slots.acquire(False):return JSONResponse({'status':'busy','message':'Đang xử lý yêu cầu khác. Hãy thử lại.'},429)
    try:
        data=json.loads(await body_limited(request,65536))
        if not isinstance(data,dict) or data.get('source','url') not in ('url','qr'):raise ValueError()
        result=await run_in_threadpool(analyzer.analyze,data.get('url'),data.get('source','url'))
        await run_in_threadpool(history.record,result)
        return result
    except (ValueError,UnicodeError):return JSONResponse({'status':'invalid_request','message':'Dữ liệu yêu cầu không hợp lệ.'},422)
    except Exception:return JSONResponse({'status':'processing_error','message':'Không hoàn tất phân tích. Chưa có kết luận.'},500)
    finally:slots.release()
