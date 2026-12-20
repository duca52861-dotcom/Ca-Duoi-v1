"""Live discovery by source. Every number keeps the label, observation time and source URL."""
from core import *
from net import api,get,fetch,strip_tags
from urllib.parse import urlencode,quote,urlsplit,unquote
from datetime import timedelta
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor,as_completed
import html
FILMS={
 'BigBuckBunny_124':('Big Buck Bunny','Blender Foundation · www.bigbuckbunny.org','https://peach.blender.org/about/','3.0'),
 'Sintel':('Sintel','Blender Foundation · www.sintel.org','https://durian.blender.org/about/','3.0'),
 'ElephantsDream':('Elephants Dream','Blender Foundation / Netherlands Media Art Institute, www.elephantsdream.org','https://orange.blender.org/download/','2.5'),
 'Tears-of-Steel':('Tears of Steel','Blender Foundation · mango.blender.org','https://mango.blender.org/about/','3.0'),
 'spring_blenderopenmovie':('Spring','Blender Foundation · studio.blender.org','https://studio.blender.org/projects/spring/pages/about/','4.0'),
 'CosmosLaundromatFirstCycle':('Cosmos Laundromat','Blender Foundation · studio.blender.org','https://studio.blender.org/projects/cosmos-laundromat/','4.0'),
 'CaminandesLlamigos':('Caminandes 3 · Llamigos','Blender Foundation · caminandes.com','https://studio.blender.org/projects/caminandes-3/pages/credits/','3.0'),
 'Caminandes2GranDillama':('Caminandes 2 · Gran Dillama','Blender Foundation · caminandes.com','https://studio.blender.org/projects/caminandes-2/','3.0')}
# Query seeds, never claimed to be a ranking. Sort by actual public pageviews from two complete weeks.
BANK={
'wild': [('Diệc bắt cá','Great blue heron'),('Quăng chài','Cast net'),('Cá voi lưng gù','Humpback whale'),('Cá mập trắng lớn','Great white shark'),('Bạch tuộc','Octopus'),('Cá chép Koi','Koi'),('Gấu trúc lớn','Giant panda'),('Chim cánh cụt hoàng đế','Emperor penguin'),('Rồng Komodo','Komodo dragon'),('Cá voi sát thủ','Orca'),('Rái cá','Otter'),('Sứa','Jellyfish'),('Hồng hạc','Flamingo'),('Cá đuối manta','Manta ray'),('Mèo rừng','Wildcat'),('Mực nang','Cuttlefish'),('Báo săn','Cheetah'),('Gấu Bắc Cực','Polar bear'),('Rùa biển','Sea turtle'),('Chim ruồi','Hummingbird'),
 ('Nòng nọc','Tadpole'),('Bọ que','Phasmatodea'),('Bọ rùa','Coccinellidae'),('Kiến lửa','Fire ant'),('Ong nghệ','Bumblebee'),('Ong','Bee'),('Mòng biển','Gull'),('Thỏ','Rabbit'),('Ngựa','Horse'),('Gà','Chicken'),('Mèo','Cat'),('Nhện','Spider'),
 ('Bò rừng bison Mỹ','American bison'),('Sói xám','Wolf'),('Gấu xám Bắc Mỹ','Grizzly bear'),('Gấu đen Mỹ','American black bear'),('Nai sừng xám','Elk'),('Cừu sừng lớn','Bighorn sheep'),('Gà gô cổ khoang','Ruffed grouse'),('Ếch đồng ca phương Bắc','Boreal chorus frog')],
'food':[('Gói hoành thánh','Wonton'),('Mì kéo tay','Lamian'),('Bánh trứng đường phố','Bánh tráng nướng'),('Sushi','Sushi'),('Dâu tây','Strawberry'),('Phô mai','Cheese'),('Xúc xích','Sausage'),('Bánh sô cô la','Chocolate cake'),('Phở','Pho'),('Bánh mì','Bánh mì'),('Ramen','Ramen'),('Bánh mochi','Mochi'),('Pizza','Pizza'),('Bánh xèo','Bánh xèo'),('Bánh croissant','Croissant'),('Takoyaki','Takoyaki'),('Trà sữa trân châu','Bubble tea'),('Cơm chiên','Fried rice'),('Bít tết','Steak'),('Món cà ri','Curry'),('Bánh bao','Baozi'),('Bánh kếp','Pancake'),('Kim chi','Kimchi'),('Cà phê','Coffee'),('Sô-cô-la','Chocolate'),('Cà chua','Tomato'),('Salad','Salad'),('Trái cây','Fruit'),('Giăm bông','Ham'),('Bánh nướng nhỏ','Cupcake')]}
LABEL={'ocean':'Biển sâu','anime':'Anime mở','film':'Phim mở','wild':'Động vật','food':'Ẩm thực','comic':'Truyện tranh','threads':'Threads','vn':'Việt Nam','search':'Tự tìm'}
def topic(kind,title,source,metric,url,**kw):
    return dict(kind=kind,title=plain(title,132),source=source,metric=metric,link=url,id=key(kind+url+str(kw.get('query',''))),observed=now(),**kw)
