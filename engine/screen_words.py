"""Cross-check near-frame speech against changing text in the picture, locally.

Use the existing Apple Vision runner on the already sampled JPEGs. Reading a
statement in a caption evidences what the source said, not its truth.
"""
from __future__ import annotations
from core import *
from collections import Counter
from difflib import SequenceMatcher
from mind import safe_text
OCR=HERE/'bin/scan-cards'
def candidate(q):
    v=plain(q.get('text'),146)
    if not v or not safe_text(v) or len(fold(v))<3:return False
    if float(q.get('confidence',0))<.25:return False
    x=float(q.get('left',0));y=float(q.get('top',0));w=float(q.get('w',0));h=float(q.get('h',0))
    return .51<=y<.94 and .18<=x+w*.5<=.82 and .108<=w<=1.01 and .008<=h<=.145
def lines(items):
    useful=sorted([q for q in items if candidate(q)],key=lambda q:(q['top'],q['left']))
    if not useful:return []
    groups=[]
    for q in useful:
        if groups and q['top']<groups[-1][-1]['top']+groups[-1][-1]['h']+.03:groups[-1].append(q)
        else:groups.append([q])
    out=[]
    for rows in groups:
        # A pair of clearly separate caption bands is not one sentence.
        text=plain(' '.join(x['text'] for x in rows),202)
        if len(fold(text).split())<2 or not safe_text(text):continue
        out.append(dict(text=text,top=round(rows[0]['top'],4),bottom=round(max(x['top']+x['h'] for x in rows),4),
                        confidence=round(min(x['confidence'] for x in rows),3)))
    return out
NUMS={'0':'không','1':'một','2':'hai','3':'ba','4':'bốn','5':'năm','6':'sáu','7':'bảy','8':'tám','9':'chín'}
def compare_key(s):
    return fold(re.sub(r'\b[0-9]\b',lambda m:NUMS[m[0]],s)).split()
def speech_match(text,heard):
    # Combining Vietnamese diacritics, punctuation and case may differ. Match
    # ordered words, not character fragments inside longer, unrelated names.
    v=compare_key(text);s=compare_key(heard)
    if not v or not s:return 0.
    blocks=SequenceMatcher(a=v,b=s,autojunk=False).get_matching_blocks()
    n=sum(q.size for q in blocks if q.size>=2)
    if n<3 or max(q.size for q in blocks)<min(3,len(v)):return 0.
    return round(n/len(v),3)
