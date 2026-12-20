"""Bounded, on-device reframing with Apple Vision on small samples on the SSD."""
from __future__ import annotations
from core import *
import numpy as np
BINARY=HERE/'bin/frame-center'

def center(obs,portion):
    """Find a crop covering both the subject and the most salient part of the image."""
    width=max(.12,min(1.,portion))
    att,ob=obs.get('attention') or {},obs.get('object') or {}
    reliability=float(ob.get('mass',0))
    if not att or reliability<.008 or att.get('peak',0)<.20:return None
    def norm(q):
        r=np.asarray(q['x'],dtype=np.float64)
        if r.shape!=(48,) or np.min(r)<0 or not 9000<=r.sum()<=11000:raise ValueError('saliency')
        return r/r.sum()
    obj=norm(ob);visual=norm(att)
    h=.60*obj+.40*visual
    x=(np.arange(len(h))+.5)/len(h)
    pos=np.linspace(width/2,1-width/2,101)
    dx=np.abs(pos[:,None]-x[None,:])/width
    # Penalize an eye or precise point of interest touching the cut edge.
    cover=np.clip((.53-dx)*14.,0.,1.)
    balance=np.maximum(.0,1-(2*dx)**2)
    score=((cover*.78+balance*.22)@h)-.04*(pos-.5)**2
    i=int(np.argmax(score))
    return [float(pos[i]),float(cover[i]@obj),float(cover[i]@visual),reliability]

def schedule(samples,width,strictness='normal'):
    n=len(samples)
    rows=[(i,*v) for i,obs in enumerate(samples) if (v:=center(obs,width))]
    if len(rows)<max(2,math.ceil(n*(.80 if strictness=='film' else .59))):return None
    data=np.array(rows)
    ob=float(np.percentile(data[:,2],30));att=float(np.percentile(data[:,3],30))
    strict=strictness=='film'
    if ob<(.84 if strict else .50) or att<(.77 if strict else .60):return None
    if (data[-1,0]-data[0,0]+1)<n*.63:return None
    displacements=np.abs(np.diff(data[:,1]))/np.maximum(1.,np.diff(data[:,0]))
    if np.max(displacements)>.30 or np.percentile(displacements,80)>(.088 if strict else .125):return None
    curve=np.interp(np.arange(n),data[:,0],data[:,1])
    if np.ptp(curve)<.060:curve[:]=np.median(curve)
    else:
        curve=np.convolve(np.pad(curve,(2,2),mode='edge'),[.07,.19,.48,.19,.07],'valid')
        # Limit pan speed and preserve both directions.
        for side in (curve,curve[::-1]):
            for i in range(1,len(side)):side[i]=np.clip(side[i],side[i-1]-.052,side[i-1]+.052)
    if strict and np.max(np.abs(curve[data[:,0].astype('int')]-data[:,1]))>.11:return None
    return dict(track=[round(float(v),5) for v in np.clip(curve,width/2,1-width/2)],coverage=round(ob,3),confidence=round(att,3))

def caption_area(samples,height):
    # Aggregate both Vision maps over a shot to avoid a bouncing caption.
    profiles=[]
    for obs in samples:
        for k in ('attention','object'):
            h=(obs.get(k) or {}).get('y') or []
            if len(h)!=32 or min(h)<0 or not 9000<=sum(h)<=11000:continue
            vals=np.asarray(h,dtype=np.float32)
            y=((np.arange(32)+.5)/32-.5)*height+(960 if height==1920 else 897)
            profiles.append([float(vals[(y>105)&(y<435)].sum()/vals.sum()),float(vals[(y>1190)&(y<1550)].sum()/vals.sum())])
    if len(profiles)<2:return {}
    a,b=np.percentile(np.asarray(profiles),65,axis=0)
    return dict(captionEdge='top' if b>.12 and a+.075<b else 'bottom',topMass=round(float(a),3),bottomMass=round(float(b),3))
def scan(movie,c,strict=False):
    if not BINARY.is_file() or c['ar']<.78 or c['ar']>2.6:return {}
    span=c['end']-c['start']
    if not .46<=span<=45:return {}
    try:
        with tempfile.TemporaryDirectory(prefix='.focus-',dir=DATA) as tmp:
            name=Path(tmp)
            args=['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(c['start']),'-i',movie,'-t',str(span),'-an','-sn',
                  '-filter_threads','1','-vf',f'fps={min(5,66/span):.4f},scale=390:-2:flags=area','-frames:v','68','-q:v','3',name/'%04d.jpg']
            command(args,timeout=70)
            pics=sorted(name.glob('*.jpg'))
            if len(pics)<2:return {}
            proc=command([BINARY,*pics],timeout=36)
            samples=[json.loads(v) for v in proc.stdout.splitlines()]
            if [x['file'] for x in samples]!=[p.name for p in pics]:return {}
            heights=[1920,1250,1024]
            if strict=='ocean':
                heights=[1500,1250,1024,824]
            elif strict:
                # Very wide movies need space for a second character entering from the side.
                heights=[820,704] if strict=='wide' else ([1320,1050,824] if c['ar']>=2.15 else [1920,1320,1050,824])
            for height in heights:
                if height<=1080/c['ar']+24:continue
                width=min(.999,(1080/height)/c['ar'])
                plan=schedule(samples,width,'film' if strict else 'normal')
                if not plan:continue
                return dict(tracking=plan['track'],framed=False,guard='Apple Vision',cropHeight=height,
                            visibleObject=plan['coverage'],visibleAttention=plan['confidence'],**caption_area(samples,height))
    except (ValueError,OSError,Problem,KeyError,sp.TimeoutExpired):
        pass
    return {}
