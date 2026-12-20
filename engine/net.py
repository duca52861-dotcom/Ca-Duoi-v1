"""GET-only catalog reader. No account data in media sessions, file names or logs."""
from __future__ import annotations
from core import *
from urllib.parse import urlparse, urlencode, quote, urljoin
import threading, html
ORIGINS=('www.nps.gov','archive.org','morevnaproject.org','oceanexplorer.noaa.gov','blender.org','wikimedia.org','wikipedia.org','openverse.org','peppercarrot.com','threads.com','threads.net','news.google.com','trends.google.com','hn.algolia.com','creativecommons.org','staticflickr.com','flickr.com','pexels.com','images-assets.nasa.gov','images-api.nasa.gov','nasa.gov','metmuseum.org','metmuseumimages.org','artic.edu','media.githubusercontent.com')
UA='CaDuoi/1.0 (macOS; local video commentary, public data)'
def permit(url):
    p=urlparse(url);h=p.hostname or ''
    if p.scheme!='https' or p.username is not None or p.password is not None or p.port not in (None,443) or not any(h==a or h.endswith('.'+a) for a in ORIGINS):raise Problem('Liên kết không nằm trong danh sách kho tư liệu được hỗ trợ.')
    return url
def cooldown_path(url):
    return DATA/'Gioi-han'/(key(urlparse(url).hostname)+'.json')
def hold(url):
    left=read(cooldown_path(url),{}).get('until',0)-time.time()
    if left>0:raise Problem(f'{urlparse(url).hostname} đang giới hạn tải (429). Chờ khoảng {math.ceil(left/60)} phút.')
def limited(url,headers):
    from email.utils import parsedate_to_datetime
    value=re.findall(r'^retry-after:\s*([^\r\n]+)',headers,re.I|re.M)
    delay=900
    if value:
        raw=value[-1].strip()
        try:delay=int(raw) if raw.isdecimal() else int(parsedate_to_datetime(raw).timestamp()-time.time())
        except (TypeError,ValueError,OverflowError):pass
    path=cooldown_path(url)
    write(path,dict(host=urlparse(url).hostname,until=max(time.time()+max(delay,60),read(path,{}).get('until',0))))
