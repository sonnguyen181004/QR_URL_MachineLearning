"""Bounded HTML GET with public-only DNS validation and pinned socket address.

No proxies, cookies, credentials, JavaScript, form submission or browser rendering.
Run in a killable child process to bound DNS/HTTP wall-clock time.
"""
import socket,ssl,http.client,ipaddress,time,re,codecs
from email.message import Message
from urllib.parse import urlsplit,urlunsplit,urljoin
from ingestion.urls import normalize_url,InputError
MAX_BYTES=2*1024*1024
MAX_REDIRECTS=3

class FetchError(ValueError):
    def __init__(self,code,message):super().__init__(message);self.code=code;self.message=message

def public_ip(value):
    ip=ipaddress.ip_address(value)
    return ip.is_global and not any((ip.is_private,ip.is_loopback,ip.is_link_local,ip.is_multicast,ip.is_reserved,ip.is_unspecified,getattr(ip,'is_site_local',False),getattr(ip,'ipv4_mapped',None),getattr(ip,'sixtofour',None),getattr(ip,'teredo',None)))

def resolve_public(host,port,resolver=None):
    resolver=resolver or socket.getaddrinfo
    try:
        addresses=list(dict.fromkeys(r[4][0] for r in resolver(host,port,type=socket.SOCK_STREAM)))
        if not addresses or any(not public_ip(ip) for ip in addresses):raise FetchError('blocked_target','Đích mạng không phải địa chỉ Internet công khai được phép.')
        return addresses
    except FetchError:raise
    except (socket.gaierror,ValueError,OSError):raise FetchError('dns_error','Không phân giải được tên miền của URL.')

class PinnedConnection(http.client.HTTPConnection):
    def __init__(self,host,port,ip,scheme,timeout):
        super().__init__(host,port,timeout=timeout);self.ip=ip;self.scheme=scheme
    def connect(self):
        family=socket.AF_INET6 if ':' in self.ip else socket.AF_INET
        sock=socket.socket(family,socket.SOCK_STREAM);sock.settimeout(self.timeout)
        try:
            sock.connect((self.ip,self.port))
            if self.scheme=='https':sock=ssl.create_default_context().wrap_socket(sock,server_hostname=self.host)
            self.sock=sock
        except Exception:sock.close();raise

def decode_html(raw,content_type):
    if raw.lstrip().startswith(b'%PDF-'):raise FetchError('not_html','URL trả về PDF, không phải HTML của trang web.')
    msg=Message();msg['content-type']=content_type
    encoding=msg.get_content_charset()
    if raw.startswith(codecs.BOM_UTF8):encoding='utf-8-sig'
    elif raw.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)):encoding='utf-16'
    if not encoding:
        m=re.search(br'<meta\b[^>]*charset\s*=\s*[\"\x27]?\s*([a-zA-Z0-9_-]+)',raw[:4096],re.I)
        encoding=m.group(1).decode('ascii') if m else 'utf-8'
    try:
        name=codecs.lookup(encoding).name
        if name not in {'utf-8','utf-8-sig','utf-16','utf-16-le','utf-16-be','cp1252','iso8859-1','iso8859-15','ascii'}:raise LookupError()
        text=raw.decode(name,errors='strict')
        if '\x00' in text or not text.strip():raise UnicodeError()
    except (LookupError,UnicodeError):raise FetchError('unsupported_encoding','Không giải mã được HTML bằng bộ mã hỗ trợ.')
    lower=text.lower()
    if 'pdf.js' in lower and 'viewer.html' in lower:raise FetchError('not_html','Nội dung là trình xem PDF, chưa phù hợp với bộ phân tích trang web.')
    if re.search(r'<title[^>]*>\s*(just a moment|attention required|access denied)',lower) or ('cf-chl-' in lower and 'challenge-platform' in lower):raise FetchError('blocked_page','Trang trả về bước chống bot hoặc chặn truy cập, chưa lấy được nội dung cần phân tích.')
    return text,name

