"""Source acquisition. All networking ends before local media analysis starts."""
from __future__ import annotations
import html, zipfile
from html.parser import HTMLParser
from urllib.parse import quote,urlparse,unquote
from core import *
from net import api, get, cached, record, strip_tags, hold
import scout

SYNOPSIS={
 'BigBuckBunny_124':'Một chú thỏ lớn hiền lành yêu thiên nhiên chạm trán ba con vật thích bắt nạt. Chú quyết định bày bẫy để trả đũa. Nhân vật chính là thỏ, không phải gấu.',
 'CaminandesLlamigos':'Giữa mùa đông ở Patagonia, lạc đà không bướu Koro và chim cánh cụt Oti giành nhau quả mọng cuối cùng. Hai nhân vật chính là Koro và Oti.',
 'Caminandes2GranDillama':'Ở Patagonia, chú lạc đà không bướu Koro trông thấy món ngon phía bên kia hàng rào điện.',
 'Sintel':'Sintel là một cô gái đi tìm chú rồng con Scales mà cô từng cứu. Một hành trình đằng đẵng làm cả hai thay đổi.',
 'ElephantsDream':'Hai người đàn ông, người già Proog và chàng trai Emo, cùng khám phá một cỗ máy kỳ lạ. Họ nhìn thế giới theo hai cách khác nhau.',
 'Tears-of-Steel':'Tại Amsterdam trong tương lai, một nhóm người cố tái hiện sự kiện trong quá khứ để đối phó với người máy.',
 'spring_blenderopenmovie':'Một cô bé chăn cừu và chú chó đi giữa các linh hồn cổ xưa trong hành trình chuyển mùa.',
 'CosmosLaundromatFirstCycle':'Trên một hòn đảo, chú cừu Franck gặp người bán hàng bí ẩn Victor, người mở cho chú cơ hội trải nghiệm một cuộc đời khác.'}
# License supplied by the film's publisher. No soundtrack from the source films is mixed in.
def acquire_film(t):
    ident=t['archive']
    from open_movies import STUDIO,ADDITIONAL,peer_film
    if ident in STUDIO and (ident in scout.FILMS or ident in ADDITIONAL):
        reg=read(DATA/'phim'/str(ident+'.json'),{})
        a=(reg.get('assets') or [{}])[0];v=Path(a.get('path',''))
        if v.is_file() and v.resolve().parent==CACHE.resolve() and v.stat().st_size==a.get('bytes') and file_sha(v)==a.get('sha256'):
            reg['topic']=t;a['cache']=True
            step(11,'Dùng lại bản phim đã xác minh · '+t['title'])
            return reg
    if ident in STUDIO:
        try:
            item=peer_film(t,scout.FILMS.get(ident),SYNOPSIS.get(ident,''))
            write(DATA/'phim'/(ident+'.json'),item);return item
        except (OSError,ValueError,KeyError,Problem,sp.TimeoutExpired) as e:
            if ident in ADDITIONAL:raise
            step(11,'Đổi sang bản lưu cùng phim · '+plain(e,92))
    if ident not in scout.FILMS:raise Problem('Tác phẩm chưa có trong danh mục phim mở.')
    name,author,source,version=scout.FILMS[ident]
    page='https://archive.org/metadata/'+ident
    data=api(page);meta=data.get('metadata',{})
    if meta.get('identifier')!=ident or meta.get('mediatype')!='movies':raise Problem('Kho phim trả về mã khác với phim đã chọn.')
    licenseurl=str(meta.get('licenseurl','')).lower()
    if re.search(r'by-(?:nc|nd|sa)',licenseurl):raise Problem('Điều kiện sử dụng trên kho đã thay đổi. Hãy kiểm tra phim trước khi dùng.')
    valid=[]
    for f in data.get('files',[]):
        n=f['name'];ext=Path(n).suffix.lower()
        if ext not in VEXT or not f.get('sha1') or 'documentary' in n.lower() or 'trailer' in n.lower():continue
        try:size=int(f['size']);h=int(f['height']);length=float(f['length'])
        except (KeyError,ValueError):continue
        if size>390_000_000 or h<340 or length<90 or length>1200:continue
        score=min(h,900)/10-size/5_100_000+(5 if ext=='.mp4' else 0)
        valid.append((score,size,n,ext,f))
    errors=[]
    def preference(entry):
        _,size,n,ext,f=entry
        dest=CACHE/(key('https://archive.org/download/'+ident+'/'+quote(n,safe='/'))+ext)
        return (dest.is_file() and dest.stat().st_size==size,entry[0])
    for _,size,n,ext,f in sorted(valid,key=preference,reverse=True)[:3]:
        url='https://archive.org/download/'+ident+'/'+quote(n,safe='/')
        step(11,f'Tải {name} · {f["height"]}p · {size/1e6:.0f} MB')
        try:
            p,hit=cached(url,ext,cap=min(395_000_000,size+102400),sha1=f['sha1'],expected=size)
        except Exception as e:errors.append(plain(e,130));continue
        r=record(p,name,author,'CC BY '+version,source,licenseURL='https://creativecommons.org/licenses/by/'+version+'/',download=url,mirror=t['link'],retrieved=now(),cache=hit,fromAPI=page,sourceSHA1=f['sha1'])
        item=dict(kind='story',assets=[r],topic=t,context=SYNOPSIS.get(ident,strip_tags(meta.get('description'),310)),warnings=[],method='film')
        write(DATA/'phim'/(ident+'.json'),item);return item
    raise Problem('Kho phim chưa cung cấp tệp đọc được. '+(' '.join(errors)[:180]))
