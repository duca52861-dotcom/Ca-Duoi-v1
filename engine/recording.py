"""Extract evidence from a user's recording of single bright cards on a darker background.
Never use the input as the output video or its soundtrack. No login, tracking or browser data.
"""
from core import *
import cv2 as cv,numpy as np,itertools
from vendor.recap.media import video_info
cv.setNumThreads(2)
def rectangle(img):
    h,w=img.shape[:2]
    gray=cv.cvtColor(img,cv.COLOR_BGR2GRAY);mask=(gray>206).astype('uint8')
    v=(mask[:,round(w*.055):round(w*.945)].sum(axis=1)>round(w*.288)).astype('uint8')
    v=cv.morphologyEx(v,cv.MORPH_CLOSE,np.ones((max(8,round(h*.015)),1),'uint8')).ravel()
    boxes=[];a=0
    for is_on,g in itertools.groupby(v):
        n=len(list(g));z=a+n
        if is_on and .079*h<n<.825*h and a>h*.055 and z<h*.948:
            high=mask[a+3:z-3].mean(axis=0)>.48
            # Ignore isolated strokes of white type in the background.
            high=cv.morphologyEx(high.astype('uint8'),cv.MORPH_CLOSE,np.ones((9,1),'uint8')).ravel()
            x=0
            for active,cols in itertools.groupby(high):
                k=len(list(cols))
                if active and w*.55<k<w*.99 and abs(x+k/2-w/2)<w*.19:
                    reg=mask[a:z,x:x+k];white=reg.mean()
                    if .50<white<.995:boxes.append((x,a,x+k,z))
                x+=k
        a=z
    return max(boxes,key=lambda q:(q[3]-q[1])*(q[2]-q[0])) if boxes else None
def signature(frame,box):
    x,y,r,k=box
    panel=frame[y+2:k-2,x+4:r-4];gray=cv.cvtColor(panel,cv.COLOR_BGR2GRAY)
    return cv.resize((gray<112).astype('float32'),(48,36),interpolation=cv.INTER_AREA)
