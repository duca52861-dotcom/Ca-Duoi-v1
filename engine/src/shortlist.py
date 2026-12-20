"""Local, deterministic first pass for a long exported conversation."""
import hashlib
import re
import math
from collections import defaultdict

CONTACT = re.compile(r'https?://|www\.|(?:\+84|0)[0-9 .-]{8,13}\d|\S+@\S+\.\S+',re.I)
STOP = set('có không nếu là thì và của khi ở trên những các vào cứ như mình tôi bạn với thôi cho một cái cũng này rồi hay đang chưa chỉ đó để ngay có đã ra cả đi người làm nào sao'.split())
def tokens(text):
    return re.findall(r'\w+',text.casefold())

def signature(row):
    return hashlib.sha256(row['text'].casefold().encode()).hexdigest()

def shortlist(post, roots, children, issues, prefer_likes=False):
    """Retain source order after choosing a small pool. Never invent or paraphrase a reply."""
    if len(roots)<=35 and sum(len(children.get(q['id'],())) for q in roots)<=35:
        return roots,children,False
    topic=set(tokens(post))-STOP
    unique=set()
    good=[]
    def hearts(r):
        k=r.get('likes')
        return k if type(k) is int and k>=0 else -1
    inspect=sorted(roots,key=hearts,reverse=True) if prefer_likes else roots
    for r in inspect:
        words=tokens(r['text'])
        key=tuple(words)
        if len(words)<4 or len(words)>75 or len(r['text'])>435 or CONTACT.search(r['text']) or key in unique:
            issues.append([r['id'],'sơ lọc · trùng, độ dài hoặc liên hệ'])
            continue
        unique.add(key)
        good.append(r)
    def evaluate(r,weight=0):
        words=tokens(r['text'])
        vocabulary=set(words)-STOP
        related=min(3,len(topic&vocabulary))
        count=r.get('likes')
        social=min(1,math.log1p(min(count,10**9))/6) if type(count) is int and count>=0 else 0
        length=1 if 9<=len(words)<=32 else .4
        return (related+social+length+weight,signature(r))
    # One short response per retained branch keeps the model context and narration bounded.
    best={}
    for r in good:
        pool=[z for z in children.get(r['id'],()) if 2<=len(tokens(z['text']))<=35 and len(z['text'])<=226 and not CONTACT.search(z['text'])]
        if pool:best[r['id']]=max(pool,key=evaluate)
    # Penalise nearly identical wording when there are many candidates.
    ordered=sorted(good,key=lambda q:evaluate(q,.8 if q['id'] in best else 0),reverse=True)
    if prefer_likes:ordered=good
    keep=set()
    word_sets=[]
    reserve=[]
    for q in ordered:
        bag=set(tokens(q['text']))-STOP
        if len(keep)==16:break
        if not prefer_likes and bag and any(len(bag&s)/len(bag|s)>.72 for s in word_sets):
            reserve.append(q);continue
        keep.add(q['id']);word_sets.append(bag)
    if len(keep)<16:keep.update(q['id'] for q in reserve[:16-len(keep)])
    result=[q for q in roots if q['id'] in keep]
    kept=defaultdict(list)
    for q in good:
        if q['id'] not in keep:
            issues.append([q['id'],'sơ lọc · ngoài 16 nhánh ưu tiên'])
        elif q['id'] in best:kept[q['id']].append(best[q['id']])
    for q in roots:
        for child in children.get(q['id'],()):
            if child not in kept.get(q['id'],()):
                issues.append([child['id'],'sơ lọc · cha bị loại hoặc ngoài một câu đáp ưu tiên'])
    return result,kept,True
