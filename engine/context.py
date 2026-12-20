"""Short, sourced factual briefs. Factual copy is for research only, never a script."""
from __future__ import annotations
from core import *
from net import api
from urllib.parse import quote
def article(term,lang):
    if not term or not re.fullmatch('[a-z]{2}',lang):return None
    params={'action':'query','prop':'extracts|info','exintro':1,'explaintext':1,'titles':plain(term,100),'redirects':1,'format':'json','inprop':'url'}
    root=f'https://{lang}.wikipedia.org'
    data=api(root+'/w/api.php',params,timeout=9)
    pages=list(data['query']['pages'].values())
    if not pages or 'missing' in pages[0]:return None
    item=pages[0]
    if item.get('ns')!=0 or not item.get('lastrevid'):return None
    text=item.get('extract') or ''
    text=re.sub(r'\([^()]{0,135}\)|\[\d{1,4}\]',' ',text)
    text=re.sub(r'\s+([.,])',r'\1',plain(text,5000))
    if len(text)<95 or re.search(r'có thể (?:đề cập|chỉ|là một trong)|(?:may|can) (?:also )?refer to|is a disambiguation|định hướng đến',text[:180],re.I):return None
    if re.search(r'(?:ẩn số|theo tin đồn|citation needed|cần dẫn nguồn|nghi vấn|tin đồn|allegedly|unverified)',text,re.I):return None
    sentences=[s for s in re.split(r'(?<=[.?!])\s+(?=[A-ZÀ-Ỵ0-9])',text) if 25<len(s)<600 and not re.search(r'(https?|\.com|www\.|[\w.]+@[\w.]+)',s)]
    result=[];length=0
    for s in sentences:
        if length+len(s)>1850:break
        result.append(s);length+=len(s)
    if not result:return None
    return dict(title=plain(item['title'],115),language=lang,source='Wikipedia '+lang.upper(),url=root+'/w/index.php?oldid='+str(int(item['lastrevid'])),facts=result[:7],retrieved=now())
def collect(t,en):
    if t.get('kind') not in ('food','wild','search','vn'):return []
    from primers import reference
    fixed=reference(t)
    if fixed:return [fixed]
    # Ask only for the specific page; a vague full-text match is too easy to misattribute.
    for name,lang in [(t['title'],'vi'),(en,'en')]:
        try:d=article(name,lang)
        except (ValueError,KeyError,TypeError,Problem,OSError,sp.TimeoutExpired):continue
        if d:return [d]
    return []
def visible_facts(bundle,n=4):
    facts=next((a['facts'] for a in fact_block(bundle) if a.get('facts')),[])
    if bundle.get('method')=='commons':
        rejected=r'\b(?:năm \d+|thế kỷ|thế kỉ|thời kỳ|lịch sử|phát minh|thời [A-Z]|tầng lớp|invented|dynasty|centur(?:y|ies)|originated|the \d{4}s?)\b'
        facts=[s for s in facts if not re.search(rejected,s,re.I)]
    return facts[:n]
def fact_block(bundle):
    return [dict(source=e.get('title'),facts=e.get('facts',[])[:7]) for e in bundle.get('references',[])][:2]
