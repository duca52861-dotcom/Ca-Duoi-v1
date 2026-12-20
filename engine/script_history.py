"""Compare saved story to the first structured AI proposal from the same project.

No calls to a model, no draft mutation. Never parse raw prompts as narration.
Match unique unchanged lines first, then exact frame IDs. Keep unmatched lines.
"""
from core import plain,read,math,re
from collections import Counter

def describe(job,b,script,shots):
    if (not isinstance(script,dict) or not isinstance(b,dict) or not isinstance(b.get('assets'),list)
            or b.get('kind') not in ('story','comic') or script.get('noAIDraft')
            or script.get('partialAI') or not isinstance(shots,dict) or not shots):return None
    src=job/'ai-original.json'
    try:
        if src.is_symlink() or not src.is_file() or src.stat().st_size>512_000:return None
    except OSError:return None
    try:ai=read(src,{})
    except RecursionError:return None
    if (not isinstance(ai,dict) or ai.get('guided') or ai.get('edited') or ai.get('partialAI')
            or ai.get('decision') in ('editorial','discussion','fragment')
            or not re.fullmatch(r'vlm[249]|Qwen[0-9a-zA-Z.\- ]{1,60}',str(ai.get('model','')))):return None
    def collect(obj):
        if not isinstance(obj.get('title',''),str):return []
        rows=obj.get('beats');seen=set();items=[]
        if not isinstance(rows,list) or not 1<=len(rows)<=64:return []
        for i,z in enumerate(rows,1):
            if not isinstance(z,dict) or type(z.get('id')) is not int or z['id'] in seen:return []
            k=z['id'];s=shots.get(k)
            if not isinstance(s,dict) or not isinstance(z.get('text'),str):return []
            phrase=plain(z['text'],430)
            if not phrase:return []
            seen.add(k)
            at=s.get('at')
            if s.get('kind')!='video' or type(at) not in (float,int) or not 0<=at<86400 or not math.isfinite(at):at=None
            idx=s.get('asset')
            if type(idx) is not int or not 0<=idx<len(b.get('assets',[])):return []
            items.append(dict(id=k,seq=i,text=phrase,at=at,asset=idx+1))
        return items
    before,after=collect(ai),collect(script)
    if not before or not after:return None
    left=Counter(z['text'] for z in before);right=Counter(z['text'] for z in after)
    shared={z['text']:z for z in before if left[z['text']]==right[z['text']]==1}
    taken={v['id'] for v in shared.values()}
    rest={v['id']:v for v in before if v['id'] not in taken}
    rows=[]
    for new in after:
        old=shared.get(new['text']) or rest.pop(new['id'],None)
        if not old:kind='added'
        elif old['text']!=new['text']:kind='wording'
        elif old['id']!=new['id']:kind='moved'
        else:kind='same'
        rows.append(dict(before=old,after=new,kind=kind))
    rows.extend(dict(before=z,after=None,kind='removed') for z in rest.values())
    summary=dict(Counter(z['kind'] for z in rows))
    old_title=plain(ai.get('title'),96);new_title=plain(script.get('title'),96)
    before_ids=[x['before']['seq'] for x in rows if x['before'] and x['after']]
    reordered=before_ids!=sorted(before_ids)
    if summary=={'same':len(rows)} and old_title==new_title and not reordered:return None
    return dict(beforeTitle=old_title,afterTitle=new_title,rows=rows,counts=summary,
        flagged=bool(ai.get('needsReview')),reordered=reordered,multi=len(b['assets'])>1)
