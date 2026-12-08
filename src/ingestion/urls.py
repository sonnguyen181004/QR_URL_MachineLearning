"""Shared syntax checks for typed URLs and decoded QR payloads (no network)."""
import ipaddress,re
from urllib.parse import urlsplit,urlunsplit,quote

class InputError(ValueError):
    def __init__(self,code,message):super().__init__(message);self.code=code;self.message=message

def url_for_model(value):
    """Accept unusual HTTP URLs for lexical analysis without authorizing a network fetch."""
    if not isinstance(value,str) or not value.strip():raise InputError('invalid_url','Hãy nhập một URL HTTP hoặc HTTPS.')
    value=value.lstrip('\ufeff').strip()
    if len(value)>16384 or any(ord(c)<32 or ord(c)==127 for c in value):raise InputError('invalid_url','URL quá dài hoặc chứa ký tự điều khiển.')
    try:
        parsed=urlsplit(value)
        if parsed.scheme.lower() not in ('http','https') or not parsed.hostname:raise ValueError()
        parsed.port  # Feature extractor needs a parseable port declaration.
    except (ValueError,UnicodeError):raise InputError('invalid_url','Không xác định được hostname HTTP/HTTPS để phân tích.')
    return value

def normalize_url(value,allow_userinfo=False):
    if not isinstance(value,str) or not value.strip():raise InputError('invalid_url','Hãy nhập URL đầy đủ, bắt đầu bằng https:// hoặc http://.')
    value=value.lstrip('\ufeff').strip()
    if len(value)>16384:raise InputError('invalid_url','URL quá dài.')
    if any(ord(c)<33 or ord(c)==127 for c in value) or '\\' in value:raise InputError('invalid_url','URL chứa khoảng trắng, ký tự điều khiển hoặc dấu gạch chéo không hợp lệ.')
    try:
        p=urlsplit(value)
        if p.scheme.lower() not in ('http','https') or not p.hostname:raise ValueError()
        if (p.username is not None or p.password is not None) and not allow_userinfo:raise InputError('invalid_url','URL chứa @ chỉ được phân tích bằng mô hình A; không tải HTML từ URL này.')
        host=p.hostname.rstrip('.').lower().encode('idna').decode('ascii')
        if '%' in host:raise ValueError()
        try:ip=ipaddress.ip_address(host);host=ip.compressed
        except ValueError:
            if len(host)>253 or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in host.split('.')):raise ValueError()
        port=p.port
        if port is not None and port != (443 if p.scheme.lower()=='https' else 80):raise InputError('unsupported_port','Bản này chỉ phân tích HTTP cổng 80 và HTTPS cổng 443.')
        netloc=('['+host+']') if ':' in host else host
        if port is not None:netloc+=':'+str(port)
        if p.username is not None and allow_userinfo:netloc=p.netloc.rsplit('@',1)[0]+'@'+netloc
        # Keep URL syntax and existing escapes; percent-encode Unicode path/query.
        for s in (p.path,p.query,p.fragment):
            if re.search(r'%(?![0-9a-fA-F]{2})',s):raise ValueError()
        parts=[quote(s,safe="/%:@!$&'()*+,;=-._~?[]") for s in (p.path or '/',p.query,p.fragment)]
        return urlunsplit((p.scheme.lower(),netloc,*parts))
    except InputError:raise
    except (ValueError,UnicodeError):raise InputError('invalid_url','URL không đúng định dạng HTTP hoặc HTTPS.')
