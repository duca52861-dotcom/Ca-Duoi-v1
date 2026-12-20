"""Yellowstone public video library. A category match alone cannot license a clip."""
from __future__ import annotations
import html
from core import *
from net import get,strip_tags
BASE='https://www.nps.gov/yell/learn/photosmultimedia/'
RIGHTS=BASE+'videolibrary.htm'
COLLECTION={
    'american bison':('bison','vl_bisoncalves','vl_bisonwinter','vl_bisonsummer','vl_bisonroads'),
    'wolf':('wol(?:f|ves)','vl_wolf','vl_wolves'),
    'grizzly bear':('grizzly','vl_00451mts','vl_wolves'),
    'american black bear':('black bear','vl_blackbears'),
    'elk':('elk','vl_elkbugling','vl-elkandcars'),
    'bighorn sheep':('bighorn','vl_00697mts'),
    'ruffed grouse':('grouse','vl_ruffedgrouse'),
    'boreal chorus frog':('frog','vl_chorusfrogs')}
ALIASES={'bo rung my':'american bison','bo rung bison':'american bison','bison':'american bison','bo rung bison my':'american bison',
    'soi':'wolf','soi xam':'wolf','cho soi':'wolf','gray wolf':'wolf','wolves':'wolf','grey wolf':'wolf',
    'gau xam':'grizzly bear','gau xam bac my':'grizzly bear','gau den my':'american black bear','grizzly':'grizzly bear',
    'cuu sung lon':'bighorn sheep','nai sung xam':'elk','ga go co khoang':'ruffed grouse','ech dong ca phuong bac':'boreal chorus frog'}
def term(q):
    s=fold(q)
    return ALIASES.get(s,s if s in COLLECTION else '')
def pages(q):return [BASE+s+'.htm' for s in COLLECTION.get(term(q),())[1:]]
def parse(raw,q,page,detail):
    k=term(q)
    if not k or page not in pages(k) or not re.fullmatch(r'https://www\.nps\.gov/media/video/view\.htm\?id=[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-?[A-F0-9]{12}',detail,re.I):return
    def field(pat):
        m=re.search(pat,raw,re.I|re.S)
        return html.unescape(m[1]).strip() if m else ''
    def meta(name):return field(r'<meta\s+property="og:'+name+r'"\s+content="([^"]+)"')
    title=meta('title');desc=meta('description');url=meta('video')
    credit=field(r'<p class="Multimedia__Credit">([^<]+)</p>')
    if not re.fullmatch(r'(?:NPS|National Park Service)(?:\s*/\s*[\w .\'-]{2,70})?',credit):return
    if not re.search(r'(?mi)^Copyright Info:\s*Public domain\.?\s*$',desc):return
    if re.search(r'[©®]|rights reserved|non.commercial|permission|licensed (?:by|to)|music by|courtesy of|restricted',desc+' '+credit+' '+title,re.I):return
    if not re.search(r'\b(?:'+COLLECTION[k][0]+r')s?\b',fold(title)):return
    if not re.fullmatch(r'https://www\.nps\.gov/nps-audiovideo/legacy/yell/[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-?[A-F0-9]{12}/[\w.-]+_(?:1280x720|1920x1080)\.mp4',url,re.I):return
    duration=field(r'<h2[^>]*>Duration</h2>\s*<p>([^<]+)</p>')
    sec=sum(int(n)*(60 if w.lower().startswith('minute') else 1) for n,w in re.findall(r'(\d+)\s*(minutes?|seconds?)',duration,re.I))
    if not 5<=sec<=240:return
    where=re.search(r'(?mi)^Location:\s*([^\n\r]+)',desc)
    return dict(name=plain(title,105),url=url,page=page,detailedPage=detail,author=credit+' · National Park Service',
        license='Public domain · NPS',lurl=RIGHTS,description=title+' · Yellowstone National Park'+(' · '+plain(where[1],90) if where else ''),
        duration=sec,ext='.mp4',score=88+min(45,sec)*.32,size=0,provider='nps',height=1080 if 'x1080.' in url else 720)
def lookup(q,page):
    if page not in pages(q):return
    path=DATA/'Yellowstone'/(key(page+term(q))+'.json')
    prev=read(path,{})
    if time.time()-prev.get('saved',0)<86400 and 'item' in prev:return prev.get('item')
    raw=get(page,timeout=12)
    match=re.search(r'itemprop="embedURL" content="(https://www\.nps\.gov/media/video/view\.htm\?id=[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-?[A-F0-9]{12})"',raw,re.I)
    if not match:return
    detail=match[1]
    item=parse(get(detail,timeout=12),q,page,detail)
    write(path,dict(item=item,saved=time.time()))
    return item
def candidates(q,seconds=45):
    out=[];seconds_needed=min(100,max(22,seconds*1.2))
    for page in pages(q):
        try:clip=lookup(q,page)
        except (Problem,OSError,ValueError,sp.TimeoutExpired):continue
        if clip and not any(x['url']==clip['url'] for x in out):out.append(clip)
        if sum(x['duration'] for x in out)>=seconds_needed:break
    return out
