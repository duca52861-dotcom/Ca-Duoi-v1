"""Coordinate the Mac with Cá Mập V4 without touching V4's queue or settings."""
from __future__ import annotations
import ctypes as C, threading
from core import *

GIB=1024**3
MIB=1024**2
SHARED=Path.home()/'Library/Caches/CaMap-V4/machine.lock'
# VM and per-task counters use the same definitions as Ca-Map-V4/camap/governor.py.
class Mac:
    def __init__(self):
        self.lib=C.CDLL('/usr/lib/libSystem.B.dylib',use_errno=True)
        self.host=self.lib.mach_host_self()
        self.page=os.sysconf('SC_PAGE_SIZE')
        self.mem=self.number('hw.memsize',C.c_uint64).value
    def number(self,k,typ):
        x=typ();n=C.c_size_t(C.sizeof(x))
        if self.lib.sysctlbyname(k.encode(),C.byref(x),C.byref(n),None,0):raise OSError(k)
        return x
    def usage(self,pid):
        data=(C.c_uint64*64)()
        return data[9] if self.lib.proc_pid_rusage(pid,2,C.byref(data))==0 else 0
    def read(self,pid=None):
        vm=(C.c_uint32*38)();n=C.c_uint32(38)
        if self.lib.host_statistics64(self.host,4,C.byref(vm),C.byref(n)) or n.value<36:raise OSError('VM counters')
        free=max(0,self.mem-(vm[3]+vm[32]+vm[35])*self.page)
        return dict(available=round(free/GIB,3),total=round(self.mem/GIB,2),pressure=self.number('kern.memorystatus_vm_pressure_level',C.c_int).value,
                    swap=round(self.number('vm.swapusage',C.c_uint64*4)[2]/MIB,1),footprint=round(self.usage(pid or os.getpid())/MIB,1))
def sample(pid=None):
    try:return Mac().read(pid)
    except (OSError,AttributeError):return dict(available=0,total=0,pressure=pressure(),swap=0,footprint=0)
def room(style):
    s=sample()
    return s['pressure']==1 and s['available']>={'vlm9':8.6,'vlm4':4.6,'text4':3.65,'coach4':3.55,'ssd':5.5,'speech':1.5,'transcribe':3.0}.get(style,2)
def choices(writer):
    return (['vlm9'] if writer=='quality' and nine_ready() and room('vlm9') else [])+['vlm4']

def wait_model(style,seconds=24):
    # Recheck both availability and pressure after the previous child exits.
    if room(style):return True
    started=time.monotonic();notified=False
    while time.monotonic()-started<seconds:
        s=sample()
        if s['pressure']>=4 or not s.get('total'):return False
        if not notified:
            step(29 if style=='vlm4' else 55,'Chờ macOS nhả bộ nhớ · giữ mức tối thiểu Qwen 4B')
            notified=True
        time.sleep(.65)
        if room(style):return True
    return False
def log_sample(job,phase,**kw):
    with (job/'resources.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'at':now(),'phase':phase,**kw},ensure_ascii=False,separators=(',',':'))+'\n')
@contextmanager
def shared_machine(job,timeout=180,path=None):
    p=Path(path or SHARED);p.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
    start=time.monotonic();next_notice=0
    with p.open('a+') as f:
        while True:
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:
                # If V4 left a live process group, the kernel lock is not enough.
                f.seek(0);pg=f.read().strip()
                if not pg:break
                if not pg.isdecimal() or int(pg)<2:raise Problem('Dấu tiến trình Cá Mập V4 không hợp lệ. Mở Cá Mập để kiểm tra.')
                try:os.killpg(int(pg),0)
                except ProcessLookupError:break
                except PermissionError:pass
                fcntl.flock(f,fcntl.LOCK_UN)
            elapsed=time.monotonic()-start
            if elapsed>=timeout:raise Problem('Cá Mập V4 vẫn đang dùng máy. Đã giữ tư liệu, bấm Thử lại khi máy rảnh.')
            if elapsed>=next_notice:
                step(17,'Chờ Cá Mập V4 nhả máy · không nạp hai mô hình cùng lúc')
                next_notice=elapsed+8
            time.sleep(.7)
        log_sample(job,'acquired',wait=round(time.monotonic()-start,2),**sample())
        try:yield f.fileno()
        finally:log_sample(job,'released',**sample())
class Budget:
    """Monitor even if a model hangs between output events. Terminate only our child."""
    def __init__(self,job,proc,label,timeout):
        self.job=job;self.proc=proc;self.label=label;self.timeout=timeout
        self.start=time.monotonic();self.stop=threading.Event();self.reason=''
        self.peak=0;self.maxPressure=1;self.delta=0
    def __enter__(self):
        self.initial=sample(self.proc.pid);self.minimum=self.initial['available']
        log_sample(self.job,self.label,stage='start',**self.initial)
        self.thread=threading.Thread(target=self.watch,daemon=True);self.thread.start()
        return self
    def watch(self):
        warned=0;critical=0;last=0;low=0
        while not self.stop.wait(.7):
            if self.proc.poll() is not None:return
            dt=time.monotonic()-self.start
            s=sample(self.proc.pid);self.peak=max(self.peak,s['footprint']);self.maxPressure=max(self.maxPressure,s['pressure'])
            low=(low+1) if s['total'] and s['available']<1.0 else 0
            self.delta=max(self.delta,s['swap']-self.initial['swap']);self.minimum=min(self.minimum,s['available'])
            warned=warned+1 if s['pressure']>=2 else 0
            critical=critical+1 if s['pressure']>=4 else 0
            if dt>self.timeout:self.reason='Đã lưu tiến độ vì mô hình vượt thời gian dự kiến.'
            elif critical or low>=3 or self.delta>=360 or (warned>=6 and self.delta>128) or warned>=28 or (s['available']<.6 and s['total']>0 and warned>=2):
                self.reason='Đã dừng mô hình trước khi Mac quá tải. Dữ liệu các cảnh đã được lưu trên SSD.'
            elif self.peak>{'text4':4800,'coach4':4350,'vlm4':5550,'vlm9':8030,'Qwen 35B SSD':8000,'Whisper Turbo':2900,'Whisper':1800}.get(self.label,8300):
                self.reason='Đã lưu tiến độ và nhả mô hình vì chạm mức RAM dự kiến.'
            if self.reason:
                if self.proc.poll() is None:
                    self.proc.terminate()
                    try:self.proc.wait(timeout=4)
                    except sp.TimeoutExpired:self.proc.kill()
                return
            if dt-last>=10:
                log_sample(self.job,self.label,stage='running',**s);last=dt
    def __exit__(self,exc_type,exc,trace):
        self.stop.set();self.thread.join(timeout=6)
        if self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=4)
            except sp.TimeoutExpired:self.proc.kill();self.proc.wait()
        log_sample(self.job,self.label,stage='end',seconds=round(time.monotonic()-self.start,2),peakMiB=self.peak,minAvailableGiB=self.minimum,swapGrowthMiB=round(self.delta,1),maxPressure=self.maxPressure,reason=self.reason,**sample())
        if self.reason and exc_type is None:raise Problem(self.reason)
