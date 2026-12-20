"""Aggregate three MLX selections over different candidate orders without asking the model to rewrite text."""
import json, hashlib, re, math
from collections import Counter

def digest(b):
    return hashlib.sha256(b['text'].casefold().encode()).hexdigest()
def make_rounds(blocks,n):
    # Canonical order keeps selections comparable when an import is sorted differently.
    candidates=sorted(blocks,key=digest)
    step=max(len(candidates)//3,1)
    rounds=[]
    for k in range(3):
        rolled=candidates[k*step:]+candidates[:k*step]
        rounds.append(dict(mapping=[p['id'] for p in rolled],candidates=[dict(id=i+1,text=b['text'][:380],likes=b['likes'],reply=b['children'][0][:155] if b['children'] else None) for i,b in enumerate(rolled)]))
    return rounds
def decode(raw,n,limit):
    pat=re.search(r'\[\s*\d+(?:\s*,\s*\d+)*\s*\]',raw)
    picks=json.loads(pat[0]) if pat else []
    return picks if len(picks)==n and len(set(picks))==n and all(isinstance(i,int) and 1<=i<=limit for i in picks) else []
def aggregate(blocks,n,rounds,raws):
    used=Counter();position=Counter();traces=[]
    for r,s in zip(rounds,raws):
        pos=decode(s,n,len(blocks))
        chosen=[r['mapping'][i-1] for i in pos]
        traces.append(dict(raw=s,positions=pos,chosen=chosen))
        used.update(chosen)
        for i,j in enumerate(chosen):position[j]+=n-i
    if sum(bool(r['chosen']) for r in traces)<2:raise ValueError('Hai lượt chọn của Qwen không đúng cấu trúc. Xem file model-votes.json hoặc chạy --order source.')
    def score(b):
        i=b['id']
        return (used[i],min(1,len(b['children'])),min(len(b['text'].split()),28),min(7,math.log1p(b.get('likes') or 0)),position[i],digest(b))
    ranked=sorted(blocks,key=score,reverse=True)
    ids={b['id'] for b in ranked[:n]}
    return dict(votes={str(b['id']):used[b['id']] for b in blocks},rounds=traces,selected=[b['id'] for b in blocks if b['id'] in ids])
