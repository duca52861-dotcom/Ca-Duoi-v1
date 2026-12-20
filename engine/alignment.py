"""Match Vietnamese narration to observed shots using SubVox's CPU SigLIP 2.
Keep each source in sequence. Never change locked cuts, reviewed edits, or fiction.
"""
from __future__ import annotations
from core import *
from resources import Budget,room
import numpy as np,cv2 as cv
REV='dedd1e35000301332db9d8d769b3c0f9d5af72ad'
ROOT=R/'models/siglip'
INDEX=R/'scripts/sales_index.py'
def ready():
    try:
        v=read(ROOT/'verified.json',{})
        return (v.get('revision')==REV and INDEX.is_file() and (R/'.context/bin/python').is_file()
            and all((ROOT/name).stat().st_size==v['files'][name] for name in ('tokenizer.json','vision_model_quantized.onnx','text_model_quantized.onnx')))
    except (OSError,KeyError):return False

def encode(job,shots,lines):
    directory=job/'analysis'/'embeddings'
    if directory.is_symlink():raise Problem('Thư mục chỉ mục hình không hợp lệ.')
    directory.mkdir(parents=True,exist_ok=True)
    images=[]
    for s in shots:
        if not re.fullmatch(r'analysis/[vp][0-9]+-[0-9]+\.jpg',s['image']):raise Problem('Thiếu ảnh đã phân tích.')
        path=job/s['image']
        if path.is_symlink() or path.resolve().parent!=(job/'analysis').resolve():raise Problem('Ảnh nằm ngoài dự án.')
        images.append((str(path),str(directory/(key(REV+file_sha(path))+'.npy'))))
    texts=[(line,str(directory/(key(REV+'vi:'+line)+'.npy'))) for line in lines]
    def missing(pairs):
        return [(x,y) for y,x in {b:a for a,b in pairs if not Path(b).is_file()}.items()]
    todo=dict(images=missing(images),texts=missing(texts))
    if any(todo.values()):
        if not room('speech'):raise Problem('Không đủ bộ nhớ trống để so hình với lời.')
        with (job/'siglip.log').open('wb') as log:
            p=sp.Popen([str(R/'.venv/bin/python'),'-s','-B',str(INDEX)],stdin=sp.PIPE,stdout=log,stderr=log,pass_fds=inherited_lock())
            with Budget(job,p,'SigLIP 2',165):
                p.communicate(json.dumps(todo).encode(),timeout=170)
            if p.returncode:raise Problem('Chưa lập được chỉ mục hình.')
    def stack(rows):
        out=np.stack([np.load(q,allow_pickle=False) for _,q in rows])
        if out.shape!=(len(rows),768) or not np.isfinite(out).all():raise Problem('Cần làm mới chỉ mục hình.')
        return out
    return stack(images),stack(texts)

def subject_stats(img):
    """Identify clipped or displaced subjects against predominantly open water."""
    from framing import water_center
    frame=cv.resize(img,(320,180),interpolation=cv.INTER_AREA)
    pos=water_center(frame)
    if not pos:return {}
    u,v,bw,bh=pos
    h,s,t=cv.split(cv.cvtColor(frame,cv.COLOR_BGR2HSV))
    a=cv.cvtColor(frame,cv.COLOR_BGR2LAB)[:,:,1]
    # A warm accent on blue backgrounds is especially easy to lose at an edge.
    mask=(((h<20)|(h>156))&(s>48)&(t>111)&(a>=131))
    mask[:,np.abs(np.linspace(0,1,320)-u)>max(.065,bw*.60)]=False
    parts=cv.connectedComponentsWithStats(cv.morphologyEx(mask.astype(np.uint8),cv.MORPH_CLOSE,np.ones((3,3),np.uint8)))
    regions=[(round(float(y/180),3),int(area)) for (_,_,w,hh,area),(_,y) in zip(parts[2][1:],parts[3][1:]) if area>=9]
    return dict(x=round(u,3),y=round(v,3),height=round(bh,3),warm=regions)
def subject_score(st,accent,first):
    if not st:return 0.
    y=st['y'];h=st['height'];r=st['warm']
    x=-max(0.,abs(y-.5)-.09)*8.5
    if first:x+=max(0.,.99-h)*2.9
    if accent and not first:
        # A detail on the edge is likely to disappear within the spoken phrase.
        strength=max([min(c/38,1.)*max(0,min(1.,(v-.13)*5,(.935-v)*7)) for v,c in r]+[0.])
        edge=any(v<.095 or v>.952 for v,c in r if c>=18)
        x+=strength*1.46-.7*edge-.62*(strength<.12)
    return x

