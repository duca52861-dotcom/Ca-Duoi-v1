"""Look up public expedition videos from NOAA's official WordPress API."""
from __future__ import annotations
import html
from core import *
from net import get,record,cached,strip_tags
ROOT='https://oceanexplorer.noaa.gov/'
ENDPOINT=ROOT+'wp-json/wp/v2/'
TERMS=ROOT+'contact-us/'
MARINE={'octopus','shark','squid','jellyfish','manta ray','whale','dolphin','coral','crab','fish','shrimp','seahorse','sea star','eel','sea turtle','anemone','sea cucumber','anglerfish','sponge','lobster','cuttlefish','siphonophore','sea urchin','starfish'}
EXTRA={'muc vay to':'bigfin squid','muc vay lon':'bigfin squid','bigfin squid':'bigfin squid','muc thuy tinh':'glass squid','glass squid':'glass squid','muc ong':'squid','ca bien':'fish','ca':'fish','ca map':'shark','tom':'shrimp','tom hum':'lobster','muc':'squid','san ho':'coral','hai quy':'anemone','sao bien':'sea star','hai sam':'sea cucumber','ca ngua':'seahorse','ca voi':'whale','cua':'crab','ca bien sau':'deep sea fish','ca den long':'anglerfish','ca heo':'dolphin','luon':'eel','ca duoi':'manta ray','bien sau':'deep sea','dai duong':'ocean','bien':'ocean','bach tuoc':'octopus','sua bien':'jellyfish','sua':'jellyfish','hai ma':'seahorse','rua bien':'sea turtle','muc nang':'cuttlefish','nhim bien':'sea urchin','nhum bien':'sea urchin','ca chinh':'eel','ca voi sat thu':'orca','ca duoi quy':'manta ray','ca map voi':'whale shark','ca map trang':'white shark','ca heo mui chai':'bottlenose dolphin','cua bien':'crab','hai mien':'sponge','sua ong':'siphonophore'}
def term_for(term):
    term=fold(term)
    return EXTRA.get(term,term if term in MARINE else '')
def rows(resource,params):
    try:
        data=json.loads(get(ENDPOINT+resource,params,timeout=16))
        if isinstance(data,list):return data
    except (OSError,Problem,sp.TimeoutExpired,ValueError):pass
    return []
def parse(v,query=''):
    info=v.get('acf') or {}
    if not isinstance(info,dict) or info.get('type')!='video' or not info.get('video') or v.get('status')!='publish':return
    title=strip_tags(v.get('title',{}).get('rendered'),110)
    credit=strip_tags(info.get('credit'),210);desc=strip_tags(v.get('content',{}).get('rendered'),1300)
    page=v.get('link','')
    if not re.fullmatch(r'https://oceanexplorer\.noaa\.gov/multimedia/[\w-]+/?',page):return
    if not re.match(r'^(?:NOAA Ocean Exploration|NOAA Office of Ocean Exploration|NOAA Ocean Exploration and Research|NOAA OER)(?:,|\.|\s|$)',credit,re.I):return
    if re.search(r'copyright|©|rights reserved|permission|licensed|music by|licensed to|credit:|courtesy of|not for|restricted',desc+' '+credit,re.I):return
    if not title or len(desc)<48 or re.search(r'\b(?:preview|teaser|webinar|highlights|recap|highlights?|trailer|summary|daily update|wreckage|corpse|death|parasite|shark attack)\b',title,re.I):return
    if query and not all(any(q[:5] in w for w in fold(title+' '+desc).split()) for q in fold(query).split()):return
    ids=[a.get('video-file') for a in info['video'] if isinstance(a,dict) and isinstance(a.get('video-file'),int)]
    if not ids:return
    return dict(name=title,description=desc,author=credit,url=page,date=str(v.get('date') or '')[:10],postID=int(v['id']),mediaIds=ids[:4])
def sources(q=''):
    filename=DATA/('bien-'+key(q)+'.json')
    old=read(filename,{})
    if old.get('items') and time.time()-old.get('saved',0)<(172800 if q else 18000):return old['items']
    results=[]
    for page in [1,2]:
        raw=rows('multimedia',{'per_page':54,'page':page,'_fields':'id,link,title,content,acf,status,date',**({'search':q} if q else {})})
        for data in raw:
            item=parse(data,q)
            if item:results.append(item)
        if len(results)>12 or len(raw)<54:break
    if results:write(filename,dict(items=results,saved=time.time()))
    return results or old.get('items',[])
def relevant(x,q):
    name=fold(x.get('name'));key=fold(q)
    if not key:return True
    return all(re.search(r'\b'+re.escape(w)+r'(?:s|es)?\b',name) for w in key.split()) or key in ('shark','eel') and name.endswith(key)
