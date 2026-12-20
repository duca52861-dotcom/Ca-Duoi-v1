"""Plan once on small frames, render one frame at a time. All coordinates are normalized."""
from __future__ import annotations
from core import *
import numpy as np,cv2 as cv
from fieldnotes import window
cv.setNumThreads(2)

def increasing(values):
    # Least-squares fit under the non-overlap constraint after removing clip lengths.
    blocks=[]
    for x in values:
        blocks.append([float(x),1])
        while len(blocks)>1 and blocks[-2][0]>blocks[-1][0]:
            z,w=blocks.pop();a,n=blocks.pop();blocks.append([(a*n+z*w)/(n+w),n+w])
    return [v for v,n in blocks for _ in range(n)]

def focused_run(items,by_id,lo,hi,trace):
    """Find a sequence of distinct, source-backed windows around the chosen anchors."""
    if not trace or not items or len(items)>32:return False
    period=trace.get('period',0);f=trace.get('focus',[])
    if not period or len(f)<4 or max(f)-min(f)<.18:return False
    quality=np.asarray(f,dtype=np.float32)
    times=(np.arange(len(f))+.5)*period
    valid=trace.get('valid')
    paths=[(lo,0.,[])]
    for j,c in enumerate(items):
        anchor=c['anchor'];u=by_id[c['id']];duration=c['seconds'];now=[]
        for rate in (1.,.88,.74,.6,.48,.42):
            length=duration*rate
            for fraction in (.12,.22,.32,.42,.5,.6,.72,.84):
                start=max(lo,min(anchor-fraction*length,hi-length-.003))
                end=start+length
                if not start<=anchor<=end or end>hi:continue
                a,z=np.searchsorted(times,[start,end])
                if z<=a or valid and not all(valid[a:z]):continue
                ok=next((v for v in paths if v[0]<=start+.00001),None)
                if not ok:continue
                focus=quality[a:z]
                score=float(focus.mean())*2.7+float(focus[:max(1,round(.7/period))].mean())*(1.65 if j==0 else .5)
                score+=rate*.84-abs(.43-fraction)*.23
                score-=.45*max(0,min(start+length-u['hi'],length),min(u['lo']-start,length))/length
                now.append((end,ok[1]+score,ok[2]+[(start,end,rate,round(float(focus.mean()),3))]))
        if not now:return False
        paths=sorted(now,key=lambda x:-x[1])
    for c,(a,z,r,q) in zip(items,paths[0][2]):
        c.update(start=round(a,4),end=round(z,4),speed=r,focus=q)
    return True

