"""Check the running local API. Only external target is example.com."""
from pathlib import Path
import json,re,os,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('APP_BASE','http://127.0.0.1:8768')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
page=opener.open(BASE,timeout=10).read().decode()
token=re.search(r'name="local-token" content="([^"]+)"',page)[1]
checks=[]
request=urllib.request.Request(BASE+'/api/dashboard',headers={'X-Local-Token':token})
with opener.open(request,timeout=10) as response:dashboard=json.load(response)
assert len(dashboard['features'])==70 and dashboard['metrics']['counts']['test']['total']==3068
checks.append('dashboard loads 70-feature glossary and research metrics')
def post(path,data,token_value=token,extra=None):
    headers={'X-Local-Token':token_value};headers.update(extra or {})
    req=urllib.request.Request(BASE+path,data=data,headers=headers)
    try:
        with opener.open(req,timeout=35) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
status,result=post('/api/analyze',b'{}','wrong');assert status==403;checks.append('invalid token rejected')
status,result=post('/api/analyze',b'{}',extra={'Origin':'https://external.invalid'});assert status==403;checks.append('cross-origin rejected')
status,result=post('/api/analyze',b'{');assert status==422;checks.append('invalid JSON rejected')
status,result=post('/api/analyze',b'{"url":"http://127.0.0.1/"}');assert result['A']['model']=='XGBoost-A' and result['B'] is None and result['html_status']['status']=='blocked_target';checks.append('local address blocked, URL-only A shown')
status,result=post('/api/decode-qr',(ROOT/'data/qr_tests/test-example-com-dashboard.png').read_bytes());assert result['candidates'][0]['url']=='https://example.com/';checks.append('QR HTTP upload decoded')
status,result=post('/api/analyze',b'{"url":"https://example.com/","source":"qr"}');assert result['status']=='ok';assert len(result['A']['features'])==47 and len(result['B']['features'])==70;assert 'html' not in result;checks.append('live HTML, both CompPhish models and SHAP')
report={'checks':checks,'live_example':result,'interpretation':'example.com is a benign demonstration page; a phishing prediction is a false positive, not evidence that the site is phishing.'}
(ROOT/'reports/web_smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'checks':checks,'A_score':result['A']['score'],'B_score':result['B']['score']},ensure_ascii=False))