def film_list():
    url='https://be-api.us.archive.org/views/v1/short/'+','.join(FILMS)
    data=api(url)
    out=[]
    for ident,(title,author,copyright,version) in FILMS.items():
        stats=data.get(ident,{})
        if not stats.get('have_data') or not isinstance(stats.get('last_7day'),int):continue
        n=stats['last_7day']
        if n>0:out.append(topic('film',title,'Internet Archive',f'{n:,} lượt xem / 7 ngày'.replace(',','.'),'https://archive.org/details/'+ident,archive=ident,week=n,month=stats.get('last_30day',0),metricUrl=url,topicType='weekly'))
    return sorted(out,key=lambda v:-v['week'])
def stats(args):
    kind,label,en,end=args
    encoded=quote(en.replace(' ','_'),safe='')
    url='https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/'+encoded+'/daily/'+(end-timedelta(days=13)).strftime('%Y%m%d')+'00/'+end.strftime('%Y%m%d')+'00'
    x=api(url,timeout=11)['items']
    rows=sorted(x,key=lambda z:z['timestamp'])
    if len(rows)<12:return None
    recent=rows[-7:];prev=rows[-14:-7];week=sum(r['views'] for r in recent);older=sum(r['views'] for r in prev)*7/len(prev)
    if week<15:return None
    pct=round(100*(week/max(1,older)-1))
    return topic(kind,label,'Wikipedia EN',f'{week:,} lượt đọc / 7 ngày  ·  {pct:+}%'.replace(',','.'),'https://en.wikipedia.org/wiki/'+encoded,
                 query=en,week=week,previous=round(older),growth=pct,last=recent[-1]['timestamp'][:8],metricUrl=url,topicType='views')
def interest(kind):
    end=datetime.now(timezone.utc).date()-timedelta(days=2)
    # Public Wikimedia API etiquette: a small pool, a local six-hour snapshot and dated results.
    cache=DATA/('views-'+kind+'.json')
    old=read(cache,{})
    stamp=key(json.dumps(BANK[kind])+'-2')
    fresh=time.time()-old.get('saved',0)<6*3600
    if fresh and old.get('stamp')==stamp and old.get('rows'):return old['rows']
    # Reuse already collected articles while adding any new topics to the radar.
    rows=[r for r in old.get('rows',[]) if fresh and r.get('query') in {en for _,en in BANK[kind]}]
    known={r['query'] for r in rows}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(stats,(kind,vi,en,end)) for vi,en in BANK[kind] if en not in known]
        for job in as_completed(jobs):
            try:
                v=job.result()
                if v:rows.append(v)
            except Exception:continue
    rows.sort(key=lambda z:-(min(350,z['growth'])+math.log10(z['week'])*15))
    if rows:
        write(cache,dict(saved=old['saved'] if fresh and known else time.time(),stamp=stamp,rows=rows))
    elif time.time()-old.get('saved',0)<2*86400 and old.get('rows'):
        rows=[dict(x,metric=x['metric']+' · đã lưu '+x.get('last','')) for x in old['rows']]
    return rows