def acquire_comic(t):
    ep=t['episode']
    if not re.fullmatch(r'ep\d{2,3}_[a-z0-9_-]+',ep,re.I):raise Problem('Không nhận ra đường dẫn tập truyện.')
    for lang in ('vi','en'):
        page=f'https://www.peppercarrot.com/{lang}/webcomic/{ep}.html'
        try:doc=get(page)
        except Problem:continue
        pics=re.findall(r'<img[^>]*?src=["\x27](https://www\.peppercarrot\.com/0_sources/'+re.escape(ep)+'/low-res/'+lang+r'_[A-Za-z0-9_-]+?P(\d+)\.(?:jpg|webp|png))["\x27]',doc,re.I)
        if not pics:continue
        m=re.search(r'(?:Phiên dịch|Translation|Translated by)\s*:?\s*</strong>(.{1,350}?)<br',doc,re.I)
        credit='David Revoy · www.peppercarrot.com'
        if m:credit+=' · '+('Dịch Việt' if lang=='vi' else 'Dịch Anh')+' · '+strip_tags(m[1],90).rstrip('.')
        title=re.search(r'alt="([^"]+),\s*(?:Trang|Page)\s*1"',doc,re.I)
        out=[]
        for url,n in sorted(dict.fromkeys(pics),key=lambda p:int(p[1])):
            if not 1<=int(n)<=45:continue
            step(10+6*len(out)/len(pics),f'Lấy trang {int(n)} · Pepper & Carrot ({lang.upper()})')
            try:p,hit=cached(url,Path(url).suffix,cap=12_000_000)
            except Problem as e:
                if int(n)==max(int(z[1]) for z in pics) and out and 'Kích cỡ' in str(e):continue
                raise
            out.append(record(p,t['title']+' · '+n,credit,'CC BY 4.0',page,licenseURL='https://creativecommons.org/licenses/by/4.0/',download=url,cache=hit,page=int(n),retrieved=now()))
        if out:
            return dict(kind='comic',assets=out,topic=t,context=(strip_tags(title[1]) if title else t['title'])+'. Pepper là cô phù thủy trẻ. Carrot là mèo màu cam. Không suy diễn lời thoại trong tranh.',method='comic',warnings=['Chưa có bản tiếng Việt, đã dùng trang tiếng Anh.'] if lang=='en' else [])
    raise Problem('Chưa tải được tranh từ tác giả của tập này.')
