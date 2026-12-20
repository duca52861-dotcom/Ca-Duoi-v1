"""Protect the working area in horizontal and square shots with two hands.

Vision supplies anonymous wrist/hand coordinates. Use one crop over the entire
shot. A missing or ambiguous detection leaves the existing camera unchanged.
"""
from __future__ import annotations
from core import HERE,DATA,Path,Problem,command,tempfile,json,math,sp,re,fold
from statistics import median
from itertools import combinations

BINARY=HERE/'bin/frame-center'
CUES=re.compile(r'\b(?:doi tay|hai tay|ngon tay|ban tay|co tay|cam dao|goi banh|dan len|cat giay|cat bot|khau vai|tay cam|tay giu|nhao|cai kep|bot mi|can bot|keo mi|nau an|lam banh|nau bep|goi hoanh thanh|goi sui cao|gap giay|mieng bot|dai bot|xat hanh|goi nhan|lam gom|nan dat|dan tre|got vo|thai lat|thu cong|origami|baking|kneading|folding|woodworking|cooking|dough)\b')

def coords(p):
    if not isinstance(p,(list,tuple)) or len(p)!=3:return
    if all(type(x) in (int,float) and 0<=x<=1 for x in p) and p[2]>=.14:return p

def span_of(row):
    if not isinstance(row,dict):return
    bodies=[];palms=[]
    for person in row.get('arms',[]) if isinstance(row.get('arms'),list) else ():
        if not isinstance(person,dict):continue
        l,r,ls,rs=[coords(person.get(k)) for k in ('l','r','ls','rs')]
        if not (l and r and ls and rs):continue
        width=math.dist(ls[:2],rs[:2])
        if width<.072 or max(l[2],r[2])<.28:continue
        if any(math.dist(p[:2],s[:2])>min(.91,width*3.85) for p,s in ((l,ls),(r,rs))):continue
        bodies.append((width,l,r))
    for raw in row.get('hands',[]) if isinstance(row.get('hands'),list) else ():
        if not isinstance(raw,list):continue
        pts=[p for p in raw if coords(p)]
        if len(pts)<3:continue
        x,y=map(list,zip(*(p[:2] for p in pts)))
        size=math.hypot(max(x)-min(x),max(y)-min(y))
        if .012<=size<=.65:palms.append((size,median(x),median(y),min(x),max(x)))
    if bodies:
        width,l,r=max(bodies,key=lambda x:x[0])
        # Reject distant background hands. Keep the fingertips next to each wrist.
        xs=[l[0],r[0]]
        for _,x,y,a,z in palms:
            if min(math.dist((x,y),p[:2]) for p in (l,r))<min(.2,width*.86):xs.extend((a,z))
        return min(xs),max(xs)
    pairs=[(min(a[0],z[0]),min(a[3],z[3]),max(a[4],z[4])) for a,z in combinations(palms,2)
           if abs(a[2]-z[2])<.40 and max(a[0],z[0])<3.8*min(a[0],z[0]) and math.hypot(a[1]-z[1],a[2]-z[2])>.045]
    if pairs:
        _,lo,hi=max(pairs)
        return lo,hi

def sample(movie,c):
    duration=c['end']-c['start']
    if not BINARY.is_file() or not .55<=duration<=45:return []
    try:
        with tempfile.TemporaryDirectory(prefix='.hands-',dir=DATA) as tmp:
            root=Path(tmp)
            command(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(c['start']),'-i',movie,
                '-t',str(duration),'-an','-sn','-filter_threads','1','-vf',
                f'fps={min(4,24/duration):.4f},scale=480:-2:flags=area','-frames:v','25','-q:v','3',root/'%04d.jpg'],timeout=32)
            pics=sorted(root.glob('*.jpg'))
            if len(pics)<3:return []
            raw=command([BINARY,'--hands',*pics],timeout=33).stdout
            rows=[json.loads(s) for s in raw.splitlines()]
            if [r['file'] for r in rows]==[p.name for p in pics]:return rows
    except (Problem,KeyError,ValueError,TypeError,OSError,sp.TimeoutExpired):pass
    return []

