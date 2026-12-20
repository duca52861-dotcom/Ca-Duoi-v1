"""Direct feeds of open movies. A mirror is tried only for the exact same title."""
from core import *
from net import api,record,cached
from urllib.parse import urlparse,quote
# The IDs below point to Blender Studio's own channel. We use the API's downloadable
# files, never an embedded streaming playlist or a cached, time-limited signed URL.
STUDIO={
 'CaminandesLlamigos':'23f3ef79-15dc-44c5-aa45-cf92e78a4509',
 'Caminandes2GranDillama':'fb70d459-48d2-4db5-adba-813c84f9200a',
 'Sintel':'0eb052d0-fd51-43e6-aa33-ecdbf77a5d40',
 'BigBuckBunny_124':'bf1f3fb5-b119-4f9f-9930-8e20e892b898',
 'ElephantsDream':'cccc3e60-0291-4ecc-aa56-39b2e2c7d0d5',
 'Tears-of-Steel':'8533ea43-4271-4a57-9694-e9d0b35e1aa1',
 'spring_blenderopenmovie':'3d95fb3d-c866-42c8-9db1-fe82f48ccb95',
 'CosmosLaundromatFirstCycle':'f507dfdc-e73e-45a4-9778-d758cbe1ce96',
 'hero-studio':'3eb93cab-79a2-4fd5-a636-d42e5c59ddea',
 'glass-half-studio':'64222c8a-c4c7-4b3b-9850-7fb2078edcf6',
 'daily-dweebs-studio':'7b2eff2a-35f2-4403-9d88-d0dd6e4b5ba1'}
ADDITIONAL={
 'hero-studio':('HERO','Phim ngắn của Daniel Martínez Lara. Nhân vật được vẽ tay trong không gian ba chiều bằng Grease Pencil. Chú ý đến chuyển động máy quay và nét bút.'),
 'glass-half-studio':('Glass Half','Hai người mê tranh có cách hiểu trái ngược khi đi xem triển lãm, cho tới lúc họ cùng tán thành một thứ. Phim do Beorn Leonard đạo diễn.'),
 'daily-dweebs-studio':('The Daily Dweebs','Câu chuyện về chú chó Dixey ở ngoại ô nước Mỹ thập niên 1950. Đạo diễn Hjalti Hjalmarsson.')}
ANIME={
 'morevna-ep.-3-0-2-english':(3,'Morevna · Tập 3'),
 'morevna-ep.-4-0-2-english':(4,'Morevna · Tập 4')}
def peer_topics():
    from scout import topic
    path='https://video.blender.org/api/v1/video-channels/blender_open_movies/videos'
    data=api(path,{'count':50},timeout=13)['data']
    rows={x.get('uuid'):x for x in data}
    out=[]
    for ident,(name,desc) in ADDITIONAL.items():
        uid=STUDIO[ident];v=rows.get(uid)
        if not v or (v.get('licence') or {}).get('id')!=1:continue
        url='https://video.blender.org/videos/watch/'+uid
        out.append(topic('film',name,'Blender Studio',f'{v["views"]:,} lượt xem tích lũy'.replace(',','.'),url,archive=ident,allViews=int(v['views']),topicType='studio',metricUrl=path+'?count=50'))
    return sorted(out,key=lambda x:-x['allViews'])