def fetch_html(value,resolver=None,connection_factory=None):
    current=normalize_url(value);original=current;redirects=[];visited=set();started=time.monotonic()
    factory=connection_factory or PinnedConnection
    for hop in range(MAX_REDIRECTS+1):
        if current in visited:raise FetchError('redirect_loop','Trang chuyển hướng lặp lại.')
        visited.add(current);p=urlsplit(current);port=p.port or (443 if p.scheme=='https' else 80)
        ips=resolve_public(p.hostname,port,resolver)
        # Connect directly to a checked IP; TLS still verifies the original hostname.
        conn=factory(p.hostname,port,ips[0],p.scheme,6)
        try:
            target=urlunsplit(('', '',p.path or '/',p.query,''))
            conn.request('GET',target,headers={'Host':p.netloc,'User-Agent':'QRPhishingResearch/1.0','Accept':'text/html,application/xhtml+xml','Accept-Encoding':'identity','Connection':'close'})
            response=conn.getresponse()
            if sum(len(k)+len(v) for k,v in response.getheaders())>32768:raise FetchError('response_too_large','Phản hồi HTTP có phần đầu quá lớn.')
            if response.status in (301,302,303,307,308):
                if hop>=MAX_REDIRECTS:raise FetchError('too_many_redirects','Trang chuyển hướng quá số lần cho phép.')
                location=response.getheader('Location')
                if not location:raise FetchError('invalid_redirect','Phản hồi chuyển hướng thiếu URL đích.')
                new=normalize_url(urljoin(current,location));redirects.append({'from':current,'to':new});current=new;continue
            if response.status!=200:raise FetchError('http_error',f'Trang trả HTTP {response.status}; chưa có nội dung phù hợp để phân tích.')
            content_type=response.getheader('Content-Type','');mime=content_type.split(';',1)[0].strip().lower()
            if mime not in ('text/html','application/xhtml+xml'):raise FetchError('not_html','URL không trả về nội dung HTML được hỗ trợ.')
            if response.getheader('Content-Encoding','identity').lower().strip() not in ('identity',''):raise FetchError('unsupported_encoding','Máy chủ trả nội dung nén ngoài chế độ tải hiện tại.')
            length=response.getheader('Content-Length')
            if length and (not length.isdecimal() or int(length)>MAX_BYTES):raise FetchError('response_too_large','HTML vượt giới hạn tải 2 MiB hoặc có kích thước không hợp lệ.')
            chunks=[];total=0
            while True:
                if time.monotonic()-started>15:raise FetchError('fetch_timeout','Quá thời gian tải HTML.')
                chunk=response.read(min(65536,MAX_BYTES+1-total))
                if not chunk:break
                total+=len(chunk)
                if total>MAX_BYTES:raise FetchError('response_too_large','HTML vượt giới hạn tải 2 MiB.')
                chunks.append(chunk)
            text,encoding=decode_html(b''.join(chunks),content_type)
            return {'status':'ok','original_url':original,'final_url':current,'redirects':redirects,'html':text,'bytes_received':total,'encoding':encoding,'elapsed_ms':round(1000*(time.monotonic()-started),1)}
        except FetchError:raise
        except ssl.SSLCertVerificationError as e:
            detail='Chứng chỉ HTTPS của trang đã hết hạn.' if e.verify_code==10 else 'Chứng chỉ HTTPS của trang không hợp lệ.'
            raise FetchError('tls_error',detail+' Không lấy được HTML để chạy mô hình B.')
        except ssl.SSLError:raise FetchError('tls_error','Không xác thực được kết nối HTTPS của trang; mô hình B cần HTML.')
        except (socket.timeout,TimeoutError):raise FetchError('fetch_timeout','Quá thời gian kết nối hoặc tải HTML.')
        except (OSError,http.client.HTTPException):raise FetchError('connection_error','Không kết nối hoặc đọc được phản hồi từ trang.')
        finally:conn.close()
    raise FetchError('too_many_redirects','Trang chuyển hướng quá nhiều.')
