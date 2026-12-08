import sys,io,socket,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'.webdeps')]
import qrcode
from ingestion.urls import normalize_url,InputError
from qr.decoder import decode_image
from fetcher.safe_http import fetch_html,FetchError,resolve_public,public_ip,MAX_BYTES
from app.services import Analyzer

def resolver(host,port,**kw):return [(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1' if host=='internal.test' else '93.184.216.34',port))]
class Response:
    def __init__(self,status=200,headers=None,body=b'<html><title>Example</title></html>'):
        self.status=status;self.headers=headers if headers is not None else {'Content-Type':'text/html'};self.body=io.BytesIO(body)
    def getheaders(self):return list(self.headers.items())
    def getheader(self,k,default=None):return self.headers.get(k,default)
    def read(self,n):return self.body.read(n)
class Connection:
    def __init__(self,response):self.response=response
    def request(self,*args,**kwargs):pass
    def getresponse(self):return self.response
    def close(self):pass

class PipelineTests(unittest.TestCase):
    def test_url_contract(self):
        self.assertEqual(normalize_url('HTTPS://Example.COM'),'https://example.com/')
        self.assertEqual(normalize_url('https://name@example.com/',allow_userinfo=True),'https://name@example.com/')
        for url in ['file:///x','https://u:p@example.com','https://example.com:8080','https://example.com/%zz','https://example.com/a\nb','https://lagihitech2223@.vn/']:
            with self.subTest(url=url),self.assertRaises(InputError):normalize_url(url)
        with self.assertRaises(InputError):normalize_url('https://lagihitech2223@.vn/',allow_userinfo=True)
    def test_userinfo_only_a(self):
        analyzer=Analyzer()
        with patch('app.services.worker') as fetch:
            result=analyzer.analyze('https://login@example.com/')
            fetch.assert_not_called()
        self.assertEqual(result['status'],'ok');self.assertEqual(result['A']['features']['no_of_at'],1)
        self.assertIsNone(result['B']);self.assertEqual(result['html_status']['status'],'url_not_fetchable')
        with patch('app.services.worker') as fetch:
            unusual=analyzer.analyze('https://example.com/a%zz')
            fetch.assert_not_called()
        self.assertEqual(unusual['status'],'ok');self.assertIsNotNone(unusual['A']);self.assertIsNone(unusual['B'])
    def test_private_ips(self):
        for ip in ['127.0.0.1','10.0.0.1','169.254.169.254','::1','fc00::1','::ffff:8.8.8.8','2002:0808:0808::1']:
            self.assertFalse(public_ip(ip))
        mixed=lambda *a,**kw:resolver('example.com',80)+resolver('internal.test',80)
        with self.assertRaises(FetchError):resolve_public('example.com',80,mixed)
    def test_fetch_and_pin(self):
        observed=[]
        def factory(*args):observed.append(args);return Connection(Response())
        result=fetch_html('https://example.com/',resolver,factory)
        self.assertEqual(result['status'],'ok');self.assertEqual(observed[0][2],'93.184.216.34')
    def test_redirect_private_blocked(self):
        calls=[]
        def factory(*args):calls.append(args);return Connection(Response(302,{'Location':'http://internal.test/'}))
        with self.assertRaises(FetchError) as caught:fetch_html('https://example.com/',resolver,factory)
        self.assertEqual(caught.exception.code,'blocked_target');self.assertEqual(len(calls),1)
    def test_bad_responses(self):
        cases=[(Response(headers={'Content-Type':'application/pdf'}),'not_html'),(Response(403),'http_error'),(Response(headers={'Content-Type':'text/html','Content-Encoding':'gzip'}),'unsupported_encoding'),(Response(body=b'x'*(MAX_BYTES+1)),'response_too_large'),(Response(body=b'%PDF-1.5'),'not_html'),(Response(body=b'<title>Just a moment</title>'),'blocked_page')]
        for response,code in cases:
            with self.subTest(code=code),self.assertRaises(FetchError) as caught:fetch_html('https://example.com/',resolver,lambda *a:Connection(response))
            self.assertEqual(caught.exception.code,code)
    def test_redirect_loop(self):
        with self.assertRaises(FetchError) as caught:fetch_html('https://example.com/',resolver,lambda *a:Connection(Response(302,{'Location':'/'})))
        self.assertEqual(caught.exception.code,'redirect_loop')
    def test_qr(self):
        for fmt in ['PNG','JPEG']:
            image=qrcode.make('https://example.com/').convert('RGB').rotate(90,expand=True);buf=io.BytesIO();image.save(buf,format=fmt)
            result=decode_image(buf.getvalue());self.assertEqual(result['candidates'][0]['url'],'https://example.com/')
        with self.assertRaises(InputError):decode_image(b'not an image')
        buf=io.BytesIO();qrcode.make('hello').save(buf,format='PNG')
        with self.assertRaises(InputError) as caught:decode_image(buf.getvalue())
        self.assertEqual(caught.exception.code,'qr_not_url')
    def test_shared_model_and_no_missing_fallback(self):
        analyzer=Analyzer();fetched={'status':'ok','final_url':'https://example.com/','redirects':[],'html':'<html><title>Example</title><a href="/">Home</a></html>','bytes_received':72,'encoding':'utf-8','elapsed_ms':1}
        with patch('app.services.worker',return_value=fetched):
            a=analyzer.analyze('https://example.com/','url');b=analyzer.analyze('https://example.com/','qr')
        self.assertEqual(a['A']['features'],b['A']['features']);self.assertEqual(a['A']['score'],b['A']['score'])
        self.assertEqual(a['B']['features'],b['B']['features']);self.assertEqual(a['B']['score'],b['B']['score'])
        for failure in [{'status':'fetch_timeout'},dict(fetched,redirects=[{'from':'a','to':'b'}])]:
            with patch('app.services.worker',return_value=failure),patch.object(analyzer.predictor,'predict',wraps=analyzer.predictor.predict) as predict:
                result=analyzer.analyze('https://example.com/');self.assertEqual(predict.call_count,1);self.assertEqual(result['status'],'ok');self.assertIsNone(result['B']);self.assertEqual(result['A']['model'],'XGBoost-A')

if __name__=='__main__':unittest.main()