def wiki_lic(m):
    def value(k):return strip_tags(m.get(k,{}).get('value',''),240)
    short=value('LicenseShortName')
    lic=value('LicenseUrl').replace('http://','https://')
    if short in ('CC0','CC0 1.0'):return 'CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/'
    if short in ('Public domain','Public Domain') and value('Copyrighted')=='False':return 'Public domain',lic if lic.startswith('https://creativecommons.org/publicdomain/') else 'https://creativecommons.org/publicdomain/mark/1.0/'
    if re.fullmatch(r'CC BY (?:1\.0|2\.[05]|3\.0|4\.0)',short) and lic.startswith('https://creativecommons.org/licenses/by/'+short.split()[-1]):return short,lic
    return None
def query_name(s):
    for k in scout.BANK.values():
        for vi,en in k:
            if fold(s) in (fold(vi),fold(en)):return en
    return plain(s,90)
def commons(q,video=True):
    q=query_name(q)
    if not q:raise Problem('Thiếu từ khoá tìm tư liệu.')
    terms={j for j in fold(q).split() if len(j)>=2 and j not in ('the','of','va','and')}
    hold('https://upload.wikimedia.org/')
    search='https://commons.wikimedia.org/w/rest.php/v1/search/page'
    pages=api(search,{'q':q+(' filetype:video' if video else ' filetype:bitmap'),'limit':24}).get('pages',[])
    match=[p['title'] for p in pages if p['title'].startswith('File:') and Path(p['title']).suffix.lower() in (VEXT if video else IEXT)]
    if not match:return []
    prop='videoinfo' if video else 'imageinfo'
    data=api('https://commons.wikimedia.org/w/api.php',{'action':'query','format':'json','prop':prop,'titles':'|'.join(match),('viprop' if video else 'iiprop'):'url|extmetadata|mime|size'+('|derivatives' if video else '')})
    items=[];all_pages=data.get('query',{}).get('pages',{}).values()
    for row in all_pages:
        if not row.get(prop):continue
        v=row[prop][0];m=v.get('extmetadata',{});ld=wiki_lic(m)
        if not ld:continue
        name=row['title'][5:];ext=Path(name).suffix.lower()
        description=strip_tags(m.get('ImageDescription',{}).get('value',''),500)
        author=strip_tags(m.get('Artist',{}).get('value'),170)
        if not author or not v.get('descriptionurl') or not v.get('url','').startswith('https://upload.wikimedia.org/'):continue
        if re.search(r'\b(trailer|videogame|gameplay|minecraft|nsfw|nude|porn|nudity|genitals|bikini|dismember|execution|sexual|autopsy|intercourse|naked|hentai|footage compilation|newsreel|interview|press conference)\b',fold(name+' '+description)):continue
        coverage=len(terms.intersection(set(fold(name+' '+description).split())))/max(1,len(terms))
        title_match=len(terms.intersection(set(fold(name).split())))/max(1,len(terms))
        if coverage<.66 and fold(q) not in fold(name):continue
        w,h,d,size=[float(v.get(k,0)) for k in ['width','height','duration','size']]
        if min(w,h)<290 or size>(160_000_000 if video else 21_000_000) or (video and not 4.2<=d<1200) or (not video and w*h>55e6):continue
        score=title_match*23+coverage*25+min(w,h,1080)/90+min(1,h/w)*6+min(60,d)/7-size/7e6
        url=v['url'].split('?')[0]
        if video:
            proxies=[]
            for alt in v.get('derivatives',[]):
                where=alt.get('src','');res=alt.get('height') or 0;bw=alt.get('bandwidth') or 0
                if not where.startswith('https://upload.wikimedia.org/wikipedia/commons/transcoded/') or not where.endswith('.webm') or not 410<=res<=1080 or bw<=0:continue
                approx=int(bw*d/8)
                if approx<=180000 or approx>=size*.85:continue
                proxies.append((abs(res-540),approx,where))
            if proxies and (size>7_500_000 or h>=900):
                _,approx,url=min(proxies);ext='.webm';size=round(approx*1.5+1_000_000)
            if re.search(r'\b(animation|sample food|sdcc|lego|compilation|artwork|plastic food)\b',fold(name)):score-=75
        items.append(dict(url=url,name=name,license=ld[0],lurl=ld[1],author=author,page=v['descriptionurl'],description=description,duration=d,ext=ext,score=round(score,2),size=int(size)))
    return sorted(items,key=lambda v:-v['score'])