def strip_tags(t,limit=220):return plain(html.unescape(re.sub(r'<[^>]*>',' ',str(t or ''))),limit)
def fetch(url, dest=None, cap=5_500_000, timeout=22, byte_range=None):
    """Use macOS curl with TLS checks; redirects are inspected before each hop."""
    for n in range(6):
        permit(url);hold(url)
        with tempfile.TemporaryDirectory(prefix='ca-duoi-net-') as temp:
            tmp=Path(temp);h=tmp/'headers';out=Path(dest) if dest else tmp/'data'
            args=['/usr/bin/curl','-q','--globoff','--compressed','-sS','--proto','=https','--connect-timeout','8','--max-time',str(timeout),'--max-filesize',str(cap),'-A',UA,'-D',str(h),'-w','%{http_code}','-o',str(out)]
            if byte_range:args+=['-r',byte_range]
            if dest:
                args+=['--speed-limit','8000','--speed-time','50']
                req=sp.Popen(args+['--url',url],stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    while True:
                        try:
                            raw,err=req.communicate(timeout=4.0)
                            req=sp.CompletedProcess(args,req.returncode,raw,err)
                            break
                        except sp.TimeoutExpired:
                            count=out.stat().st_size if out.exists() else 0
                            step(12,f'Đang tải tư liệu · {count/1e6:.1f} MB từ {urlparse(url).hostname}')
                finally:
                    if isinstance(req,sp.Popen) and req.poll() is None:req.terminate();req.wait(timeout=4)
            else:req=sp.run(args+['--url',url],capture_output=True,timeout=timeout+5)
            code=req.stdout.decode(errors='replace')[-3:]
            if code=='429':limited(url,h.read_text('latin1') if h.exists() else '')
            if req.returncode:
                if req.returncode==63:raise Problem('Tư liệu vượt giới hạn dung lượng của lượt dựng.')
                raise Problem(f'Không tải được dữ liệu từ {urlparse(url).hostname} (mạng {req.returncode}).')
            if code in ('301','302','303','307','308'):
                matches=re.findall(r'^location:\s*([^\r\n]+)',h.read_text('latin1'),re.I|re.M)
                if not matches:raise Problem('Chuyển hướng thiếu địa chỉ.')
                url=urljoin(url,matches[-1].strip());continue
            if code not in ('200','206') or not out.exists():raise Problem(f'{urlparse(url).hostname} trả mã {code}.')
            if out.stat().st_size>cap:raise Problem('Nội dung vượt giới hạn của lượt tải này.')
            return out if dest else out.read_bytes()
    raise Problem('Kho tư liệu chuyển hướng quá nhiều lần.')
def get(url,params=None,timeout=20):
    uri=url+('?'+urlencode(params,doseq=True) if params else '')
    return fetch(uri,timeout=timeout).decode('utf8','replace')
def api(url,params=None,timeout=20):
    try:z=json.loads(get(url,params,timeout))
    except json.JSONDecodeError:raise Problem('Máy chủ chưa trả dữ liệu đọc được.')
    if not isinstance(z,dict) or 'error' in z:raise Problem('Kho tư liệu chưa có kết quả hợp lệ.')
    return z
def video_file(url,tmp,expected,cap):
    """Recover an interrupted HTTP transfer only when the publisher sends matching ranges."""
    import shutil
    t0=time.monotonic();last_error=None
    with tempfile.TemporaryDirectory(dir=tmp.parent,prefix='.segment-') as folder:
        folder=Path(folder)
        for attempt in range(4):
            dest=folder/'piece'
            offset=tmp.stat().st_size if tmp.is_file() else 0
            if offset==expected:return
            if offset>expected:tmp.unlink();offset=0
            current=url
            for hop in range(6):
                permit(current);hold(current);dest.unlink(missing_ok=True);headers=folder/'headers'
                remaining=min(2100,max(120,60+int(expected/145000)))-(time.monotonic()-t0)
                if remaining<3:raise Problem('Kho gửi chậm. Đã giữ phần tải dở để tiếp tục lần sau.')
                args=['/usr/bin/curl','-q','--globoff','-sS','--proto','=https','--connect-timeout','10','--max-time',str(int(remaining)),'--max-filesize',str(cap),'-A',UA,'-D',str(headers),'-o',str(dest),'--speed-limit','6500','--speed-time','40']
                if offset:args+=['--range',str(offset)+'-']
                inst=sp.Popen(args+['--url',current],stdout=sp.DEVNULL,stderr=sp.PIPE)
                try:
                    while True:
                        try:
                            _,err=inst.communicate(timeout=3.5);break
                        except sp.TimeoutExpired:
                            size=offset+(dest.stat().st_size if dest.is_file() else 0)
                            step(10+min(6,6*size/expected),f'Tải tư liệu · {size/1e6:.1f} / {expected/1e6:.1f} MB · {urlparse(current).hostname}')
                finally:
                    if inst.poll() is None:inst.terminate();inst.wait(timeout=6)
                lines=headers.read_text('latin1') if headers.is_file() else ''
                parts=re.findall(r'^HTTP/[0-9.]+\s+(\d{3})',lines,re.M)
                code=parts[-1] if parts else '000'
                if code in ('301','302','303','307','308'):
                    loc=re.findall(r'^location:\s*([^\r\n]+)',lines,re.M|re.I)
                    if not loc:raise Problem('Chuyển hướng thiếu địa chỉ.')
                    current=urljoin(current,loc[-1].strip());continue
                if code=='429':limited(current,lines)
                if code in ('403','401','429','404','410','451'):raise Problem(f'{urlparse(current).hostname} trả mã {code}.')
                if code not in ('200','206') or not dest.exists() or not dest.stat().st_size:
                    last_error='Chưa nhận đủ dữ liệu từ kho (HTTP '+code+').';break
                if code=='206':
                    cr=re.findall(r'^content-range:\s*bytes (\d+)-(\d+)/(\d+)',lines,re.I|re.M)
                    if not cr or int(cr[-1][0])!=offset or int(cr[-1][2])!=expected:raise Problem('Thông tin tiếp tục tải không khớp với tệp gốc.')
                if code=='200' and offset:
                    if dest.stat().st_size<=offset:raise Problem('Kho này không hỗ trợ tiếp tục tải.')
                    tmp.unlink(missing_ok=True);offset=0
                if offset+dest.stat().st_size>expected:raise Problem('Kích thước tệp khác thông tin trên kho.')
                with dest.open('rb') as src,tmp.open('ab') as dst:shutil.copyfileobj(src,dst,length=1024*1024)
                if tmp.stat().st_size==expected:return
                last_error='Mạng gián đoạn. Lần sau máy sẽ tiếp tục tệp này.';break
            if time.monotonic()-t0>57 and (not tmp.exists() or tmp.stat().st_size<1_250_000):break
            step(12,'Tiếp tục tải bản gốc sau gián đoạn mạng')
    raise Problem(last_error or 'Chưa tải xong video từ kho.')
def cached(url,ext,cap=395_000_000,sha1=None,refresh=False,expected=None):
    dirs()
    ext=ext.lower()
    if ext not in VEXT|IEXT:raise Problem('Định dạng tư liệu chưa được hỗ trợ.')
    out=CACHE/(key(url)+ext)
    if not refresh and out.is_file() and out.stat().st_size>1024 and (not expected or out.stat().st_size==expected):
        if not sha1:return out,True
        with out.open('rb') as src:
            if hashlib.file_digest(src,'sha1').hexdigest()==sha1:return out,True
    if shutil.disk_usage(CACHE).free<cap+2_000_000_000:raise Problem('Hãy để trống thêm dung lượng trên Mac trước khi tải.')
    tmp=out.with_name('.'+out.name+'.'+uuid.uuid4().hex[:5]+'.part')
    resume=bool(expected and ext in VEXT)
    if resume:
        loc=DATA/'Tai-do';loc.mkdir(exist_ok=True)
        tmp=loc/(key(str(url)+'#'+str(expected)) +'.part')
    verified=False
    try:
        if resume:
            with (loc/(tmp.stem+'.lock')).open('ab') as lock:
                try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:raise Problem('Tệp này đang được tải bởi một lượt khác.')
                video_file(url,tmp,expected,cap)
        else:fetch(url,tmp,cap,min(360,max(42,int(cap/200000)+32)))
        if expected and tmp.stat().st_size!=expected:raise Problem("Tư liệu tải chưa đủ. Đang thử nguồn khác.")
        if tmp.stat().st_size<1024:raise Problem('Tệp tải về không có đủ dữ liệu.')
        verified=True
        if sha1:
            with tmp.open('rb') as f:
                if hashlib.file_digest(f,'sha1').hexdigest()!=sha1:raise Problem('Tệp tải về không khớp bản công bố của kho nguồn.')
        if ext in VEXT:
            from vendor.recap.media import video_info
            try:info=video_info(tmp)
            except Exception:raise Problem('Không giải mã được video vừa tải.')
            if min(info['width'],info['height'])<164 or info['duration']<1:raise Problem('Đoạn video vừa tải quá nhỏ hoặc ngắn.')
        if ext in IEXT:
            from PIL import Image
            with Image.open(tmp) as im:
                if im.width*im.height>55_000_000 or min(im.size)<154:raise Problem('Kích cỡ ảnh không phù hợp.')
                im.verify()
        tmp.replace(out)
    finally:
        if not resume or verified:tmp.unlink(missing_ok=True)
    return out,False
def record(p,origin,creator,license,url,**opts):
    p=Path(p)
    return dict(path=str(p.absolute()),name=plain(origin,175),author=plain(creator,185),license=plain(license,75),url=compact_link(url),bytes=p.stat().st_size,sha256=file_sha(p),**opts)

