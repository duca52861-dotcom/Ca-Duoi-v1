"""Transcribe the *source* on this Mac. Voice-to-subtitle timing uses a separate small model."""
from __future__ import annotations
from core import *
import functools
from resources import room,Budget,sample
REV='5359861c739e955e79d9a303bcbc70fb988958b1'
SHA='394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2'
SIZE=574041195
TURBO=DATA/'Models.noindex/Whisper-Turbo/ggml-large-v3-turbo-q5_0.bin'
SMALL=R/'models/ggml-small-q5_1.bin'
@functools.lru_cache(maxsize=1)
def valid_hash(path,mtime):return file_sha(path)==SHA
def ready(verify=False):
    try:
        got=read(TURBO.parent/'verified.json',{})
        stat=TURBO.stat()
        return (got.get('revision')==REV and TURBO.is_file() and not TURBO.is_symlink() and
              stat.st_size==SIZE and (not verify or valid_hash(TURBO,stat.st_mtime_ns)))
    except (OSError,ValueError):return False
def listen(audio,out,job,seconds,language,read_srt):
    use_large=room('transcribe') and ready(True)
    candidates=([(TURBO,'Whisper Turbo')] if use_large else [])+[(SMALL,'Whisper')]
    for model,name in candidates:
        require_memory()
        if name=='Whisper Turbo':step(21,'Nghe tiếng gốc bằng Whisper large v3 Turbo trên Mac')
        timeout=150+int(seconds*2)
        dest=out.with_suffix('.srt')
        if dest.is_symlink():raise Problem('Đường dẫn phụ đề không hợp lệ.')
        if dest.is_file():dest.unlink()
        try:
            args=['whisper-cli','-m',str(model),'-f',str(audio),'-l',language,'-t','3','-osrt','-of',str(out),'-np']
            log=out.with_suffix('.turbo.log' if name=='Whisper Turbo' else '.log')
            with log.open('wb') as debug:
                with sp.Popen(args,stdin=sp.DEVNULL,stdout=debug,stderr=debug,pass_fds=inherited_lock()) as process:
                    with Budget(job,process,name,timeout):
                        try:rc=process.wait(timeout=timeout+6)
                        except sp.TimeoutExpired:
                            process.kill();process.wait();raise
            if rc or not dest.is_file():continue
            rows=read_srt(dest)
            if rows or name=='Whisper':return rows,name
        except (sp.TimeoutExpired,Problem,ValueError,OSError):
            if name=='Whisper' or pressure()>1:raise
    raise Problem('Chưa nhận được lời thoại từ video.')