def enrich(shots,rows):
    indexed={x['file']:lines(x['items']) for x in rows}
    common=Counter(fold(u['text']) for group in indexed.values() for u in group)
    hits=paired=0;bounds=[]
    for shot in shots:
        choices=indexed.get(Path(shot['image']).name,[])
        choices=[q for q in choices if common[fold(q['text'])]<max(3,round(len(shots)*.23))]
        if not choices:continue
        opts=[{**q,'agreement':speech_match(q['text'],shot.get('heard',''))} for q in choices]
        best=max(opts,key=lambda z:(z['agreement'],len(fold(z['text']).split()),z['confidence']))
        if len(fold(best['text']))<6:continue
        shot['screen']=best['text'];shot['agreement']=best['agreement'];shot['screenBox']=[best['top'],best['bottom']]
        if best['agreement']>=.57:paired+=1
        hits+=1;bounds.append(best['top'])
    found=hits>=max(4,math.ceil(.40*len(shots)))
    return dict(sampled=len(shots),captions=hits,speechMatches=paired,
                typicalTop=sorted(bounds)[len(bounds)//2] if bounds else None,embedded=found)
def neighbour_candidates(rows,chosen,transcript):
    """At most one extra frame per side, clipped to this scene and the speech window."""
    if len(chosen)<4 or not transcript:return {}
    result={}
    for j in chosen:
        here=rows[j];at=here['t']
        times=[(a,z) for a,z,s in transcript if a<at+1.4 and z>at-1.5 and len(fold(s).split())>=3]
        if not times:continue
        sides=[]
        for sign in (-1,1):
            group=[]
            for k in range(j+sign,j+sign*6,sign):
                if k<0 or k>=len(rows):break
                q=rows[k];t=q['t']
                if abs(t-at)>1.36 or t<here['lo'] or t>=here['hi']:break
                if not q['valid']:continue
                overlap=[abs(t-(a+z)*.5) for a,z in times if a<=t<=z]
                if overlap:group.append((min(overlap)+.19*abs(t-at),k))
            if group:sides.append(min(group)[1])
        if sides:result[j]=sides
    return result
def read_nearby(shots,rows,chosen,transcript):
    if not OCR.is_file() or not shots:return
    mapping=neighbour_candidates(rows,chosen,transcript)
    ids=sorted({k for z in mapping.values() for k in z})
    if not ids or len(ids)>100:return
    files=[rows[k]['jpg'] for k in ids]
    if any(f.is_symlink() or not f.is_file() for f in files):return
    try:
        data=command([OCR,*files],timeout=95)
        values=[json.loads(x) for x in data.stdout.splitlines()]
        if [x['file'] for x in values]!=[p.name for p in files]:return
        # Keep candidate text, never the temporary pictures. Remove a repeated
        # channel tag even if it occurs only on the offset samples.
        opts={k:lines(v['items']) for k,v in zip(ids,values)}
        seen=Counter(fold(q['text']) for g in opts.values() for q in g)
        for j,shot in zip(sorted(chosen),shots):
            alternatives=[]
            for k in mapping.get(j,()):
                t=rows[k]['t']
                near=' '.join(s for a,z,s in transcript if a<=t+.35 and z>=t-.35)
                for q in opts[k]:
                    if seen[fold(q['text'])]>=max(3,round(len(ids)*.23)):continue
                    agreement=min(speech_match(q['text'],near),speech_match(q['text'],shot.get('heard','')))
                    if agreement>=.67:alternatives.append(dict(**q,agreement=agreement,at=t))
            if alternatives:shot['_nearText']=alternatives
    except (ValueError,KeyError,TypeError,Problem,OSError,sp.TimeoutExpired):
        return
def merge_nearby(shots,info):
    # Primary OCR wins equal matches. A secondary cue may fill a blank when
    # both the local speech window and the original anchor's transcript agree.
    replaced=0
    for shot in shots:
        candidates=shot.pop('_nearText',[])
        if not candidates or shot.get('agreement',0)>=.67:continue
        best=max(candidates,key=lambda q:(q['agreement'],len(fold(q['text']).split()),-abs(q['at']-shot['at'])))
        if best['agreement']<.67 or best['agreement']<=shot.get('agreement',0):continue
        if shot.get('agreement',0)<.57:info['speechMatches']+=1
        if not shot.get('screen'):info['captions']+=1
        shot.update(screen=best['text'],screenBox=[best['top'],best['bottom']],agreement=best['agreement'],screenAt=best['at'])
        replaced+=1
    info['nearbyMatches']=replaced
    info['embedded']=info['captions']>=max(4,math.ceil(.40*len(shots)))
    values=sorted(s['screenBox'][0] for s in shots if s.get('screenBox'))
    info['typicalTop']=values[len(values)//2] if values else None
    return info
def inspect(job,b,frames):
    if b.get('method')!='local' or b.get('kind')!='story' or not OCR.is_file():return
    all_stats={}
    for index,item in enumerate(b.get('assets',[])):
        shots=[s for s in frames if s['asset']==index and s['kind']=='video']
        if len(shots)<4:continue
        # Only use analysis files from this job. Nothing is uploaded or retained
        # beyond the same local project, and there is no per-frame video copy.
        files=[job/s['image'] for s in shots if re.fullmatch(r'analysis/v\d+-\d+\.jpg',s.get('image',''))]
        if len(files)!=len(shots) or any(f.is_symlink() or not f.is_file() for f in files):continue
        try:
            step(29,'Đọc chữ trong hình và đối chiếu với lời thoại')
            data=command([OCR,*files],timeout=80)
            values=[json.loads(x) for x in data.stdout.splitlines()]
            if [x['file'] for x in values]!=[x.name for x in files]:continue
            info=merge_nearby(shots,enrich(shots,values))
            if info['embedded']:
                item['embeddedText']=True
                b.setdefault('warnings',[]).append('Video gốc đã có chữ. Dùng bản sạch để tránh hai lớp lời kể. Hãy kiểm tra chữ trong hình, giọng và quyền đăng.')
            all_stats[str(index)]=info
        except (ValueError,KeyError,TypeError,Problem,OSError,sp.TimeoutExpired):
            all_stats[str(index)]={'skipped':True}
    for s in frames:s.pop('_nearText',None)
    if all_stats:write(job/'analysis/screen-words.json',all_stats)

