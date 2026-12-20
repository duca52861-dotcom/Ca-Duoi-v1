"""Local process, persistence and audit utilities shared by the two workflows."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, math, os, re, shutil, signal, subprocess as sp, sys, tempfile, time, unicodedata, uuid
import fcntl
from contextlib import contextmanager
HERE=Path(__file__).resolve().parent
R=Path(os.environ.get("SHORTS_RUNTIME",Path.home()/'Library/Application Support/SubVox/Runtime'))
os.environ.update({'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'2','SHORTS_RUNTIME':str(R),'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1','TOKENIZERS_PARALLELISM':'false','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1','PATH':'/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin','PYTHONUNBUFFERED':'1','LC_ALL':'en_US.UTF-8'})
DATA=Path(os.getenv("CADUOI_DATA",Path.home()/'Library/Application Support/CaDuoi'))
LIB=Path(os.getenv("CADUOI_MOVIES",Path.home()/'Movies/Cá Đuối v1'))
CACHE=DATA/'Nguon'
OFFLINE=['/usr/bin/sandbox-exec','-p','(version 1)(allow default)(deny network*)']
VEXT={'.mp4','.webm','.mov','.mkv','.avi','.ogv','.m4v','.mpg','.mpeg','.mts','.ogg','.flv'}
IEXT={'.jpg','.png','.jpeg','.webp','.tif','.tiff','.heic','.bmp','.avif'}
VOICES=['Trúc Ly','Anh Khôi','Ngọc Linh','Minh Quân','Đức Trí','Mỹ Duyên','Quang Sơn','Ngọc Trân']
class Problem(Exception):
    """A recoverable, user-readable problem."""
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def emit(event,**kw):
    print(json.dumps(dict(event=event,**kw),ensure_ascii=False,separators=(',',':')),flush=True)
def step(value,label,**kw):
    emit('progress',progress=max(0,min(100,int(value))),label=label,**kw)
def key(s):
    return hashlib.sha256(str(s).encode()).hexdigest()[:20]
def plain(s,cap=500):
    return ' '.join(''.join(t for t in unicodedata.normalize('NFC',str(s or '')) if t.isprintable() or t.isspace()).split())[:cap]
def fold(s):
    t=unicodedata.normalize('NFKD',str(s or '').casefold().replace('đ','d'))
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in t if not unicodedata.combining(c))))
def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()
def read(p,default=None):
    try:return json.loads(Path(p).read_text('utf8'))
    except (ValueError,OSError):return default
def write(p,obj):
    p=Path(p);p.parent.mkdir(exist_ok=True,parents=True)
    t=p.with_name('.'+p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    t.write_text(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    t.replace(p)
    return p
def dirs():
    os.umask(0o077)
    for p in (LIB,DATA,CACHE):p.mkdir(parents=True,exist_ok=True)
def project():
    dirs()
    if shutil.disk_usage(LIB).free<2_000_000_000:raise Problem('Mac còn dưới 2 GB trống. Hãy giải phóng dung lượng rồi thử lại.')
    p=LIB/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:4]);p.mkdir()
    return p
def validated_job(name):
    if not re.fullmatch(r'\d{8}-\d{6}-[0-9a-f]{4}',str(name)):raise Problem('Mã bản dựng không hợp lệ.')
    d=LIB/name
    if not d.is_dir() or d.is_symlink() or d.resolve().parent!=LIB.resolve():raise Problem('Không tìm thấy bản dựng trên máy.')
    return d
@contextmanager
def runlock():
    dirs()
    with (DATA/'render.lock').open('a+') as file:
        try:fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Problem('Đã có một lượt dựng đang chạy. Thử lại khi lượt đó hoàn tất.')
        yield
def pressure():
    try:return int(sp.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level'],text=True))
    except Exception:return 1
def require_memory(active=False):
    # macOS may briefly report warning as MLX maps weights. Never load another worker
    # at warning level. A small existing worker can complete an inference unless critical.
    for i in range(13):
        level=pressure()
        if level==1 or (active and level==2):return
        if level>=4:break
        time.sleep(.65)
    if pressure()>1:raise Problem('Mac đang thiếu RAM. Đã lưu tiến độ. Đóng bớt ứng dụng rồi thử lại.')
def command(cmd,timeout=120,log=None,check=True,input=None):
    out=sp.run(list(map(str,cmd)),input=input,capture_output=True,timeout=timeout)
    if log:Path(log).write_bytes(out.stderr[-10000:])
    if check and out.returncode:
        raise Problem(f'{Path(str(cmd[0])).name} gặp lỗi. '+out.stderr.decode(errors='replace').strip()[-300:])
    return out
def safe_options(o):
    v=o.get('voice','Trúc Ly')
    if v not in VOICES:raise Problem('Hãy chọn một giọng tiếng Việt trong danh sách.')
    def number(k,default,a,b):
        x=float(o.get(k,default));return min(b,max(a,x)) if math.isfinite(x) else default
    return {'voice':v,'useLessons':bool(o.get('useLessons',True)),'storyMode':o.get('storyMode') if o.get('storyMode') in ('sequence','summary') else 'auto','guides':bool(o.get('guides',True)),'coach':bool(o.get('coach',True)),'speed':round(number('speed',1.04,.85,1.30),3),'seconds':int(number('seconds',75,60,165)),'count':int(number('count',4,1,8)),
            'rhythm':o.get('rhythm') if re.fullmatch(r'(?:fishing|food|ref-[a-f0-9]{20})',str(o.get('rhythm',''))) else 'auto',
            'style':o.get('style') if o.get('style') in ('auto','cinema','clean','yellow','comic') else 'auto',
            'channel':plain(o.get('channel'),32),'music':bool(o.get('music',True)),'motionOnly':bool(o.get('motionOnly',False)),'requireReplies':bool(o.get('requireReplies',False)),'original':bool(o.get('original',False)), 'transcribe':bool(o.get('transcribe',True)),
            'framing':o.get('framing') if o.get('framing') in ('fit','fill','auto') else 'auto',
            'order':o.get('order') if o.get('order') in ('source','likes','balanced') else 'balanced',
            'focus':plain(o.get('focus'),240),'topic':plain(o.get('topic'),120),'planOnly':bool(o.get('planOnly',False))}
def assert_local_media(p):
    f=Path(p).expanduser().resolve(strict=True)
    if not f.is_file() or f.suffix.lower() not in VEXT|IEXT:raise Problem('Tệp không thuộc định dạng video hoặc ảnh được hỗ trợ.')
    return f
def check_setup():
    tests={'Qwen 4B':R/'models/vlm4/model.safetensors','Bộ chọn khung 4B':HERE/'coach/edits.safetensors','Python MLX':R/'.vlm/bin/python',
        'Python':R/'.venv/bin/python','Giọng Việt':R/'models/vietnamese/runtime/bin/python','VieNeu':R/'scripts/vi_voice_worker.py','Apple Vision':HERE/'bin/scan-cards','Theo chủ thể':HERE/'bin/frame-center',
        'Whisper':R/'models/ggml-small-q5_1.bin','Phông chữ':HERE/'fonts/BeVietnamPro-Regular.ttf'}
    return {**{k:p.is_file() for k,p in tests.items()},**{k:bool(shutil.which(k)) for k in ['ffmpeg','ffprobe','whisper-cli','sandbox-exec']}}
def compact_link(s):return plain(s,700).split('?')[0].split('#')[0]
def check_duration(d):
    if not math.isfinite(d) or d<=0:raise Problem('Không đọc được độ dài tư liệu.')
    return d


QWEN9=Path(os.environ.get('CADUOI_QWEN9',Path.home()/'Library/Application Support/CaDuoi/Models.noindex/Qwen3.5-9B-4bit'))
def nine_ready():
    try:
        marker=read(QWEN9/'verified.json',{})
        return (marker.get('sha')=='8b2b98c00a6b4d291155e4890773ca8f769aee53' and
                all((QWEN9/name).is_file() for name in ('config.json','model.safetensors.index.json','tokenizer.json','chat_template.jinja')) and
                all((QWEN9/('model-%05d-of-00002.safetensors'%i)).stat().st_size==size for i,size in enumerate([5349771222,600449850],1)))
    except OSError:return False

def inherited_lock():
    try:
        n=int(os.environ.get('CADUOI_ML_LOCK','-1'))
        if n<3:return ()
        os.fstat(n);return (n,)
    except (ValueError,OSError):return ()