def segments(src,width,height,job):
    rate=4;rows=[];active=None
    nbytes=width*height*3
    cmd=['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(src),'-an','-sn','-vf',f'fps={rate},scale={width}:{height}:flags=area','-filter_threads','1','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    def finish(v):
        if not v or v['end']-v['start']<.66:return
        last=rows[-1] if rows else None
        if last and v['start']-last['end']<.91 and abs(v['box'][1]-last['box'][1])<7 and np.mean(np.abs(v['fp']-last['fp']))<.016:
            last['end']=v['end'];return
        rows.append(v)
    with (job/'finding-cards.log').open('wb') as log:
        p=sp.Popen(cmd,stdout=sp.PIPE,stderr=log,bufsize=nbytes*3)
        try:
            i=0
            while True:
                data=p.stdout.read(nbytes)
                if len(data)!=nbytes:break
                img=np.frombuffer(data,np.uint8).reshape(height,width,3);box=rectangle(img)
                t=i/rate;i+=1
                fp=signature(img,box) if box else None
                if active and (not box or max(abs(a-b) for a,b in zip(box,active['box']))>6 or np.mean(abs(fp-active['fp']))>.027):
                    finish(active);active=None
                if not active and box:active=dict(start=t,end=t+1/rate,box=box,fp=fp)
                if active:active['end']=t+1/rate
                if len(rows)>40:raise Problem('Video có hơn 40 thẻ. Hãy chọn một đoạn ngắn hơn.')
            finish(active)
        finally:
            p.stdout.close()
            if p.poll() is None:
                try:p.wait(timeout=2)
                except sp.TimeoutExpired:p.terminate();p.wait(timeout=6)
    if p.returncode:raise Problem('Không giải mã được bản ghi các thẻ.')
    return [{k:v for k,v in x.items() if k!='fp'} for x in rows]
def read_badges(where,paths):
    if not paths:return []
    try:
        data=command([HERE/'bin/scan-cards',*paths],timeout=85).stdout.decode().splitlines()
        (where/'counter-ocr.jsonl').write_text('\n'.join(data)+'\n')
        rows=[]
        for raw in data:
            row=json.loads(raw)
            v=' '.join(x['text'] for x in row['items'] if x['confidence']>.3)
            m=re.search(r'(?<!\d)(\d{1,2})\s*[/|]\s*(\d{1,2})(?!\d)',v)
            rows.append([int(m[1]),int(m[2])] if m and 0<int(m[1])<=int(m[2])<=35 else None)
        return rows if len(rows)==len(paths) else [None]*len(paths)
    except (Problem,ValueError,sp.TimeoutExpired,KeyError):return [None]*len(paths)
def extract_cards(src,job):
    meta=video_info(src);d=check_duration(meta['duration'])
    if d<3 or d>720:raise Problem('Chọn bản ghi thẻ từ 3 giây đến 12 phút.')
    cap=cv.VideoCapture(str(src));w=int(cap.get(cv.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv.CAP_PROP_FRAME_HEIGHT))
    if w<240 or h<400 or not .35<=w/max(1,h)<1:cap.release();raise Problem('Bản ghi Threads cần khung dọc, mỗi lúc có một thẻ chữ nền trắng.')
    width=576;height=round(width*h/w/2)*2
    step(21,'Nhận diện thẻ đứng yên và tách các lần chuyển')
    rows=segments(src,width,height,job)
    if not 2<=len(rows)<=40:cap.release();raise Problem(f'Tách được {len(rows)} thẻ rõ. Hãy chọn video có từng thẻ nền trắng đứng yên, hoặc một thư mục ảnh đã cắt.')
    folder=job/'the-nguon';folder.mkdir(exist_ok=True)
    badge=job/'chi-so';badge.mkdir(exist_ok=True)
    paths=[];thumbs=[];images=[]
    try:
        for j,row in enumerate(rows):
            at=row['start']*.35+row['end']*.65;row['at']=round(at,3)
            cap.set(cv.CAP_PROP_POS_FRAMES,round(at*cap.get(cv.CAP_PROP_FPS)))
            ok,frame=cap.read()
            if not ok:raise Problem('Không trích được hình từ giây '+str(round(at,1)))
            y0,y1=[round(row['box'][i]*h/height) for i in (1,3)]
            x0,x1=[round(row['box'][i]*w/width) for i in (0,2)]
            pad=max(2,round(w*.007));crop=frame[y0+2:y1-2,x0+pad:x1-pad]
            zoom=min(3.,1048/crop.shape[1])
            f=folder/f'card-{j:02}.png';cv.imwrite(str(f),cv.resize(crop,None,fx=zoom,fy=zoom,interpolation=cv.INTER_LANCZOS4));images.append(f)
            c=frame[round(h*.918):round(h*.987),round(w*.316):round(w*.684)]
            c=cv.resize(c,(768,round(768*c.shape[0]/c.shape[1])),interpolation=cv.INTER_CUBIC)
            b=badge/f'{j:02}.png';cv.imwrite(str(b),c);paths.append(b)
            thumbs.append(cv.resize(cv.cvtColor(c,cv.COLOR_BGR2GRAY),(97,23),interpolation=cv.INTER_AREA))
    finally:cap.release()
    counters=read_badges(job,paths)
    # Assign parents only when the displayed counts agree with their progression.
    valid=[c for c in counters[1:] if c];g=0;sub=0;prev=None;mode='source'
    if len(valid)==len(rows)-1 and len({c[1] for c in valid})==1 and valid[0][0]==1 and all(0<=j[0]-i[0]<=1 for i,j in zip(valid,valid[1:])):mode='counter'
    for j,row in enumerate(rows):
        if j==0:name='00'
        else:
            if mode=='counter' and counters[j]==prev:sub+=1
            else:g+=1;sub=0
            name=f'{g:02}'+(f'-{sub}' if sub else '');prev=counters[j]
        row.update(file=name+'.png',counter=counters[j],group=g,reply=bool(sub));images[j].replace(folder/row['file'])
    write(job/'the-nguon.json',dict(source=src.name,mode=mode,rows=rows))
    return folder,mode