def stock(t,seconds=45,motion_only=False,original=False,automatic=False):
    q=t.get('query',t['title'])
    out=[];logs=[];errors=[];total=0;secs=0
    step(8,'Tìm video có giấy phép · '+q)
    queries=[q]
    if t['kind']=='vn' or t['kind']=='search':
        try:
            tr=api('https://vi.wikipedia.org/w/api.php',{'action':'query','format':'json','prop':'langlinks','titles':q,'redirects':1,'lllang':'en','lllimit':1},timeout=6)
            en=next(j['langlinks'][0]['*'] for j in tr['query']['pages'].values() if j.get('langlinks'))
            if fold(en)!=fold(q):queries.insert(0,plain(en,85))
        except Exception:pass
    for video in ([True] if motion_only else [True,False,'open']):
        if out and (secs>=seconds*.88 or len(out)>=6):break
        for term in queries:
            items=[];low=[]
            if video is True:
                import parks,footage
                # Each provider independently honors its own HTTP Retry-After.
                # Prefer the confirmed direct source before requesting another.
                for finder in (lambda:parks.candidates(term,seconds),lambda:footage.candidates(term,original)):
                    try:
                        for candidate in finder():
                            (items if candidate['height']>=720 else low).append(candidate)
                    except Exception as exc:errors.append(plain(exc,140))
            if not items or sum(x['duration'] for x in items)<min(16,seconds*.65):
                try:items+=open_photos(term) if video=='open' else commons(term,video=video)
                except Exception as exc:errors.append(plain(exc,140))
            if not automatic:items+=low
            elif low and not items:errors.append('Kho chỉ có bản xem trước dưới 720p trong giới hạn tải.')
            logs.extend(items)
            for x in items[:13]:
                path=CACHE/(key(x['url'])+x['ext'])
                reused=path.is_file() and path.stat().st_size==x.get('size')
                budget=1_000_000_000 if (original or reused) and x.get('sha1') else (495_000_000 if reused else 313_000_000)
                if x.get('archive') and any(a.get('url')==x.get('page') for a in out):continue
                if any(it.get('download')==x['url'] for it in out) or total+x['size']>budget or x['score']<0:continue
                if not path.is_file():
                    try:hold(x['url'])
                    except Problem as exc:errors.append(plain(exc,130));continue
                nps=x.get('provider')=='nps'
                step(10+min(6,len(out)),('Đang kiểm tra bản lưu · ' if reused else 'Đang tải ')+f'{"đoạn phim" if video is True else "ảnh"} {len(out)+1}'+(f' · {x["size"]/1e6:.1f} MB' if x["size"] else " · Yellowstone" if nps else " · Openverse"))
                try:p,hit=cached(x['url'],x['ext'],cap=(min(125_000_000,budget-total) if nps else x['size']+128000 if x['size'] else 14_000_000),expected=(x['size'] if x.get('sha1') else None),sha1=x.get('sha1'))
                except Exception as exc:
                    errors.append(plain(exc,130))
                    continue
                if any(it['sha256']==file_sha(p) for it in out):continue
                total+=p.stat().st_size
                out.append(record(p,x['name'],x['author'],x['license'],x['page'],licenseURL=x['lurl'],download=x['url'],retrieved=now(),cache=hit,caption=x['description'][:380],duration=x['duration'],searchTerm=term))
                if nps:out[-1]['detailURL']=x['detailedPage']
                secs+=x['duration']
                if len(out)>=min(11,max(6,round(seconds/5))) or (video is True and (secs>=seconds*1.5 and len(out)>=2 or len(out)>=4)):break
            if out:break
    if motion_only and not out:raise Problem('Chưa có video đủ điều kiện cho '+plain(q,44)+'. Thử chủ đề khác hoặc bật ảnh kho trong tùy chỉnh. '+(errors[-1] if errors else ''))
    if not out:raise Problem('Chưa có ảnh hoặc phim phù hợp cho “'+plain(q,60)+'” với giấy phép đã lọc. '+(errors[0] if errors else 'Thử từ khoá khác, ví dụ tên loài bằng tiếng Anh.'))
    if len(out)<3 and secs<9:raise Problem('Tư liệu cùng chủ đề quá ít để kể một câu chuyện riêng.')
    warn=[]
    if secs and any(i.get('sha1') and i.get('height',720)<540 and i['url'] in [z['download'] for z in out] for i in logs):warn.append('Kho chỉ có bản xem trước nhỏ trong giới hạn tải. Hãy duyệt độ nét trước khi đăng.')
    if not secs:warn.append('Bản này dùng ảnh chuyển động do không tìm được video đủ điều kiện.')
    if t['kind']=='vn':warn.append('Hình minh họa cho chủ đề tìm kiếm. Không dùng làm bằng chứng một sự kiện mới.')
    step(16,'Đối chiếu bối cảnh với bài tham khảo về '+plain(t['title'],50))
    from context import collect
    refs=collect(t,queries[0])
    if not refs:warn.append('Chưa có bài tham khảo khớp tên. Lời bình chỉ dựa vào hình đã xem.')
    return dict(kind='story',assets=out,topic=t,method='commons',references=refs,context=plain(t['title'],95)+' · '+plain(query_name(q),90),warnings=warn,search=dict(terms=queries,candidates=logs,skipped=errors[:8]))