def allocate(cuts,bundle,by_id,seen,job=None):
    runs={}
    for c in cuts:
        if c['kind']!='video':continue
        d=c['available'];a=c['anchor'];span=window(bundle,a)
        if not span:raise Problem('Mốc vừa chọn nằm ngoài phần nội dung của phim.')
        lo,hi=max(0,span[0]),min(d,span[1])
        # For unindexed sources, use neighboring text-only samples as soft exclusion gates.
        if span[1]>d and bundle.get('method') in ('film','ocean','local'):
            others=[x for x in seen if x.get('asset')==c['asset'] and x.get('kind')=='video']
            valid=[x['at'] for x in others if x.get('usable')]
            early=[x['at'] for x in others if not x.get('usable') and valid and x['at']<min(valid)]
            late=[x['at'] for x in others if not x.get('usable') and valid and x['at']>max(valid)]
            if early:lo=max(lo,min(min(valid)-.18,(max(early)+min(valid))*.5))
            if late:hi=min(hi,max(max(valid)+.18,(min(late)+max(valid))*.5))
        runs.setdefault((c['asset'],lo,hi),[]).append(c)
    for (idx,lo,hi),items in runs.items():
        items.sort(key=lambda c:c['anchor'])
        if job and bundle.get('method')=='commons' and not bundle.get('kitchen') and not bundle.get('actionStudy') and focused_run(items,by_id,lo,hi,read(job/'analysis'/f'focus-{idx}.json',{})):continue
        duration=sum(c['seconds'] for c in items)
        ratio=min(1,(hi-lo-.012)/max(.001,duration))
        if ratio<.405:raise Problem('Đoạn gốc chưa đủ dài cho số câu này. Bỏ bớt một cảnh hoặc rút ngắn lời rồi xuất lại.')
        lengths=[c['seconds']*ratio for c in items]
        # Avoid drifting entirely out of a shot when two selected samples are very close.
        for i in range(len(items)-1):
            d=items[i+1]['anchor']-items[i]['anchor']
            for j in (i,i+1):
                lengths[j]=min(lengths[j],max(d*1.20,items[j]['seconds']*.56)) if ratio>.56 else lengths[j]
        targets=[];offsets=[];cursor=0
        for c,l in zip(items,lengths):
            s=by_id[c['id']];start=c['anchor']-.44*l
            if s['hi']-s['lo']>=l:start=max(s['lo'],min(start,s['hi']-l))
            targets.append(start-cursor);offsets.append(cursor);cursor+=l
        projected=increasing(targets)
        for c,l,t,off in zip(items,lengths,projected,offsets):
            a=round(max(lo,min(hi-cursor,t))+off,4)
            z=min(hi,round(a+l,4));c.update(start=a,end=z,speed=round(l/c['seconds'],5))
            if not a-.2<=c['anchor']<=z+.2:c['anchorShift']=round(max(a-c['anchor'],c['anchor']-z),3)
    return cuts

def point(img,special=False):
    h,w=img.shape[:2]
    img=cv.GaussianBlur(img,(5,5),1.2)
    lab=cv.cvtColor(img,cv.COLOR_BGR2LAB).astype(np.float32)
    mid=lab[h//8:h-h//8,w//8:w-w//8,:]
    chroma=lab[:,:,1:]-np.median(mid[:,:,1:].reshape(-1,2),axis=0)
    ex=np.sqrt((chroma**2).sum(axis=2))
    if special:ex=np.maximum(0,chroma[:,:,0])*1.25+np.maximum(0,chroma[:,:,1])*.5
    threshold=max((6 if special else 13),float(np.percentile(ex,95))*.82)
    mask=(ex>threshold).astype(np.uint8)
    mask[:h//24]=0;mask[-h//24:]=0
    mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),'uint8'))
    cnt,labels,stats,centers=cv.connectedComponentsWithStats(mask)
    candidates=[]
    for i in range(1,cnt):
        x,y,bw,bh,area=stats[i];cx,cy=centers[i];u=cx/w;v=cy/h
        if area<w*h*.0012 or not .04<u<.96 or not .03<v<.97:continue
        strength=min(35,float(ex[y:y+bh,x:x+bw].mean()))
        val=area**.65*strength*(1-.8*((u-.5)**2+(v-.5)**2))
        candidates.append((val,u,v,bw/w,bh/h,area/(w*h)))
    if not candidates:return None
    best=max(candidates)
    _,x,y,bw,bh,area=best
    if bw>.38 or area>.185 or (not special and best[0]/sum(x[0] for x in candidates)<.52):return None
    return float(x),float(y),float(bw),float(bh)