def solve(cells,shots,original):
    """Best increasing path, bounded motion and a preference for the director's anchors."""
    idx={s['id']:j for j,s in enumerate(shots)}
    if not set(original)<=idx.keys() or any(a>=b for a,b in zip(original,original[1:])):return original
    if len(cells)!=len(original) or len(original)>len(shots):return original
    paths={-1:(0.,[])}
    for label,proposed in enumerate(original):
        prior=idx[proposed];new={}
        for j,s in enumerate(shots):
            if j<label or len(shots)-j<len(original)-label:continue
            # B-roll originally drawn from different sources must keep that diversity.
            if s['asset']!=shots[prior]['asset']:continue
            drift=abs(j-prior)
            here=float(cells[label][j])-.097*drift+.39*(drift==0)
            possible=[]
            for k,(score,chosen) in paths.items():
                if k>=j:continue
                price=0.
                if k>=0 and s['asset']==shots[k]['asset'] and s.get('kind')=='video':
                    dt=s['at']-shots[k]['at']
                    price=max(0.,3.2-dt)*.57+max(0.,1.4-dt)*2.3
                possible.append((score+here-price,chosen+[s['id']]))
            if possible:new[j]=max(possible,key=lambda z:z[0])
        if not new:return original
        paths=new
    return max(paths.values(),key=lambda z:z[0])[1]

# Contrastive visual cues are relative to this film, and do not supply facts.
# In particular, the sharpest view of an eye can crowd out a much better
# illustration of an animal's fin. Bonus applies only to the matching lines.
DETAILS=(
    (r'\bvây (?:trên )?lưng\b','dorsal','a wide side view showing a shark with a triangular dorsal fin on its back','a closeup of only the head and eye of a shark'),
    (r'\b(?:mắt|đôi mắt)\b','eye','close up showing the eye of a marine animal','a tiny animal in the distance over the seabed'),
    (r'\b(?:xúc tu|tua dài|cánh tay dài)\b','arms','a full view of the complete long tentacles extending in the water','a tight crop of only the face and head'),
)
def cues(lines):
    return [(tag,pos,neg,[i for i,t in enumerate(lines) if re.search(rx,t,re.I)]) for rx,tag,pos,neg in DETAILS if any(re.search(rx,t,re.I) for t in lines)]
def guided_feature(bundle,tag):
    a=bundle.get('assets',[])
    # Original viewing notes. Restrict coordinates to the precise verified NOAA cut.
    if tag=='eye' and len(a)==1 and a[0].get('sha256')=='f825ab7897bc2dbaf6d7ed6d1e1feef95cdd3e6a1df9d4cc9d6df673f31b600e' and bundle.get('method')=='ocean':
        # Eye approaches the top edge past the useful close-up. Keep a small
        # margin for the shot's right tail, which is allocated after TTS.
        return (17.7,22.4)
    if tag=='dorsal' and len(a)==1 and a[0].get('sha256')=='42e77df6ebc4661a9ace9aa71f57823a9c0e4154dd216388d58b3f2e367daf34' and bundle.get('method')=='ocean':
        return (5.,37.4)
    return None
def feature_bonus(bundle,shots,tag,rel):
    norm=(rel-np.median(rel))/max(.011,float(rel.std()))
    gain=np.clip(norm,-2.1,2.1)*1.27
    span=guided_feature(bundle,tag)
    if span:
        # Choose a clear view first, then a closer one. solve() retains the
        # order and checks every other sentence's feasible choices.
        gain+=np.asarray([(8.+1.65*(18.5<=q['at']<=33.)) if span[0]<=q['at']<=span[1] else -8. for q in shots])
    return gain
def feature_weights(lines,indexes):
    # When a question previews the feature, reserve the strongest close-up
    # for the explanation. Without this, the first sentence can consume the
    # only legible evidence and force every later beat into the distant tail.
    if len(indexes)>1 and indexes[0]==0 and '?' in lines[0]:
        return {i:(0. if i==0 else 2.25 if i==indexes[-1] else 1.45) for i in indexes}
    return {i:1. for i in indexes}

