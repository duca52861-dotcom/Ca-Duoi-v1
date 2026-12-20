"""Apply locally trained shot advice under conservative framing constraints."""
from core import *
from resources import Budget,room
ROOT=HERE/'coach'
def readiness():
    t=read(ROOT/'result.json',{});model=read(R/'models/vlm4/verified.json',{});p=ROOT/'edits.safetensors'
    return bool(t.get('passed') and p.is_file() and p.stat().st_size<2_000_000 and t.get('adapterHash')==file_sha(p) and t.get('modelRevision')==model.get('revision'))
def look(job):
    advice=read(job/'camera.json',{})
    return {a['id']:a for a in advice.get('decisions',[])} if advice.get('applied') else {}
def slate(b,s):
    if b['method'] not in ('film','ocean','local','commons'):return False
    seen=s.get('seen','')
    return bool(re.search(r'\b(?:(?:logo|credit|title) (?:is )?(?:displayed|appears|screen|card|sequence|roll)|credits? (?:for|over|list)|(?:film|studio|project|movie) logo|(?:black|blank) (?:screen|background) with (?:the )?text)\b',seen,re.I))
def dense_credits(job,s):
    if s.get('kind')!='video' or s.get('at',0)<s.get('duration',1)*.71:return False
    import cv2 as cv,numpy as np
    if not (job/s['image']).is_file():return False
    img=cv.imread(str(job/s['image']),cv.IMREAD_GRAYSCALE)
    if img is None:return False
    # Rows of tiny bright glyphs repeated along the vertical axis, even with art at the sides.
    x=cv.resize(img,(384,208))[:,70:-70]
    white=cv.morphologyEx(x,cv.MORPH_TOPHAT,np.ones((5,5),np.uint8))
    mask=((white>39)&(x>105)).astype(np.uint8)
    n,_,stats,_=cv.connectedComponentsWithStats(mask)
    small=sum(1 for a,b,w,h,k in stats[1:] if w<=10 and 1<=h<=7 and k<=35)
    counts=(mask.sum(1)>14).astype(int)
    return small>225 and int(counts.sum())>42 and np.median(x)<145
def check_titles(job,b):
    """Local Apple Vision on a small set of head and tail frames. Ignore a corner logo."""
    if b.get('method') not in ('film','ocean','commons','local'):return []
    shots=read(job/'shots.json',[])
    edges=[s for s in shots if s.get('kind')=='video' and (s['at']<min(22,s['duration']*.2) or s['at']>s['duration']*.72)]
    if not edges:return []
    omitted=[];records={}
    try:
        raw=command([HERE/'bin/scan-cards']+[job/v['image'] for v in edges],timeout=75)
        got={v['file']:v['items'] for v in (json.loads(ln) for ln in raw.stdout.splitlines())}
        for s in edges:
            values=got.get(Path(s['image']).name,[])
            central=[w for w in values if (w['left']+w['w']>.235 or w['top']>.35) and w['w']>.055 and len(w['text'])>=3]
            t=' '.join(w['text'] for w in central)[:510]
            dense=len(central)>6
            legal=bool(re.search(r'creativecommons|creative commons|all rights|copyright|oceanexplorer|ocean exploration|noaa\.gov|(?:made|created|directed|produced|animation) by|blender (foundation|studio)|www\.|open movie project|(?:\.org|\.com)\b',t,re.I))
            label=b['method']=='ocean' and (len(central)>=2 and s['at']<min(9,s['duration']*.22) or re.search(r'expedition|depth\s*:',t,re.I))
            if dense or legal or label:omitted.append(s['id'])
            if t:records[str(s['id'])]=dict(rows=len(central),text=t,excluded=s['id'] in omitted)
    except (Problem,OSError,ValueError,KeyError,sp.TimeoutExpired):return []
    write(job/'slates.json',dict(omit=omitted,examined=len(edges),records=records));return omitted
def advise(job,b,o):
    shots=read(job/'observations.json',[])
    if not shots or b.get('kind') in ('comic','threads'):return {}
    valid=[dict(id=s['id'],seen=s.get('seen','')) for s in shots if s.get('seen')]
    cache=read(job/'camera.json',{});tag=key(json.dumps(valid,ensure_ascii=False)+read(ROOT/'result.json',{}).get('adapterHash',''))
    using=o.get('coach',True);results=[]
    if using and cache.get('key')==tag and cache.get('decisions'):results=cache['decisions']
    elif using and valid and readiness() and room('coach4'):
        step(54,'Qwen 4B đã tinh chỉnh · xét cảnh rộng và chi tiết')
        try:
            with (job/'camera.log').open('wb') as log:
                p=sp.Popen([str(R/'.vlm/bin/python'),'-B','-s','-u',str(ROOT/'vision.py')],stdin=sp.PIPE,stdout=sp.PIPE,stderr=log,pass_fds=inherited_lock())
                with Budget(job,p,'coach4',300):
                    buf,_=p.communicate(input=json.dumps(valid).encode(),timeout=302)
                    if p.returncode==0:results=json.loads(buf)
        except (OSError,ValueError,Problem,sp.TimeoutExpired) as e:write(job/'camera-error.txt',plain(e,150))
    d={v['id']:v for v in results};omitted=list(read(job/'slates.json',{}).get('omit',[]))
    for s in shots:
        v=d.get(s['id'],{});label=v.get('label','')
        if not s.get('seen'):continue
        has_title=s['id'] in omitted or slate(b,s) or (b.get('method')=='film' and dense_credits(job,s))
        if has_title and s['id'] not in omitted:omitted.append(s['id'])
        if label:
            # Never throw out an action on an unconfirmed classifier label.
            v['decision']='skip' if has_title or not s.get('usable') else 'detail' if label=='C' and v['scores']['C']>.73 else 'wide'
            if v['decision']=='detail' and re.search(r'\b(?:two|both|another|opposite|one another|group|across|mountain range|vast|multiple|to the (?:right|left)|side by side|partner|handing|breathes fire)\b',s['seen'],re.I):v['decision']='wide'
    out=dict(applied=bool(using and results),adapterHash=read(ROOT/'result.json',{}).get('adapterHash') if results else None,key=tag,decisions=results,omit=omitted,source='Qwen3.5-4B · QLoRA' if results else 'geometry',trainedOn='descriptions')
    write(job/'camera.json',out);return out
def screened(job,shots):
    skip=set(read(job/'camera.json',{}).get('omit',[]))|set(read(job/'slates.json',{}).get('omit',[]))
    return [dict(s,usable=False) if s['id'] in skip else s for s in shots]
def apply_to_cut(cuts,job,options):
    if not options.get('coach',True) or options['framing']!='auto':return
    opinions=look(job)
    for c in cuts:
        v=opinions.get(c['id'])
        if v:c.update(camera=v['decision'],confidence=round(max(v['scores'].values()),3))