def catalog():
    from scout import topic
    from concurrent.futures import ThreadPoolExecutor
    from editorial import VI
    # Named collections have a longer cache so discovery does not re-fetch every species.
    queries=['squid','jellyfish','crab','sea star','eel','shark','octopus','shrimp','']
    with ThreadPoolExecutor(max_workers=2) as readers:
        batches=list(readers.map(sources,queries))
    seen=set();out=[]
    for i in range(30):
        for q,objs in zip(queries,batches):
            approved=[o for o in objs if relevant(o,q) and len(o['description'])>125 and len(o['name'].split())<10]
            if i>=len(approved):continue
            obj=approved[i]
            if obj['url'] in seen:continue
            seen.add(obj['url'])
            vi=VI.get(q,'').capitalize();title=(vi+' · ' if vi else '')+obj['name']
            out.append(topic('ocean',title,'NOAA Ocean Exploration','Ngày đăng · '+obj['date'],obj['url'],original=obj,topicType='documentary',moment=obj['date']))
        if len(out)>=32:break
    return out[:32]
def query_fit(x):
    return len(x['name'].split())<=5 and not re.search(r'\b(?:map|highlights|site|introduction|collection|overview|debris|compilation)\b',x['name'],re.I)
def files(items):
    ids=[i for x in items[:16] for i in x['mediaIds']]
    if not ids:return []
    docs=rows('media',{'include':','.join(map(str,ids)),'per_page':min(100,len(ids)),'_fields':'id,source_url,media_details,mime_type,caption'})
    byid={r['id']:r for r in docs}
    files=[]
    for i,x in enumerate(items[:16]):
        for ident in x['mediaIds']:
            v=byid.get(ident,{})
            if v.get('mime_type')!='video/mp4' or re.search('©|copyright|all rights reserved|not for reuse',str(v.get('caption','')),re.I):continue
            u=v.get('source_url','');m=v.get('media_details') or {}
            if not re.fullmatch(r'https://oceanexplorer\.noaa\.gov/wp-content/uploads/[\w./%+-]+\.mp4',u,re.I):continue
            w,h,d,size=[int(m.get(k) or 0) for k in ('width','height','length','filesize')]
            if w<550 or h<300 or not 9<=d<=560 or not 120000<size<=104_000_000:continue
            score=min(1,d/30)*20+min(1080,h)/22-min(20,size/4.8e6)-i*.7
            if query_fit(x):score+=7
            if (CACHE/(key(u)+'.mp4')).is_file():score+=3
            files.append(dict(**x,download=u,height=h,duration=d,bytes=size,score=round(score,2)))
    return sorted(files,key=lambda v:-v['score'])
def description_facts(s):
    # Preserve biological names like “T. granrojo” and a single recognized genus
    # without accidentally appending the site's "more information" link to a fact.
    s=re.split(r'\b(?:For More Information|More Information|Related Links|Learn More About|Watch the full dive|Download [Vv]ideo)\b',plain(s,1500),maxsplit=1)[0]
    sections=re.split(r'(?<!\b[A-Z]\.)(?<!\bsp\.)(?<=[.!?])\s+(?=[A-Z0-9“(])',s)
    return [plain(x,525) for x in sections if 14<len(x)<=525 and not re.search(r'www\.|https?://',x)][:8]
def acquire_ocean(t,seconds,query=None):
    if query:
        items=sources(query)
        direct=[it for it in items if relevant(it,query)]
        if direct:items=direct
        elif query not in ('deep sea','ocean'):
            items=[x for x in items if re.search(r'\b'+re.escape(query)+r'\b',fold(x['description'][:112]))]
        if not items:raise Problem('Kho NOAA chưa có đoạn phim phù hợp.')
    else:items=[t['original']]
    step(8,'Đối chiếu các cảnh quay và ghi công trên NOAA')
    choices=files(items);problems=[]
    for x in choices[:3]:
        try:
            u=x['download'];size=x['bytes']
            step(11,f'Tải cảnh quay NOAA · {x["name"]} · {x["height"]}p · {size/1e6:.1f} MB')
            p,hit=cached(u,'.mp4',cap=size+200000,expected=size)
        except (OSError,Problem,sp.TimeoutExpired) as e:
            problems.append(plain(e,125));continue
        media=record(p,x['name'],x['author'],'Public domain · NOAA',x['url'],licenseURL=TERMS,download=u,fromAPI=ENDPOINT+'multimedia/'+str(x['postID']),retrieved=now(),cache=hit,caption=x['description'],duration=x['duration'])
        facts=description_facts(x['description'])
        ref=dict(source='NOAA Ocean Exploration',title=x['name'],url=x['url'],facts=facts,language='en',retrieved=now())
        note=[]
        if x['duration']<seconds*.75:note.append('Phim gốc ngắn nên lời bình được rút gọn để không lặp hình.')
        return dict(kind='story',topic=t,method='ocean',context=plain(x['name']+' · '+x['description'],830),assets=[media],references=[ref],warnings=note,search=dict(terms=[query] if query else [],candidates=choices,skipped=problems))
    raise Problem('Chưa tải được cảnh quay đúng chủ đề từ NOAA. '+' '.join(problems[:1]))