def match(job,b,script):
    from fieldnotes import edition
    if (b.get('method') not in ('ocean','commons') or edition(b) or script.get('guided') or
        script.get('edited') or script.get('needsReview') or len(script.get('beats',[]))<2 or not ready()):return script
    from editorial import pool
    from decision import screened
    seen=screened(job,read(job/'observations.json',[]))
    stock=b.get('method')=='commons'
    # Rack focus is useful evidence for food. Ripples on dark water can outscore
    # a much clearer animal on a sharpness metric alone. Let the encoder check both.
    from primers import food_stock
    rows,noted=pool(b,[{k:v for k,v in s.items() if k!='sharpness'} for s in seen] if stock and not food_stock(b) else seen)
    allowed={z['id'] for z in rows}
    shots=sorted((z for z in seen if z['id'] in allowed),key=lambda z:z['id'])
    original=[x['id'] for x in script['beats']]
    if noted or len(shots)<=len(original) or not set(original)<=allowed:return script
    lines=[x['text'] for x in script['beats']]
    try:
        step(64,'So từng câu với hình đã xem · SigLIP 2 trên Mac')
        details={}
        extra=[]
        if stock:
            label=plain(b.get('topic',{}).get('query') or b['topic']['title'],72)
            from footage import DICTIONARY
            tag=DICTIONARY.get(fold(label),label)
            extra=[label,'a clear view of '+tag,'a blurry picture','glare, reflection and empty background']
        if b['method']=='ocean':
            name=plain(b['assets'][0].get('name') or '',69)
            extra=['clear close up of the animal: '+name,'a clearly visible marine animal in the water',
                   'a view of empty seabed rocks with no animals','plain empty blue sea, a title or a map']
        targets=cues(lines) if not stock else []
        im,tx=encode(job,shots,lines+extra+[q for _,p,n,_ in targets for q in (p,n)])
        similarity=tx[:len(lines)]@im.T
        # Quantized cross-language scores are relative within this source only.
        scores=(similarity-np.median(similarity,axis=1,keepdims=True))/np.maximum(.012,similarity.std(axis=1,keepdims=True))
        scores=np.clip(scores,-1.85,1.85)*.77
        stats=[{} for x in shots]
        if b['method']=='ocean':
            # The first picture should actually show the subject of the question.
            # Let the signal help all shots a little, the opening much more.
            visible=tx[len(lines):]@im.T
            rel=.50*visible[0]+.50*visible[1]-.62*visible[2]-.38*visible[3]
            focus=np.clip((rel-np.median(rel))/max(.009,float(rel.std())),-3.,1.8)
            penalties=np.array([(-1.8 if re.search(r'\b(?:rocky seabed|rugged|rocky terrain|faint|distant|seafloor|sea floor)\b',x['seen'],re.I)
                              and not re.search(r'\b(?:tentacles?|fins?|appendages?|body|shell|arms?|claws?)\b',x['seen'],re.I) else 0.) for x in shots])
            scores+=.63*focus+.82*penalties
            scores[0]+=1.36*focus+penalties
            details.update(affinity=[round(float(x),3) for x in focus],subjectName=name)
            stats=[subject_stats(cv.imread(str(job/x['image']))) for x in shots]
            consistency=im@im.mean(axis=0)
            if float(np.median(consistency))>.82:scores-=np.clip((np.median(consistency)-consistency)*33,0,1.7)
            accent=bool(re.search(r'\b(?:đỏ|cam|hồng)\b',' '.join(lines),re.I)) and sum(bool(z.get('warm')) for z in stats)>=3
            if sum(bool(v) for v in stats)>=len(shots)*.50:
                for i in range(len(lines)):
                    scores[i]+=[subject_score(v,accent,i==0) for v in stats]
        else:
            rel=tx[len(lines):]@im.T
            cue=rel[:2].mean(axis=0)-.27*rel[2]-.47*rel[3]
            cue=(cue-np.median(cue))/max(.012,float(cue.std()))
            cue=np.clip(cue,-2.45,1.70)
            scores+=cue*1.04
            scores[0]+=cue*.66
            scores+=np.array([max(-.65,min(.25,x.get('sharpness',.8)-.8)) for x in shots])*.70
            details.update(affinity=[round(float(v),3) for v in cue],subjectName=tag)
        if targets:
            details['featureScores']=[]
            for j,(tag,pos,neg,indexes) in enumerate(targets):
                k=len(lines)+len(extra)+2*j
                gain=feature_bonus(b,shots,tag,(tx[k]-tx[k+1])@im.T)
                weights=feature_weights(lines,indexes)
                for i,weight in weights.items():scores[i]+=gain*weight
                details['featureScores'].append(dict(part=tag,lines=indexes,weights=weights,bonus=gain.round(3).tolist(),observed=guided_feature(b,tag)))
        result=solve(scores,shots,original)
        record=dict(model='SigLIP 2 · CPU',revision=REV,proposed=original,selected=result,
                    candidates=[x['id'] for x in shots],subject=stats,cosine=np.round(similarity,5).astype(float).tolist(),
                    scores=np.round(scores,3).astype(float).tolist(),changed=sum(a!=b for a,b in zip(original,result)),**details)
        write(job/'alignment.json',record)
        return {**script,'alignment':record['model'],'beats':[{**beat,'id':i} for beat,i in zip(script['beats'],result)]}
    except (OSError,ValueError,KeyError,Problem,EOFError,cv.error,sp.TimeoutExpired) as exc:
        write(job/'alignment.json',dict(skipped=True,reason=plain(exc,155)))
        return script