def trend_vn():
    base='https://trends.google.com/trending/rss?geo=VN'
    tree=ET.fromstring(fetch(base))
    out=[]
    for i,q in enumerate(tree.findall('.//item')):
        t=plain(q.findtext('title'),115);v=plain(q.findtext('{*}approx_traffic'),28)
        when=q.findtext('pubDate') or ''
        try:age=(datetime.now(timezone.utc)-parsedate_to_datetime(when)).total_seconds()
        except Exception:continue
        if not -3600<age<3*86400 or not t:continue
        highlights=[plain(a.text,160) for a in q.findall('.//{*}news_item_title') if a.text][:3]
        out.append(topic('vn',t,'Google Trends VN',f'{v} lượt tìm  ·  #{i+1}' if v else f'Vị trí #{i+1}','https://trends.google.com/trending?geo=VN&query='+quote(t),query=t,topicType='trending',moment=when,traffic=v,headlines=highlights,metricUrl=base))
    return out
def comics():
    home='https://www.peppercarrot.com/0_sources/'
    chapters=re.findall(r'href="(ep[0-9]{2,3}_[\w-]+)/"',get(home),re.I)
    out=[]
    for ref in sorted(set(chapters),reverse=True):
        no=int(re.match(r'ep(\d+)',ref)[1])
        label=ref.split('_',1)[-1].replace('-',' ')
        out.append(topic('comic',f'Pepper & Carrot · {no:02d} · '+label,'David Revoy',f'Tập {no}  ·  CC BY 4.0','https://www.peppercarrot.com/en/webcomic/'+ref+'.html',episode=ref,topicType='catalog'))
    return out
def thread_link(url):
    u=urlsplit(plain(url,950));host=(u.hostname or '').lower()
    m=re.fullmatch(r'/(@[a-zA-Z0-9._]{1,50}/post|t)/([A-Za-z0-9_-]{5,40})/?(?:media/?)?',unquote(u.path))
    if u.scheme!='https' or u.username or host not in ('threads.net','www.threads.net','threads.com','www.threads.com') or not m:raise Problem('Dùng đường dẫn một bài Threads dạng https://www.threads.com/@ten/post/ID.')
    return 'https://www.threads.com/'+m[1]+'/'+m[2]
def recent_threads(url,days,age_limit=86400):
    """Public headlines only. Keep the exact query, rank and original observation date."""
    from email.utils import parsedate_to_datetime
    items=[];cut=time.time()
    root=DATA/'topics'
    if root.is_symlink():return []
    for f in root.glob('????????????????????.json'):
        try:
            if f.is_symlink() or f.stat().st_size>25000 or f.stat().st_mtime<cut-age_limit:continue
            old=read(f,{})
            if not isinstance(old,dict) or old.get('topicType')!='headline' or old.get('kind')!='threads' or old.get('metricUrl')!=url:continue
            if not old['link'].startswith('https://news.google.com/') or not old.get('postText'):continue
            if not 0<=cut-datetime.fromisoformat(old['observed']).timestamp()<=age_limit:continue
            hours=(cut-parsedate_to_datetime(old['moment']).timestamp())/3600
            if not -1<hours<=days*24+6:continue
            rank=re.match(r'^#([0-9]{1,4}) ',old['metric'])
            if not rank or old['id']!=key('threads'+old['link']):continue
            metric=f'#{int(rank[1])} trong kết quả  ·  {max(0,int(hours))} giờ trước  ·  đã lưu'
            items.append({**old,'metric':metric,'cachedHeadline':True})
        except (AttributeError,ValueError,TypeError,KeyError,IndexError,OverflowError,OSError):continue
    return sorted(items,key=lambda x:int(x['metric'][1:].split()[0]))[:40]