def open_photos(q):
    q=query_name(q)
    docs=api('https://api.openverse.org/v1/images/',{'q':q,'license':'cc0,by,pdm','page_size':18,'source':'flickr'}).get('results',[])
    out=[]
    for d in docs:
        if d.get('mature') or d.get('license') not in ('cc0','by') or d.get('source')!='flickr':continue
        url=d.get('url','');dest=d.get('foreign_landing_url','');m=d.get('license_url','')
        if not re.fullmatch(r'https://[\w.-]+\.staticflickr\.com/[\w./%~-]+\.(?:jpg|png|jpeg)',url,re.I) or not dest.startswith('https://www.flickr.com/photos/') or not m.startswith('https://creativecommons.org/'):continue
        tags=plain(' '.join([d.get('title','')]+[t.get('name','') for t in d.get('tags') or []]),800)
        if re.search(r'\b(porn|nsfw|nude|sexual|boobs|nudity|hentai|bikini|gameplay|banners|screenshot|poster|wallpaper|lego|sticker)\b',fold(tags)):continue
        words=set(fold(q).split())
        if len(words.intersection(fold(tags).split()))<.66*len(words):continue
        if not d.get('creator'):continue
        out.append(dict(url=url,name=plain(d.get('title') or q,100),description=plain(d.get('title'),130),license=('CC BY ' if d['license']=='by' else 'CC0 ')+plain(d.get('license_version'),6),lurl=m,author=plain(d['creator'],90),page=dest,duration=0,ext=Path(url).suffix.lower(),score=0,size=0))
    return out

class MetaReader(HTMLParser):
    def __init__(self):
        super().__init__();self.data={}
    def handle_starttag(self,tag,attrs):
        if tag!='meta':return
        attr=dict(attrs);prop=attr.get('property') or attr.get('name')
        if prop in ('og:description','og:title','og:url','description') and attr.get('content'):self.data[prop]=html.unescape(attr['content'])