def water_center(img):
    # For an isolated animal against open water, ignore border graphics and
    # prefer the centre of the largest coherent, contrasting shape.
    h,w=img.shape[:2]
    lab=cv.cvtColor(cv.GaussianBlur(img,(5,5),.9),cv.COLOR_BGR2LAB).astype(np.float32)
    strip=lab[h//5:-h//5]
    edges=np.concatenate((strip[:,w//18:w//5],strip[:,-w//5:-w//18]),axis=1)
    bg=np.median(edges.reshape(-1,3),axis=0)
    if np.percentile(np.linalg.norm(edges-bg,axis=2),85)>44:return None
    energy=np.linalg.norm(lab-bg,axis=2)
    mask=(energy>max(32,float(np.percentile(energy,94))*.89)).astype('uint8')
    mask[:h//6,:w//4]=0;mask[:, :w//22]=0;mask[:,-w//22:]=0
    joined=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((10,7),np.uint8))
    n,_,stats,centres=cv.connectedComponentsWithStats(joined)
    candidates=[]
    for i,(x,y,bw,bh,sz) in enumerate(stats[1:],1):
        cx,cy=centres[i]
        if sz<.003*h*w or not (.12<=cx/w<=.88) or bw/w>.36 or bh/h<.11:continue
        candidates.append((sz*(1-abs(cx/w-.5)),cx/w,cy/h,bw/w,bh/h))
    if not candidates:return None
    best=max(candidates)
    if best[0]<sum(x[0] for x in candidates)*.58:return None
    return tuple(map(float,best[1:]))
def narrow_subject(img):
    """A tall, warm subject on a green or blue bed. Reject crowded, edge and split detections."""
    h,w=img.shape[:2]
    small=cv.GaussianBlur(img,(3,3),.7)
    lab=cv.cvtColor(small,cv.COLOR_BGR2LAB)
    a=lab[:,:,1];base=float(np.median(a))
    if base>129:return None
    # The vertical component must dominate. The submersible's dark rails,
    # logos and isolated starfish must not be mistaken for an upright animal.
    mask=((a>max(137,base+16)) & (lab[:,:,0]>28)).astype('uint8')
    mask[:h//7,:w//4]=0;mask[:,:w//8]=0;mask[:,-w//8:]=0
    clean=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((7,3),np.uint8))
    _,_,boxes,centers=cv.connectedComponentsWithStats(clean)
    possible=[]
    for (x,y,bw,bh,area),(cx,cy) in zip(boxes[1:],centers[1:]):
        if not (.17<=cx/w<=.83 and .10<cy/h<.86 and .125<bh/h and .009<bw/w<.23):continue
        if bh<bw*1.32 or area<h*w*.0013 or area<bw*bh*.13:continue
        possible.append((area,float(cx/w),float(cy/h),float(bw/w),float(bh/h)))
    if not possible:return None
    best=max(possible)
    if best[0]<sum(x[0] for x in possible)*.76:return None
    return best[1:]

def sharp_center(img):
    # Look for a concentrated band of fine, colourful texture in a close-up.
    h,w=img.shape[:2]
    hsv=cv.cvtColor(img,cv.COLOR_BGR2HSV);gray=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
    sharp=np.minimum(66.,np.abs(cv.Laplacian(gray,cv.CV_32F)))
    sat=hsv[:,:,1].astype('float32')/255.
    mask=np.sin(np.linspace(.08,3.06,h))[:,None]**1.5
    detail=sharp*(.30+.70*sat)*mask
    col=detail.sum(0)
    band=max(10,int(h*.46));weights=np.hanning(band)
    x=np.linspace(0,1,w);strength=np.convolve(col,weights,mode='same')*(.48+.52*np.sin(x*np.pi)**2)
    if not np.isfinite(strength).all() or strength.max()<200:return (.50,.5,.1,.1)
    # A weighted centre of the best region resists a sudden jump to a stray reflection.
    peak=int(np.argmax(strength));window=np.abs(np.arange(w)-peak)<band*.71
    z=float(np.average(x[window],weights=strength[window]+.01))
    return (min(.75,max(.25,z)),.5,.1,.1)
def track(movie,c,special=False,food=False,water=False,slender=False):
    rate=4;w=320;h=round(w/c['ar']/2)*2
    if not 90<=h<=600:return []
    cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(c['start']),'-i',str(movie),'-t',str(c['end']-c['start']),'-an','-sn','-filter_threads','1','-vf',f'fps={rate},scale={w}:{h}:flags=area','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    proc=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL)
    track=[]
    try:
        while True:
            dat=proc.stdout.read(w*h*3)
            if len(dat)!=w*h*3:break
            frame=np.frombuffer(dat,np.uint8).reshape(h,w,3)
            track.append(narrow_subject(frame) if slender else sharp_center(frame) if food else water_center(frame) if water else point(frame,special))
    finally:
        proc.stdout.close()
        try:proc.wait(timeout=4)
        except sp.TimeoutExpired:proc.terminate();proc.wait(timeout=4)
    real=[(i,*p) for i,p in enumerate(track) if p];n=len(track)
    if len(real)<max(2,n*(.28 if special else .72)):return []
    if slender and (len(real)<n*.88 or real[0][0]>1 or real[-1][0]<n-2):return []
    v=np.array(real);available=.5625/c['ar']
    if food:
        q=v[:,1];centre=float(np.median(q))
        if np.ptp(q)<.085 or np.max(np.abs(np.diff(q)))>.19:return [round(centre,5)]*2
        trace=np.convolve(np.pad(q,(3,3),mode='edge'),np.array([.04,.12,.19,.30,.19,.12,.04]),mode='valid')
        for j in range(1,len(trace)):trace[j]=np.clip(trace[j],trace[j-1]-.035,trace[j-1]+.035)
        return [round(float(k),5) for k in np.clip(trace,available/2,1-available/2)]
    if np.percentile(v[:,3],78)>available*.95:return []
    if np.percentile(np.abs(np.diff(v[:,1])),85)>(.13 if special else .082):return []
    curve=np.interp(np.arange(n),v[:,0],v[:,1]);smooth=[]
    for i in range(n):
        s=curve[max(0,i-2):i+3]
        smooth.append(float(np.median(s))*.42+float(s.mean())*.58)
    if np.ptp(smooth)<.07:smooth=[float(np.mean(smooth))]*n
    else:
        for _ in range(2):
            smooth=np.convolve(np.pad(smooth,(1,1),mode='edge'),[.21,.58,.21],'valid')
    # Both leading and trailing cut frames are clamped to source bounds.
    return [round(float(x),5) for x in np.clip(smooth,available/2,1-available/2)]
def feature_framing(c,bundle,text):
    # Preserve the observed area even when the subject tracker prefers the eye.
    from alignment import guided_feature
    if not re.search(r'\bvây (?:trên )?lưng\b',text,re.I):return {}
    span=guided_feature(bundle,'dorsal')
    if not span or not span[0]<=c['anchor']<=span[1] or c['end']>39.8:return {}
    if c['anchor']<=17:return dict(framed=True,guard='dorsal context')
    return dict(framed=False,guard='dorsal',cropHeight=1120 if c['anchor']>=28 else 897,
                tracking=[.687,.698] if c['anchor']>=28 else [.63,.65],captionEdge='top')
def prepare(cuts,bundle,o,lines=None):
    from fieldnotes import edition
    mark=edition(bundle);special=bool(mark and mark[0]=='Penguin Bank')
    for k,c in enumerate(cuts):
        if c['kind']=='video' and bundle.get('method')=='local' and o['framing']!='fill' and bundle['assets'][c['asset']].get('embeddedText'):
            c.update(framed=True,guard='source captions',insetText=c['ar']<.88)
            continue
        if c['kind']!='video' or c['ar']<.70 or o['framing']=='fit':continue
        # Close food B-roll can fill the screen when the centre itself is in focus.
        item=bundle['assets'][c['asset']]
        if bundle.get('actionStudy') and mark and o['framing']=='auto':
            from open_actions import note_for,framing
            doc=note_for(bundle['assets'])
            if doc:
                c.update(framing(doc,c))
                continue
        if bundle.get('kitchen') and mark and o['framing']=='auto':
            from open_kitchen import note_for,framing
            doc=note_for(bundle['assets'])
            if doc:
                c.update(framing(doc,c['anchor']))
                continue
        if (o['framing']=='auto' and bundle.get('method')=='commons'
            and 'stock footage' in fold(item.get('name')) and ('focus' in c or c.get('camera')=='detail')
            and (bundle['topic'].get('kind')=='food' or re.search(r'\b(?:sushi|food|fruit|plate|sausages|strawberr(?:y|ies)|cheese|cake|chocolate|salad|grill)\b',fold(item['name'])))):
            if 'focus' not in c:
                from attention import scan
                detail=scan(item['path'],c)
                if detail:c.update(detail);continue
            seq=track(item['path'],c,food=True)
            c.update(framed=False,tracking=seq or [.5,.5],guard='food detail')
            continue
        if o['framing']=='auto' and bundle['method']=='ocean' and not special:
            if lines and k<len(lines):
                feat=feature_framing(c,bundle,lines[k])
                if feat:c.update(feat);continue
            # Portrait only when both Vision maps agree. Keep room for outstretched arms.
            from attention import scan
            detail=scan(item['path'],c,'ocean')
            if detail:c.update(detail);continue
            seq=track(item['path'],c,water=True)
            if seq:
                c.update(framed=False,tracking=seq,guard='water subject')
                continue
            if re.search(r'\bsquids?\b',item.get('name',''),re.I):
                slender=track(item['path'],c,slender=True)
                if slender:
                    c.update(framed=False,tracking=slender,guard='narrow subject',cropHeight=1590)
                    continue
            c.update(framed=True,guard='open water')
            continue
        if (o['framing']=='auto' and bundle.get('method')=='commons'
            and (('stock footage' in fold(item.get('name'))
            and (bundle['topic'].get('kind')=='wild' or re.search(r'\b(?:carp|fish|koi|pond|lake|duck|turtle|starfish)\b',fold(item.get('name'))))) or item.get('license')=='Public domain · NPS')):
            from attention import scan
            detail=scan(item['path'],c)
            if detail:c.update(detail);continue
            seq=track(item['path'],c)
            if not seq:seq=track(item['path'],c,water=True)
            if seq:
                c.update(framed=False,tracking=seq,guard='stock subject')
            else:
                c.update(framed=True,guard='stock wide',cinemaCrop=min(1.14,max(1,c['ar']/1.5)))
            continue
        if o['framing']=='auto' and c.get('camera')=='detail' and bundle['method'] in ('film','local') and c['ar']>1.1:
            from attention import scan
            detail=scan(item['path'],c,True)
            if detail:c.update(detail);continue
            if c['ar']>=2.15:
                c.update(framed=True,guard='scope',cinemaCrop=1.22)
                continue
        if o['framing']=='auto' and c.get('camera')=='wide' and not special:
            if bundle['method'] in ('film','local') and c['ar']>=1.76:
                from attention import scan
                detail=scan(item['path'],c,'wide')
                if detail:c.update(detail);continue
            c.update(framed=True,guard='context')
            continue
        if bundle['method'] in ('ocean','commons') or o['framing']=='fill' or c.get('camera')=='detail':
            if k==0:step(75,'Căn chủ thể theo chuyển động của từng đoạn')
            seq=track(bundle['assets'][c['asset']]['path'],c,special)
            if seq:c.update(tracking=seq,framed=False,guard='tracked')
            elif c.get('camera')=='detail' and not special and o['framing']=='auto':
                c.update(framed=True,guard='no track',cinemaCrop=min(1.22,max(1,c['ar']/1.5)))
            elif special:c.update(tracking=[.5,.5],framed=False)
        if c['framed'] and o['framing']=='auto' and bundle['method']=='film' and not c.get('guard'):
            c['cinemaCrop']=min(1.24,max(1,c['ar']/1.45))
    from hand_guard import apply
    apply(cuts,bundle,o,lines)
    return cuts