def admission(job):
    # Never equate a selected SSD backend with a successful generation.
    # Collect numbers only. A dialogue or a local path must never enter the UI.
    attempted=used=False;denied=[];answered=0
    for p in sorted((job/'decisions').glob('*.log')):
        if p.is_symlink():continue
        try:
            with p.open('rb') as f:
                head=f.read(8192)
                if f.seek(0,2)>8192:
                    f.seek(-8192,2);head+=f.read()
            raw=head.decode('utf-8','ignore')
        except OSError:continue
        if 'resolved=ssd' not in raw:continue
        attempted=True
        if 'Qwen guarded cache froze at 0 expert slots' in raw and 'prefill failed at position 0' in raw:
            match=re.search(r'Qwen slab admission decision=deny[^\n]{0,150}?host ([0-9.]+)/([0-9.]+) GiB',raw)
            detail={}
            if match:
                try:
                    need,have=map(float,match.groups())
                    if 0<need<1000 and 0<=have<1000:detail=dict(need=need,have=have)
                except ValueError:pass
            denied.append(detail)
            continue
        if 'generation:' in raw and ('t/s' in raw or 'tokens/s' in raw):
            used=True;answered+=1
    return dict(attemptedSSD=attempted,usedSSD=used,writerStarts=answered,ssdDenials=len(denied),
                deniedSnapshot=denied[-1] if denied else {})
def load_hint(snapshot):
    if not snapshot.get('total'):return 'Chưa đọc được mức sử dụng bộ nhớ.'
    if snapshot.get('pressure',1)>=4:return 'Áp lực bộ nhớ rất cao. Ứng dụng tạm dừng nạp mô hình.'
    if snapshot.get('pressure',1)>=2:return 'macOS đang thu hồi bộ nhớ. Ứng dụng chờ trước khi nạp mô hình.'
    if snapshot['available']<3.65:return 'Áp lực bình thường, nhưng dung lượng dự phòng còn ít. Ứng dụng chưa thể nạp AI.'
    if snapshot['available']<4.6:return 'Áp lực bình thường. Bộ viết 4B có thể dùng mốc đã lưu. Việc đọc thêm hình cần chờ RAM.'
    if snapshot['available']<5.5:return 'Áp lực bình thường. Có thể thử Qwen 4B để xem hình và viết lời.'
    return 'Áp lực bình thường. Có thể thử 35B. Hebrus sẽ kiểm tra bộ đệm khi bắt đầu viết.'

def summary(job):
    try:logs=[json.loads(x) for x in (job/'resources.jsonl').read_text().splitlines() if x.strip()]
    except (ValueError,OSError):return {}
    peaks=[r for r in logs if r.get('stage')=='end']
    stops=list(dict.fromkeys(r['phase'] for r in peaks if r.get('reason') and ('quá tải' in r['reason'] or 'mức RAM' in r['reason'] or 'áp lực' in r['reason'])))
    return dict(**admission(job),pressureStops=stops,peakMiB=max([r['peakMiB'] for r in peaks] or [0]),maxPressure=max([r.get('maxPressure',r.get('pressure',1)) for r in logs] or [1]),
        swapGrowthMiB=max([r.get('swapGrowthMiB',0) for r in peaks] or [0]),
        models=list(dict.fromkeys(r['phase'] for r in peaks)),sequential=True,
        minAvailableGiB=min([r.get('minAvailableGiB',r.get('available',999)) for r in logs] or [0]),
        mlxPeakMiB=max([read(p,{}).get('peak_mib',0) for p in (job/'decisions').glob('view-*.json')] or [0]),
        systemSwapChangeMiB=round((logs[-1].get('swap',0)-logs[0].get('swap',0)),1) if logs else 0)