def thread_news(keyword='',days=3):
    # Public syndicated news feed items. These are discussion prompts, never invented replies.
    q='site:threads.com when:'+str(int(days))+'d '+plain(keyword,75)
    url='https://news.google.com/rss/search?'+urlencode({'q':q.strip(),'hl':'vi','gl':'VN','ceid':'VN:vi'})
    fresh=recent_threads(url,days,1500)
    if fresh:return fresh
    try:tree=ET.fromstring(fetch(url))
    except (OSError,sp.TimeoutExpired,Problem,ET.ParseError,ValueError):
        cached=recent_threads(url,days)
        if cached:return cached
        raise
    out=[];seen=set()
    for rank,n in enumerate(tree.findall('.//item'),1):
        date=n.findtext('pubDate') or '';src=n.find('source');surl=src.get('url','') if src is not None else ''
        if urlsplit(surl).hostname not in ('www.threads.com','threads.com','www.threads.net','threads.net'):continue
        try:age=(datetime.now(timezone.utc)-parsedate_to_datetime(date)).total_seconds()/3600
        except Exception:continue
        if not -1<=age<=days*24+6:continue
        title=strip_tags(n.findtext('title'),420).removesuffix(' - Threads').strip()
        link=n.findtext('link') or ''
        if not link.startswith('https://news.google.com/') or len(title)<32 or title in seen or re.search(r'Say more|\(@[\w.]+\)|on Threads|^@\w|^Threads\b|sex|18\+|cá cược|xin link|nhà cái|lô đề|bóng đá trực tiếp|số đề|kiếm tiền nhanh|chuyển khoản|0\d{8,10}',title,re.I): continue
        seen.add(title)
        out.append(topic('threads',title[:130],'Threads · Google Tin tức',f'#{rank} trong kết quả  ·  {max(0,int(age))} giờ trước',link,postText=title,topicType='headline',moment=date,metricUrl=url))
    return out or recent_threads(url,days)
def thread_shared():
    # Real public Threads URLs shared with Hacker News. The score belongs to HN.
    endpoint='https://hn.algolia.com/api/v1/search_by_date'
    rows=api(endpoint,{'query':'threads.com/@','tags':'story','restrictSearchableAttributes':'url','hitsPerPage':35})['hits']
    result=[]
    for r in rows:
        try:perma=thread_link(r.get('url'))
        except Exception:continue
        when=r.get('created_at','')[:10]
        result.append(topic('threads',r.get('title',''),'Threads · Hacker News',f"{int(r.get('points') or 0)} điểm HN  ·  {when}",perma,topicType='share',discussion=str(r['objectID']),moment=when,metricUrl='https://news.ycombinator.com/item?id='+str(r['objectID'])))
    return result
def discussion_seeds():
    """Two public search strings, never an account identifier, email or raw post."""
    phrases=('đi làm','tốt nghiệp','đi ăn','đọc truyện','về quê','nuôi mèo','đi học','đi du lịch','ăn cơm','xem phim','bạn cùng phòng','lần đầu đi làm')
    day=(datetime.now(timezone.utc)+timedelta(hours=7)).date().toordinal()
    rotating=[phrases[day%len(phrases)],phrases[(day+5)%len(phrases)]]
    try:
        for x in trend_vn():
            q=plain(x.get('title'),100)
            if re.fullmatch(r'[^\W\d_][^\W\d_ ]*(?: [^\W\d_]+){0,4}',q,re.UNICODE) and 3<=len(q)<=45 and fold(q) not in {fold(a) for a in rotating}:
                return [(q,'Google Trends VN'),(rotating[0],'Chủ đề luân phiên')]
    except (Problem,OSError,ET.ParseError,sp.TimeoutExpired,ValueError,KeyError):pass
    return [(q,'Chủ đề luân phiên') for q in rotating]
def official_threads(keyword,token):
    import sys
    sys.path.insert(0,str(HERE/'src'))
    import threads_read as tr
    if not token:raise Problem('Cần quyền Threads API cho lần tìm này.')
    keyword=plain(keyword,75)
    requests=[(keyword,'Bạn nhập')] if keyword else discussion_seeds()
    out=[];seen=set()
    since=int(time.time()-7*86400)
    for phrase,origin in requests:
        def api_read(src,params):
            return tr.read_api(src,{**params,**({} if keyword else {'since':since})},token)
        try:result=tr.search(phrase,'TOP',api_read,22 if keyword else 14)
        except (ValueError,RuntimeError) as exc:
            if out:break
            raise Problem(plain(exc,180)) from None
        for i,x in enumerate(result['data'],1):
            txt=plain(x.get('text'),1400)
            if len(txt)<16 or not x.get('id'):continue
            try:
                ident=tr.media_id(str(x['id']))
                link=thread_link(x.get('permalink',''))
            except (ValueError,Problem):continue
            if ident in seen:continue
            seen.add(ident)
            date=plain(x.get("timestamp",""),10)
            metric=f'TOP #{i} · {phrase}'+(' · '+date if date else '')
            out.append(topic('threads',txt,'Threads API',metric,link,topicType='meta',apiID=ident,postText=txt,
                    searchTerm=phrase,seedSource=origin,metaRank=i,hasReplies=x.get('has_replies') is True,moment=date))
    return out