def public_post(link):
    url=scout.thread_link(link);meta=MetaReader()
    meta.feed(get(url,timeout=20));s=plain(meta.data.get('og:description',''),1450)
    if len(s)<18 or re.search(r'log in to|sign up|join threads|say more|download the threads|view on threads|Đăng nhập để|nhấn để xem|Tạo tài khoản|login to',s,re.I):
        raise Problem('Bài này không hiển thị chữ công khai. Dùng ảnh chụp hoặc JSON từ tài khoản có quyền đọc.')
    if meta.data.get('og:url') and '/post/' in meta.data['og:url'] and url.split('/')[-1]!=scout.thread_link(meta.data['og:url']).split('/')[-1]:raise Problem('Liên kết chuyển sang bài khác.')
    return s
def get_thread(t,token=''):
    warning=[];post=None;url=t.get('link','');typ=t.get('topicType','url')
    if typ=='meta' and token:
        from threads_read import conversation,read_api
        try:post=conversation(t['apiID'],lambda p,z:read_api(p,z,token))
        except (ValueError,RuntimeError) as e:warning.append(plain(e,195))
    if post and post.get('replies'):
        return dict(kind='threads',topic=t,assets=[],method='conversation',discussion=post,warnings=warning)
    if typ=='headline':
        s=plain(t.get('postText'),700)
        warning.append('Nguồn chỉ có tiêu đề do Google Tin tức lập chỉ mục. Lời bình do AI viết, không trích phản hồi.')
    elif typ=='meta' and t.get('postText'):s=plain(t.get('postText'),1350)
    else:s=public_post(url)
    if re.search(r'https?://|(?:\+84|0)[0-9 .-]{8,13}\d|\b\S+@\S+\.\S+\b',s):raise Problem('Bài có liên kết hoặc thông tin liên hệ. Hãy dùng trích đoạn đã bỏ thông tin riêng.')
    if len(s)<16:raise Problem('Chưa đọc được đủ nội dung bài để làm lời bình.')
    warning.append('Bản bình luận riêng từ một bài. Không có dữ liệu bình luận hay lượt tim của người khác.')
    return dict(kind='threads',topic=t,assets=[],method='headline' if typ=='headline' else 'opinion',context=s,warnings=warning)
def acquire(t,options,token=''):
    k=t['kind']
    if k=='ocean':
        from ocean import acquire_ocean
        return acquire_ocean(t,options['seconds'])
    if k in ('food','wild','search','vn'):
        from open_actions import find as action
        from open_kitchen import acquire as verified_file
        doc=action(t.get('query','')) or action(t['title'])
        if doc:return verified_file(doc,t)
    if k in ('food','search','vn'):
        from open_kitchen import find,acquire as kitchen_source
        doc=find(t.get('query','')) or find(t['title'])
        if doc:return kitchen_source(doc,t)
    if k in ('wild','search'):
        from ocean import acquire_ocean,term_for
        term=term_for(t.get('query','')) or term_for(t['title'])
        if term:
            try:return acquire_ocean(t,options['seconds'],term)
            except (OSError,Problem,KeyError,ValueError,sp.TimeoutExpired) as e:step(9,'Thử kho khác · '+plain(e,105))
    if k=='anime':
        from open_movies import anime_film
        return anime_film(t)
    if k=='film':return acquire_film(t)
    if k=='comic':return acquire_comic(t)
    if k=='threads':return get_thread(t,token)
    if k in ('wild','food','search','vn'):return stock(t,options['seconds'],options.get('motionOnly',False),options.get('original',False),options.get('autoStock',False))
    raise Problem('Chưa có trình lấy tư liệu cho nguồn này.')