def window(c,u):
    if c.get('framed'):
        w=1/max(1,c.get('cinemaCrop',1));return (.5-w/2,.5+w/2)
    w=min(1,1080/c.get('cropHeight',1920)/c['ar'])
    tr=c.get('tracking')
    if not tr:return (0.,1.) if w>=1 else None
    p=u*(len(tr)-1);j=int(p);x=tr[j]+(tr[min(j+1,len(tr)-1)]-tr[j])*(p-j)
    a=min(1-w,max(0,x-w/2))
    return (a,a+w)

GEOMETRY=('framed','tracking','cinemaCrop','cropHeight','guard','captionEdge')
def protect(c,rows):
    n=len(rows);seen=[(i,s) for i,r in enumerate(rows) if (s:=span_of(r))]
    if len(seen)<max(3,math.ceil(n*.42)):return
    # A single jump to a different person must not trigger a full-frame edit.
    mid=median((a+z)*.5 for _,(a,z) in seen)
    seen=[(i,(a,z)) for i,(a,z) in seen if abs((a+z)*.5-mid)<.255]
    if len(seen)<max(3,math.ceil(n*.42)):return
    def count():
        wins=[(window(c,i/(n-1)),p) for i,p in seen]
        if any(v is None for v,_ in wins):return None
        return sum(v[0]-.001<=a and z<=v[1]+.001 for v,(a,z) in wins)
    before=count()
    # Leave margin for motion between samples and the fingertips of obscured hands.
    a=max(0,min(x[0] for _,x in seen)-.046);z=min(1,max(x[1] for _,x in seen)+.046)
    info=dict(samples=n,paired=len(seen),before=before,after=before,adjusted=False,left=round(a,4),right=round(z,4))
    c['handCoverage']=info
    if before==len(seen) and all((a1>=v[0]+.017 or v[0]<.004) and (z1<=v[1]-.017 or v[1]>.996)
        for i,(a1,z1) in seen for v in [window(c,i/(n-1))]):return
    c['handBase']={k:c[k] for k in GEOMETRY if k in c}
    if c.get('framed'):
        c.pop('cinemaCrop',None)
    else:
        h=min(1710,int(c.get('cropHeight',1920)),int(1080/c['ar']/max(.16,z-a)))
        if h<=1080/c['ar']+6:
            c.update(framed=True)
            for key in ('tracking','cinemaCrop','cropHeight'):c.pop(key,None)
        else:
            w=1080/h/c['ar'];x=min(1-w*.5,max(w*.5,(a+z)*.5))
            c.update(cropHeight=h,tracking=[round(x,6)]*2)
    if c.get('guard')!='kitchen':c.update(guard='hands')
    info.update(after=count(),adjusted=True)

def pair(cuts,bundle,o,lines):
    from copy import deepcopy
    alt=deepcopy(cuts)
    used=any(c.get('handCoverage',{}).get('adjusted') and c.get('handBase') for c in cuts)
    if used:
        for c in alt:
            if 'handBase' in c:
                base=c.pop('handBase')
                for k in GEOMETRY:c.pop(k,None)
                c.update({k:base[k] for k in GEOMETRY if k in base})
            c.pop('handCoverage',None)
    else:
        apply(alt,bundle,o,lines)
    keys=('framed','tracking','cinemaCrop','cropHeight')
    if all(all(a.get(k)==b.get(k) for k in keys) for a,b in zip(cuts,alt)):
        raise Problem('Các cảnh đã đủ chỗ cho tay hoặc chưa có đủ mốc rõ để nới khung.')
    return used,alt

def eligible(bundle,lines):
    if bundle.get('method') not in ('local','commons') or bundle.get('kind')!='story':return False
    t=bundle.get('topic',{})
    return bool(bundle.get('kitchen') or t.get('kind')=='food' or bundle.get('actionStudy')=='food'
        or CUES.search(fold(' '.join([t.get('title',''),*list(lines or [])]))))

def apply(cuts,bundle,o,lines):
    if o.get('framing')!='auto' or not eligible(bundle,lines):return
    for c in cuts:
        if c['kind']!='video' or not .86<=c['ar']<=2.56:continue
        item=bundle['assets'][c['asset']]
        if item.get('embeddedText') or not item.get('path') or c.get('insetText'):continue
        if c.get('framed') and c.get('cinemaCrop',1)<=1:continue
        protect(c,sample(item['path'],c))
