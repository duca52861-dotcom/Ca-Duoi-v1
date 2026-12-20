"""Create a short, uncaptioned reference from a previously registered shot.

Only an existing job and an integer observation can be requested. No URL or
filename is accepted from the web view. Key off the source digest and the
observed time to avoid reusing audio from an earlier item.
"""
from __future__ import annotations
from core import *

def plan(job,number):
    if type(number) is not int or not 0<number<=5000:raise Problem('Mốc hình không hợp lệ.')
    shots=read(job/'observations.json',[]) or read(job/'shots.json',[])
    b=read(job/'sources.json',{})
    if b.get('kind')!='story':raise Problem('Chỉ có thể nghe và xem lại cảnh video gốc.')
    shot=next((x for x in shots if x.get('id')==number and x.get('kind')=='video'),None)
    if not shot:raise Problem('Không tìm thấy cảnh video này trong dự án.')
    idx=shot.get('asset')
    if type(idx) is not int or not 0<=idx<len(b.get('assets',[])):raise Problem('Thiếu tư liệu khớp mốc hình.')
    item=b['assets'][idx]
    f=Path(item.get('path') or '')
    if not f.is_absolute() or f.suffix.lower() not in VEXT or f.is_symlink() or not f.is_file():
        raise Problem('Cần tệp gốc trên máy, có thể tệp đã bị di chuyển.')
    if f.stat().st_size!=item.get('bytes') or not re.fullmatch(r'[0-9a-f]{64}',item.get('sha256','')):
        raise Problem('Tệp gốc đã thay đổi. Hãy chọn lại nguồn.')
    t=shot.get('at');d=shot.get('duration')
    if not all(type(a) in (int,float) and math.isfinite(a) for a in (t,d)) or not 0<=t<d<=15000:
        raise Problem('Mốc hình nằm ngoài video.')
    # Centre the reference around the chosen action, with extra context before
    # and after it. Move back from the ending so a last frame is still usable.
    start=round(max(0,min(t-2.7,d-6.2)),3);length=round(min(d-start,6.2),3)
    if length<.25:raise Problem('Cảnh quá ngắn để xem lại.')
    ident=key((item['sha256'],number,start,length,1))
    return f,item['sha256'],dict(job=job.name,scene=number,at=t,start=start,length=length,
                                portrait=shot.get('height',0)>shot.get('width',0),key=ident)
def make(job,number):
    f,digest,info=plan(job,number)
    root=job/'Xem-lai.noindex'
    if root.is_symlink():raise Problem('Thư mục xem lại không hợp lệ.')
    root.mkdir(mode=0o700,exist_ok=True)
    out=root/(info['key']+'.mp4')
    if out.is_symlink():raise Problem('Đường dẫn xem lại không hợp lệ.')
    # A finished snippet always has the previously verified source's bytes.
    if out.is_file() and out.stat().st_size>2048:return info
    if file_sha(f)!=digest:raise Problem('Nội dung tệp gốc đã thay đổi. Hãy chọn lại nguồn.')
    temp=root/('.'+uuid.uuid4().hex+'.mp4')
    try:
        command(['ffmpeg','-nostdin','-loglevel','error','-threads','2','-protocol_whitelist','file,pipe',
            '-ss',str(info['start']),'-i',f,'-t',str(info['length']),'-map','0:v:0','-map','0:a:0?',
            '-vf','scale=960:960:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,fps=30',
            '-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','22',
            '-threads','2','-c:a','aac','-ac','2','-ar','48000','-b:a','112k','-sn','-dn','-map_metadata','-1',
            '-map_chapters','-1','-movflags','+faststart','-n',temp],timeout=65)
        if not temp.is_file() or temp.stat().st_size<2048:raise Problem('Không đọc được cảnh gốc.')
        temp.chmod(0o600);temp.replace(out)
    finally:temp.unlink(missing_ok=True)
    return info