def collected(kind,keyword='',token=''):
    if kind=='threads' and token:return official_threads(keyword,token)
    if kind=='threads':
        headlines=[];known=set()
        queries=[(keyword,3)] if keyword else [('',3),('"đi làm"',7),('"có ai"',7),('"nhận ra"',7)]
        for phrase,days in queries:
            try:found=thread_news(phrase,days)
            except (Problem,OSError,sp.TimeoutExpired,ValueError,ET.ParseError):continue
            for x in found:
                k=fold(x.get('postText'))
                if not k or k in known:continue
                known.add(k);headlines.append(x)
        headlines.sort(key=reply_value,reverse=True)
        try:shared=thread_shared() if not keyword else []
        except Exception:shared=[]
        return headlines[:18]+shared[:10]
    if kind in BANK:
        from footage import catalog,listings
        import parks
        from open_kitchen import find as kitchen,page as kitchen_page
        from open_actions import find as action
        rows=interest(kind);pool=catalog()
        # If pageview data is missing, the collection remains usable under a
        # separate label. A catalog entry is never a popularity measurement.
        present={r['query'] for r in rows}
        for label,q in BANK[kind]:
            if q in present:continue
            clips=parks.pages(q) if kind=='wild' else []
            refs=listings(q,pool)
            if action(q):
                rows.append(topic(kind,label,'Wikimedia Commons','Tư liệu đã xem · chưa có số lượt đọc',kitchen_page(action(q)),query=q,topicType='stock'))
            elif kind=='food' and kitchen(q):
                rows.append(topic(kind,label,'Wikimedia Commons','Tư liệu nấu ăn · chưa có số lượt đọc',kitchen_page(kitchen(q)),query=q,topicType='stock'))
            elif clips or refs:
                name,link=('Yellowstone · NPS',clips[0]) if clips else ('Internet Archive','https://archive.org/details/'+refs[0]['identifier'])
                rows.append(topic(kind,label,name,'Kho tư liệu · chưa có số lượt đọc',link,query=q,topicType='stock'))
        for row in rows:
            refs=listings(row.get('query',''),pool)
            if kind=='food' and kitchen(row.get('query','')):row['kitchen']=True
            if action(row.get('query','')):row['actionStudy']=True
            if refs:row['archiveCount']=len(refs)
            if kind=='wild' and parks.term(row.get('query','')):row['park']=True
        return rows
    if kind=='ocean':
        from ocean import catalog
        return catalog()
    if kind=='anime':
        from open_movies import anime_topics
        return anime_topics()
    if kind=='film':
        from open_movies import peer_topics
        rows=[]
        for provider in (film_list,peer_topics):
            try:rows+=provider()
            except (OSError,ValueError,KeyError,Problem,sp.TimeoutExpired):continue
        return rows
    if kind=='vn':return trend_vn()
    if kind=='comic':return comics()
    if kind=='search' and keyword:
        z=plain(keyword,90)
        return [topic('search',z,'Tìm tư liệu theo chủ đề','Internet Archive · Commons · Openverse','https://commons.wikimedia.org/wiki/Special:MediaSearch?search='+quote(z),query=z,topicType='topic')]
    raise Problem('Chọn một nguồn để tìm chủ đề.')
def scan(kind='',keyword='',token=''):
    dirs()
    kinds=['film','threads','wild','food','vn','comic','anime','ocean'] if kind in ('mixed','all','') else [kind]
    results={};failed={}
    def one(k):
        try:
            rows=collected(k,keyword if k in ('search','threads') else '',token if k=='threads' else '')
            if not rows:raise Problem('Chưa có kết quả đủ điều kiện.')
            results[k]=rows
        except Exception as exc:failed[k]=plain(exc,165)
    with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(one,kinds))
    if not results:raise Problem('Không có nguồn phù hợp. '+' '.join(failed.values())[:285])
    data=[]
    for i in range(48):
        for k in kinds:
            rows=results.get(k,[])
            if i<len(rows):data.append(rows[i])
    snap=dict(at=now(),kind=kind,items=data,problems=failed)
    write(DATA/'radar.json',snap)
    for t in data:write(DATA/'topics'/(t['id']+'.json'),t)
    return snap