def sortname(p):return [int(x) if x.isdigit() else x.casefold() for x in re.split(r'([0-9]+)',str(p))]
def file_list(files,exts):
    out=[]
    for s in files:
        p=Path(s).expanduser().resolve(strict=True)
        if p.is_dir():
            out+=sorted((f for f in p.iterdir() if not f.name.startswith('.') and not f.is_symlink() and f.is_file() and f.suffix.lower() in exts),key=sortname)
        elif p.is_file() and p.suffix.lower() in exts:out.append(p)
    return list(dict.fromkeys(out))
def open_cbz(path,job):
    dest=job/'comic';dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(path) as z:
        pages=sorted([i for i in z.infolist() if not i.is_dir() and Path(i.filename).suffix.lower() in IEXT and not i.filename.startswith('__MACOSX')],key=lambda i:sortname(i.filename))
        if not 1<=len(pages)<=200 or sum(i.file_size for i in pages)>680_000_000 or any(i.file_size>40_000_000 for i in pages):raise Problem('CBZ cần tối đa 200 trang, 40 MB mỗi ảnh và 680 MB sau giải nén.')
        out=[]
        for n,info in enumerate(pages):
            p=dest/(f'{n:03}'+Path(info.filename).suffix.lower())
            with z.open(info) as src,p.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
            out.append(p)
        return out
def local(req,options,job):
    files=req.get('files',[])
    if not isinstance(files,list) or not files:raise Problem('Hãy chọn ít nhất một tệp hoặc thư mục trên máy.')
    kind=req.get('mode','story')
    title=options['topic'] or (Path(files[0]).stem if len(files)==1 else 'Chuyện từ '+str(len(files))+' tư liệu')
    t=scout.topic('local',title,'Trên máy',f'{len(files)} mục','',query=title,topicType='local')
    base=dict(topic=t,warnings=['Kiểm tra quyền đăng và ghi công cho các tệp trên máy.'],assets=[],kind=kind)
    if kind=='threads':
        if len(files)!=1:raise Problem('Chọn một video thẻ, thư mục ảnh, tệp JSON hoặc TXT.')
        p=Path(files[0]).expanduser().resolve(strict=True)
        if p.is_dir():typ='photos'
        elif p.suffix.lower() in VEXT and p.is_file():
            typ='recording';base['assets']=[record(p,p.name,'Người dùng cung cấp','Xác minh quyền trích dẫn','',local=True)]
        elif p.suffix.lower() in ('.txt','.json') and p.is_file() and p.stat().st_size<=8_000_000:typ=p.suffix.lower()[1:]
        else:raise Problem('Chọn video thẻ dọc, thư mục ảnh, JSON hoặc TXT tối đa 8 MB.')
        return dict(**base,method=typ,path=str(p))
    if kind not in ('story','comic'):raise Problem('Chọn kiểu dựng cho tư liệu trên máy.')
    if len(files)==1 and kind=='comic' and Path(files[0]).suffix.lower()=='.cbz':paths=open_cbz(Path(files[0]),job)
    else:paths=file_list(files,IEXT if kind=='comic' else IEXT|VEXT)
    if not 1<=len(paths)<=(200 if kind=='comic' else 50):raise Problem('Chọn tối đa 50 tệp ảnh hoặc phim, hoặc tối đa 200 trang ở chế độ truyện.')
    for i,p in enumerate(paths):
        step(6+10*i/len(paths),f'Kiểm tra tư liệu {i+1}/{len(paths)} · {p.name}')
        r=record(p,p.name,'Người dùng cung cấp','Kiểm tra trước khi đăng','',local=True)
        base['assets'].append(r)
    if req.get('subtitle'):
        sub=Path(req['subtitle']).expanduser().resolve(strict=True)
        if sub.is_file() and sub.suffix.lower()=='.srt' and sub.stat().st_size<6_000_000:base['subtitle']=str(sub)
        else:raise Problem('Phụ đề đi kèm cần là SRT dưới 6 MB.')
    return dict(**base,method='local',context=options['topic'])

