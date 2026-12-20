"""Learn editing measurements from a local reference without copying its content.
The profiles never contain original frames, dialogue, audio or input paths.
"""
from __future__ import annotations
from core import *
import statistics, functools
import numpy as np
from vendor.study import study
from vendor.study.media import duration,probe,streams
def ref_folder():return DATA/'Nhip-dung'
def profiles():
    specs=read(HERE/'coach/rhythms.json',[])
    folder=ref_folder()
    if folder.is_dir():
        for f in sorted(folder.glob('ref-????????????????????.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:30]:
            if f.is_symlink():continue
            q=read(f,{})
            if isinstance(q,dict) and q.get('id')==f.stem and q.get('style') in ('yellow','clean','cinema') and isinstance(q.get('pace'),(float,int)) and 1.65<=q['pace']<=5.8 and isinstance(q.get('name'),str):specs.append(q)
    return specs
def chosen(o):
    tag=o.get('rhythm','auto')
    if tag=='auto' or not isinstance(tag,str):return None
    return next((x for x in profiles() if x['id']==tag),None)
def panel_samples(path,secs):
    # Use independent frames at even intervals. Detect a repeated, wide fill behind text.
    import cv2 as cv
    cv.setNumThreads(1)
    cap=cv.VideoCapture(str(path));yellow=white=large=0;count=0
    try:
        for t in np.linspace(secs*.045,secs*.95,17):
            cap.set(cv.CAP_PROP_POS_MSEC,float(t)*1000);ok,im=cap.read()
            if not ok:continue
            im=cv.resize(im,(216,384),interpolation=cv.INTER_AREA)
            hsv=cv.cvtColor(im,cv.COLOR_BGR2HSV)
            y=cv.inRange(hsv,(18,112,188),(37,255,255))
            w=cv.inRange(hsv,(0,0,207),(180,45,255))
            def bands(mask):
                # A caption bar is sustained for several rows and intersects the middle of the screen.
                q=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((3,4),np.uint8))
                n,_,st,_=cv.connectedComponentsWithStats(q)
                bar=card=False
                for left,top,bw,bh,pix in st[1:]:
                    if left+int(bw*.32)>108 or left+int(bw*.68)<108 or pix<.36*bw*bh:continue
                    if 189<=top<=313 and 47<=bw<=211 and 7<=bh<=46 and bw/bh>2.2:bar=True
                    if 32<=top<=211 and 133<=bw<=206 and 52<=bh<285 and pix>.59*bw*bh:card=True
                return bar,card
            is_white,card=bands(w)
            count+=1;yellow+=int(bands(y)[0]);white+=int(is_white);large+=int(card)
    finally:cap.release()
    return dict(samples=count,yellow=yellow,white=white,cards=large)
def summarize(obs,panels,name,tag):
    length=float(obs['duration_s']);markers=[0.]
    for v in obs['change_candidates_s']:
        if float(v)-markers[-1]>.30 and float(v)<length:markers.append(float(v))
    diffs=[b-a for a,b in zip(markers,markers[1:]+[length]) if b-a>.25]
    n=len(markers)-1;enough=n>=3 and len(diffs)>3
    median=round(statistics.median(diffs),2) if enough else None
    f=max(1,panels['samples'])
    style='yellow' if panels['yellow']>=.34*f and panels['yellow']>panels['white'] else 'clean' if panels['white']>=.29*f else 'cinema'
    card=panels['cards']>.40*f and not enough
    # Fast hand and camera movements produce extra candidates, especially for food.
    # Leave time for Vietnamese captions and never force every detected discontinuity.
    pace=round(min(5.8,max(1.85,median)),2) if median else 4.25
    return dict(id=tag,name=name,style=style,pace=pace,median=median,changes=n,duration=round(length,2),
        panels=panels,layout='cards' if card else 'video',threshold=.235,version=1)
def measure(path,name,tag):
    info=probe(path);streams_v=streams(info,'video')
    if len(streams_v)!=1:raise Problem('Chọn một video mẫu có một luồng hình.')
    if not 3<=duration(info,streams_v[0])<=605:raise Problem('Chọn đoạn mẫu dài từ 3 giây đến 10 phút.')
    step(12,'Đo các lần hình thay đổi trong video mẫu')
    obs=study(path,threshold=.235)
    step(71,'Đọc bố cục và màu nền sau chữ')
    panels=panel_samples(path,float(obs['duration_s']))
    if panels['samples']<5:raise Problem('Không đọc được đủ khung hình trong video mẫu.')
    return summarize(obs,panels,name,tag)
def remember(req):
    files=req.get('files',[])
    if not isinstance(files,list) or len(files)!=1:raise Problem('Chọn một video làm mẫu.')
    p=assert_local_media(files[0])
    if p.suffix.lower() not in ('.mp4','.m4v','.mov','.mkv','.webm'):raise Problem('Dùng MP4, MOV, M4V, MKV hoặc WebM.')
    from resources import shared_machine
    folder=ref_folder();folder.mkdir(exist_ok=True,parents=True)
    with runlock(),shared_machine(folder):
        tag='ref-'+key(file_sha(p))
        result=measure(p,plain(req.get('name') or p.stem,41) or 'Nhịp riêng',tag)
        write(folder/(tag+'.json'),result)
    step(100,'Đã lưu nhịp và bố cục tham khảo trên Mac')
    return dict(measured=result,profiles=profiles())
def accent_marks(cuts,plan,b,o):
    spec=chosen(o)
    if not spec or b.get('kind') in ('comic','threads') or spec.get('layout')=='cards':return
    for c,row in zip(cuts,plan):
        # Cut in only where no second character, caption, or frame edge needs protecting.
        if c.get('handCoverage') or c.get('framed') or c.get('kind')!='video' or c.get('camera')=='wide' or c.get('cropHeight',1920)<1720:continue
        span=c['frame_out']-c['frame_in'];pace=spec['pace']
        if span<30*pace*1.52:continue
        count=min(2,max(1,round(span/(30*pace))-1))
        points=[int(round(v[1]*30))-c['frame_in'] for v in row.get('words',[])[1:]]
        choices=[];minimum=round(30*max(1.10,pace*.65))
        for k in range(count):
            goal=span*(k+1)/(count+1)
            selects=[v for v in points if (choices[-1] if choices else 0)+minimum<=v<=span-minimum and abs(goal-v)<17]
            if selects:choices.append(min(selects,key=lambda x:abs(x-goal)))
        if choices:c.update(accents=choices,magnify=1.112 if pace>2 else 1.138)
def zoom(c,frame):
    return min(1.15,max(1.,float(c.get('magnify',1)))) if sum(int(j<=frame) for j in c.get('accents',[]))%2 else 1.
def run(argv):
    if len(argv)!=1:raise Problem('Cần đúng một đường dẫn mẫu.')
    return remember(dict(files=argv))