def resolve_topic(ident):
    if not re.fullmatch('[0-9a-f]{20}',str(ident)):raise Problem('Mã chủ đề sai định dạng.')
    d=read(DATA/'topics'/(ident+'.json'))
    if not d or d.get('id')!=ident:raise Problem('Hãy quét lại để cập nhật chủ đề.')
    return d


def reply_value(t):
    """Editorial suitability only. Never report this as likes, views or rank."""
    s=plain(t.get('postText') or t.get('title'),700)
    from word_review import flagged
    if flagged(s):return -1
    if not s or re.search(r'https?://|\b(?:sỉ lẻ|cá cược|liên hệ|check ib|inbox|zalo|mua ngay|tuyển dụng|tuyển cộng tác viên|kiếm tiền|sale off|freeship|săn deal|chốt đơn|mã giảm giá|xả kho|cọc trước|ib mình|đề đóm|tài xỉu|đăng ký ngay|miễn phí vận chuyển|giá sốc|hotline|điện thoại|khuyến mãi|tặng code|chốt số|bán acc|thanh lý|tăm lô|link bio|xin vía|follow chéo|soi cầu|cược|jackpot|casino|người lớn|bạo lực|vụ án|tử vong|tự tử|bệnh nhân|bóc phốt|cổ phiếu|đầu tư|vay vốn)\b|@|#[^ ]+|0\d{8,10}',s,re.I):return -1
    w=s.split()
    if t.get('topicType')=='headline':
        if not re.search(r'[À-ỹđĐ]',s) or re.search(r'[\u0E00-\u0E7F]|\.([a-zđ])|.{1}\b(?:hạp với|vậy á|cũng thế|là vậy|thôi á|bà ơi|còn nữa|cũng vậy|nữa nha|từ đó|sau đó)[.!?) ]*$|(?:aaa+|ơơơ+|ooo+|=+\)+|[!?]{3}|^[Ee] cũng |^[Cc]ười vậy|^[Cc]hơi lẹ)|\b(?:showcase|stream|cover|fanclub|fans|tung suộc|lên đơn|giang hồ|merch|kiếm khách|checkin|giỏ hàng|bán hàng|off the record|rapper|đặt hàng|cho xin|vé xem|phần quà|vinh danh)\b',s,re.I):return -1
        if re.search(r'\b(?:chỗ mua|tìm mua|giúp em tìm|xin địa chỉ|cố lên|tuyển chọn|đồng hành cùng|dạo này thế nào|kết bạn)\b|\b(?:Rcm|CD player|fandom)\b',s,re.I):return -1
        if not re.search(r'\b(?:nhận ra|thắc mắc|có ai|lần đầu|đi làm|tại sao|lỡ|vừa|thế nào|nếu|khách|bạn cùng|hôm qua|có nên|vì sao|có bao giờ|mỗi khi|sao lại|tưởng|không biết|ai ngờ|chia tiền|trớ trêu|khó xử|chuyện là)\b',s,re.I):return -1
    if len(w)<11 or len(set(fold(s).split()))<9 or re.search(r'…$|\.\.\.$',s):return -1
    quality=3+min(8,len(w)*.14)
    if t.get('topicType')=='headline':
        try:age=max(0,(datetime.now(timezone.utc)-parsedate_to_datetime(t['moment'])).total_seconds()/3600)
        except Exception:age=96
        quality+=max(0,7-age*.07)
        if re.search(r'\b(?:chuẩn bị|đến lúc|tới lúc|mãi mới|cứ tưởng|hóa ra|ai ngờ|khách chỉ|thế mà|cuối cùng)\b',s,re.I):quality+=7
    if '?' in s:quality+=5
    if re.search(r'\b(?:nếu|vì sao|tại sao|làm sao|ai ngờ|nhận ra|thế nào|có nên|lần đầu|tưởng|cho mình hỏi|mọi người|mình vừa|các bạn|thắc mắc|lỡ|có ai)\b',s,re.I):quality+=6
    if re.search(r'[.!?]$',s):quality+=3
    if re.search(r'[à-ỹđĐ]',s):quality+=3
    return quality