def peer_film(t,defaults,context):
    ident=t['archive'];uid=STUDIO[ident];path='https://video.blender.org/api/v1/videos/'+uid
    raw=api(path,timeout=14);lic=(raw.get('licence') or {}).get('id')
    if raw.get('uuid')!=uid or raw.get('channel',{}).get('name')!='blender_open_movies' or not raw.get('downloadEnabled') or lic not in (None,1):raise Problem('Kênh phát hành không cung cấp bản tải phù hợp.')
    url='https://video.blender.org/videos/watch/'+uid
    if ident in ADDITIONAL:
        if lic!=1:raise Problem('Chưa xác minh được giấy phép của bản phim.')
        name,context=ADDITIONAL[ident];author='Blender Foundation · Blender Studio';source=url;license_name='CC BY';lic_url='https://creativecommons.org/licenses/by/4.0/'
    else:
        name,author,source,version=defaults
        license_name='CC BY '+version;lic_url='https://creativecommons.org/licenses/by/'+version+'/'
    files=[]
    for f in raw.get('files',[]):
        h=f.get('resolution',{}).get('id') or 0;size=int(f.get('size') or 0)
        dest=f.get('fileUrl','')
        if h<360 or size>265_000_000 or size<1_000_000 or not re.fullmatch(r'https://video\.blender\.org/(?:object-storage|static)/[\w./-]+\.mp4',dest):continue
        score=min(h,900)/10-size/6.5e6
        if (CACHE/(key(dest)+'.mp4')).exists():score+=100
        files.append((score,h,size,dest))
    problems=[]
    for _,h,size,dest in sorted(files,reverse=True)[:2]:
        try:
            step(10,f'Tải từ Blender Studio · {name} · {h}p · {size/1e6:.1f} MB')
            p,hit=cached(dest,'.mp4',cap=size+65536,expected=size)
            r=record(p,name,author,license_name,source,licenseURL=lic_url,download=dest,mirror=url,retrieved=now(),cache=hit,fromAPI=path)
            return dict(kind='story',assets=[r],topic=t,context=context,warnings=[],method='film')
        except (OSError,Problem,sp.TimeoutExpired) as exc:problems.append(str(exc)[:95])
    raise Problem('Kênh Blender chưa có MP4 đọc được. '+' '.join(problems)[:155])
def anime_topics():
    from scout import topic
    url='https://be-api.us.archive.org/views/v1/short/'+','.join(ANIME)
    try:stats=api(url,timeout=10)
    except (OSError,Problem,sp.TimeoutExpired):stats={}
    result=[]
    for ident,(num,name) in ANIME.items():
        n=stats.get(ident,{}).get('last_7day')
        link=f'https://morevnaproject.org/anime/episode-{num}/'
        metric=(f'{n:,} lượt xem bản lưu / 7 ngày'.replace(',','.') if isinstance(n,int) else 'Phim mở')+' · CC BY-SA'
        result.append(topic('anime',name,'Morevna Project',metric,link,archive=ident,week=n,metricUrl=url,topicType='anime'))
    return sorted(result,key=lambda t:-(t.get('week') or 0))
def anime_film(t):
    ident=t.get('archive')
    if ident not in ANIME:raise Problem('Nguồn anime này chưa xác định được quyền sử dụng.')
    ep,name=ANIME[ident];page='https://archive.org/metadata/'+ident
    data=api(page);meta=data.get('metadata',{})
    license_url='https://creativecommons.org/licenses/by-sa/4.0/'
    if meta.get('identifier')!=ident or meta.get('mediatype')!='movies' or meta.get('licenseurl','').replace('http:','https:').rstrip('/')!=license_url.rstrip('/'):
        raise Problem('Giấy phép của bản anime trên kho khác với thông tin từ tác giả.')
    fs=[f for f in data.get('files',[]) if f.get('name','').lower().endswith('.mp4') and 0<int(f.get('size',0))<=245_000_000 and f.get('sha1') and 585<float(f.get('length') or 0)<665]
    for f in sorted(fs,key=lambda r:int(r['size'])):
        try:
            size=int(f['size']);dest='https://archive.org/download/'+ident+'/'+quote(f['name'])
            step(11,f'Tải {name} · phụ đề hoặc lời thoại tiếng Anh · {round(size/1e6)} MB')
            p,hit=cached(dest,'.mp4',cap=size+65000,sha1=f['sha1'],expected=size)
        except (OSError,Problem,sp.TimeoutExpired):continue
        rec=record(p,name,'Morevna Project · morevnaproject.org','CC BY-SA 4.0',t['link'],licenseURL=license_url,download=dest,mirror='https://archive.org/details/'+ident,retrieved=now(),cache=hit,fromAPI=page,sourceSHA1=f['sha1'])
        return dict(kind='story',topic=t,method='film',assets=[rec],context=f'Morevna tập {ep}, phim hoạt hình độc lập của Morevna Project, phóng tác truyện cổ Nga trong bối cảnh tương lai. Dùng hình và hội thoại làm bằng chứng. Nhân vật chính có Marya Morevna và Ivan.',shareAlike=license_url,warnings=['Morevna dùng CC BY-SA 4.0. Khi đăng bản phóng tác, giữ ghi công và áp dụng cùng giấy phép cho bản chuyển thể. Đọc điều kiện trước khi đăng.'])
    raise Problem('Chưa tải xong bản anime từ kho, hãy chọn tập khác hoặc dùng bản được phép trên máy.')
