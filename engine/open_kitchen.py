"""Searchable cooking footage with live Commons licensing and exact edition notes.

An approved source row contains no executable content. The API must still match
the uploader's licence, file bytes, format and review flags before download.
"""
from __future__ import annotations
from core import *
from net import api,strip_tags,cached,record
from urllib.parse import quote, urlsplit
SOURCES={
'lamian':dict(label='Mì kéo tay',pageid=77136104,author='I Ate My Way Through',
        file='A lesson in making Chinese hand-pulled noodles (lamian).webm',
        aliases=('mì kéo tay','mì kéo','mì kéo sợi','kéo mì','mì lan châu','lamian','hand pulled noodles'),
        sha1='7c1b015def7b4f1e7c112d7ecdb3d84092b9de09',sha256='faa1bc795e210f5e0e077ac4e9f2d41c4c5cc71db4a4a6144621f04c4e25319f',
        size=7437968,source='I Ate My Way Through ghi hình làm mì kéo tay. Phần mô tả cho biết màu bột đến từ nước ép rau. Không rõ loại rau.',
        angle='Vì sao khi đôi tay cứ kéo ra rồi đưa về sát nhau thì từ một dải bột lại ra cả bó sợi? Hãy chỉ chỗ gập và đối chiếu với lúc đầu.',
        observations=[
            (1.35,'Người làm lăn khối bột xanh trên mặt bàn.',5),
            (3.8,'Giữa hai bàn tay có một dải bột dài màu xanh.',3),
            (4.9,'Hai tay dang ra, kéo dải bột theo chiều ngang.',5),
            (5.95,'Đưa hai đầu bột lại gần nhau để gập đôi.',4),
            (7.1,'Hai tay lại kéo dải bột đã gập ra hai bên.',3),
            (9.55,'Người làm đưa các đầu bột về cùng một tay, phần giữa chùng xuống thành vòng.',4),
            (11.5,'Khi người làm dang tay, thấy nhiều sợi màu xanh chạy song song.',5),
            (14.8,'Các sợi được gập lại rồi kéo ra tiếp.',4),
            (16.75,'Một bó sợi giờ nằm giữa hai tay, mỗi sợi mảnh hơn dải bột ban đầu.',5),
            (18.4,'Bó sợi được nâng khỏi mặt bàn.',3)]),
'egg':dict(label='Bánh trứng đường phố',pageid=104689560,author='LouLou Ceylon',
        file='Banh trung- Egg Taco - Vietnam Street Food Vietnam style - 계란빵.webm',
        aliases=('bánh trứng đường phố','bánh trứng đường phố Việt Nam','bánh tráng nướng','bánh trứng','bánh trứng nướng','egg taco','bánh tráng nướng Việt Nam'),
        sha1='8ffa5a3f536dbd9b1539594e018efaf08c6a4a28',sha256='0e33e3a52175c6f98218b797a6192faa906a7edebcf7f69bad3b1e84cfa5105b',
        size=58302983,source='Một xe bán đồ ăn đường phố ở Việt Nam. Trong khung hình có vỉ nướng và khuôn tròn nhiều ô. Không rõ nơi bán, giá và tên từng nguyên liệu.',
        angle='Chú ý hai dụng cụ trên cùng một xe. Khi theo dõi chiếc bánh tráng tròn trên vỉ, rất dễ bỏ qua món trong khuôn nhỏ ở phía sau. Sau cùng món nào được gấp và món nào được lấy từng chiếc?',
        observations=[
            (7,'Trên xe có vỉ nướng tròn ở trước, khuôn nhiều ô tròn ở sau.',5),
            (20.7,'Người bán rải đồ lên một tấm bánh tráng tròn mỏng trên vỉ.',4),
            (34.4,'Dùng thìa dàn đều phần nhân trên mặt bánh tráng.',4),
            (48.1,'Bánh tráng vẫn nằm trên vỉ. Tay người bán chuyển sang khuôn nhiều ô ở phía sau.',5),
            (63,'Tay người bán lại hướng về phía vỉ và tấm bánh tráng.',2),
            (89.4,'Người bán nhấc tấm bánh tráng tròn lên khỏi vỉ.',4),
            (103.2,'Người bán thao tác ở khuôn trứng trong lúc bánh tráng vẫn ở phía trước.',3),
            (130.7,'Bánh tráng được gấp đôi ngay trên vỉ.',5),
            (158.2,'Máy quay chuyển cận sang khuôn nhiều ô tròn. Mỗi ô có một phần riêng.',5),
            (185.8,'Người bán chia thêm phần nhân vào từng ô nhỏ.',3),
            (213.2,'Trên khuôn, từng phần tròn nằm tách riêng, có màu đỏ trên mặt.',3),
            (227.2,'Một chiếc nắp tròn được đặt lên khuôn.',3),
            (241,'Người bán xếp rau xanh vào hộp mang đi.',2),
            (295.9,'Người bán đưa từng chiếc bánh trứng tròn từ khuôn vào hộp đã lót rau.',5),
            (309.1,'Từng ô khuôn trống dần khi bánh trứng được lấy ra riêng từng chiếc.',4)])
}
def find(q):
    key=fold(plain(q,96))
    return next((doc for doc in SOURCES.values() if key in {fold(x) for x in doc['aliases']}),None)
def note_for(assets):
    if len(assets)!=1:return
    return next((x for x in SOURCES.values() if x['sha256']==assets[0].get('sha256')),None)
def page(d):
    return 'https://commons.wikimedia.org/wiki/File:'+quote(d['file'].replace(' ','_'),safe='_-.,')
def material(doc,data):
    from acquire import wiki_lic
    r=data.get('query',{}).get('pages',{}).get(str(doc['pageid']),{})
    v=(r.get('videoinfo') or [{}])[0];meta=v.get('extmetadata',{})
    if (r.get('title')!='File:'+doc['file'] or v.get('mime')!='video/webm' or v.get('sha1')!=doc['sha1'] or v.get('size')!=doc['size'] or
            not (10 if doc.get('category') else 15)<float(v.get('duration',0))<500 or strip_tags(meta.get('Artist',{}).get('value',''))!=doc['author']):
        raise Problem('Tư liệu đã thay đổi. Hãy kiểm tra lại bản trên Commons.')
    licence=wiki_lic(meta)
    categories=meta.get('Categories',{}).get('value','').casefold()
    if doc.get('category'):
        expected=doc['licence'];urlmeta=strip_tags(meta.get('LicenseUrl',{}).get('value','')).replace('http://','https://')
        allowed=(re.fullmatch(r'https://creativecommons\.org/publicdomain/zero/1\.0(?:/deed\.en|/)?',urlmeta)
                 if expected=='CC0 1.0' else urlmeta.rstrip('/')=='https://creativecommons.org/licenses/by/4.0')
        valid=(licence and licence[0]==expected and allowed and abs(v['duration']-doc['duration'])<.025 and
               'self-published work' in categories.split('|') and strip_tags(meta.get('Credit',{}).get('value',''))=='Own work')
    else:
        valid=(licence and licence[0]=='CC BY 3.0' and licence[1].rstrip('/')=='https://creativecommons.org/licenses/by/3.0'
              and 'license reviewed by youtubereviewbot' in categories)
    if not valid or re.search('review needed|unreviewed|deletion|copyright violation|disputed|no permission|missing permission|licen[cs]e review needed',categories):
        raise Problem('Chưa đối chiếu được ghi công và giấy phép của video.')
    url=v['url'].split('?')[0]
    if not re.fullmatch(r'https://upload\.wikimedia\.org/wikipedia/commons/[0-9a-f]/[0-9a-f]{2}/[^/\\?#]+\.webm',url):
        raise Problem('Liên kết tư liệu không hợp lệ.')
    return url,licence,float(v['duration'])
def acquire(doc,topic):
    step(9,'Đối chiếu đúng tệp và giấy phép trên Wikimedia Commons')
    data=api('https://commons.wikimedia.org/w/api.php',{'action':'query','format':'json','prop':'videoinfo','pageids':doc['pageid'],'viprop':'url|extmetadata|mime|size|sha1'},timeout=18)
    url,lic,seconds=material(doc,data)
    step(11,'Lấy clip gốc của '+doc['author'])
    p,hit=cached(url,'.webm',cap=doc['size']+200000,sha1=doc['sha1'],expected=doc['size'])
    if file_sha(p)!=doc['sha256']:raise Problem('Video không còn trùng bản đã đối chiếu.')
    item=record(p,doc['file'],doc['author'],lic[0],page(doc),licenseURL=lic[1],download=url,
                retrieved=now(),cache=hit,caption=doc['source'],duration=seconds)
    return dict(kind='story',assets=[item],topic=topic,method='commons',context=doc['source'],**({'actionStudy':doc['category']} if doc.get('category') else {'kitchen':True}),
                references=[dict(title=doc['label'],source=doc['author']+' · Wikimedia Commons',url=page(doc),
                             facts=[doc['source']],type='editorial-notes',language='vi',retrieved=now())],
                warnings=['Đối chiếu tác giả và '+lic[0]+' trước khi đăng. Ghi công đã kèm trong mô tả. Bản dựng chỉ dùng hình và lời mới.'])

def assess(s,b):
    if not b.get('kitchen') or s.get('edited'):return []
    d=note_for(b['assets'])
    if not d:return ['Không khớp tư liệu nấu ăn với hình đã xem']
    beats=s.get('beats') or []
    if len(beats)<4:return ['Cần ít nhất bốn mốc để kể được chuyển biến của món ăn.']
    lines=[x['text'].lower() for x in beats];text=' '.join(lines);raw=s['title'].lower()+' '+text
    errors=[]
    if not '?' in lines[0] or len(lines[0].split())>21:errors.append('Câu đọc mở đầu phải là một câu hỏi ngắn về sự thay đổi chính.')
    if re.search(r'\b(?:nhất thế giới|ngon|thơm|bùi|béo|bóp mạnh|mùi|mịn|tanh|tuyệt hảo|chua cay|vàng rụm|giòn|hương vị|tăng gấp|gấp đôi số|số lượng|số sợi tăng|chắc chắn|bước [a-z]+|khéo léo|chuyên nghiệp|bí quyết gia truyền|chính xác|đắt|giá|nghìn|đồng|triệu|tỷ|lợi nhuận|người bạn đồng hành|thưởng thức|hoàn hảo|chín đều|chín nhanh|lâu chín|nóng hổi|để giữ nhiệt|đối chiếu|đổi hướng nhìn|bật mí|mở câu đố)\b|[0-9]',raw):
        errors.append('Chỉ nêu thao tác trông thấy, không đoán mùi vị, số lượng, giá và đừng thêm lời khen.')
    if d is SOURCES['lamian']:
        if re.search(r'\b(?:to hơn|dày|gấp bội|nặng|tăng lên|rau bina|cải bó xôi|ngải cứu|màu thực phẩm|nước sôi|sợi đứt|không đứt|luộc|trụng|tách bằng|dao|thịt|khuôn|núi|gấp tư|gấp (?:ba|bốn)|thành hai sợi|gấp đôi độ|gấp đôi chiều)\b',raw):
            errors.append('Kéo thì sợi mảnh hơn. Không nói gấp bao nhiêu lần, không suy ra độ dày hay thành phần chưa rõ.')
        if re.search(r'\b(?:dải bột đơn|kéo dang|tách thành hai nửa|số sợi gấp|chỉ một lần kéo|kéo một lần|gấp đôi sau mỗi lần)\b',raw):
            errors.append('Cách nói về bột và sợi chưa tự nhiên hoặc chưa có bằng chứng.')
        if 'bột' not in lines[0] and 'sợi' not in lines[0]:errors.append('Câu mở cần nhắc dải bột hoặc sợi mì.')
        if not re.search(r'\b(?:gấp|gập)\b',text) or 'sợi' not in text or 'kéo' not in text:errors.append('Nối việc gập hai đầu và kéo với lúc có nhiều sợi.')
        if not re.search('mảnh|sợi|song song',' '.join(lines[-2:])):errors.append('Câu chốt phải nói kết quả thấy rõ trên tay.')
    else:
        if re.search(r'\b(?:ớt|tôm|bơ|xúc xích|mayonnaise|lạp xưởng|phô mai|ngô|bắp|thịt|bột mì|dầu|mắm|nước sốt|đà lạt|sài gòn|hà nội|tên quán|cháy|bán hết|bánh xèo|bánh khọt|kẹp lại|chiên|cút|trứng gà|trứng vịt|đổ (?:bột|nước)|tưới|lật ngược)\b',raw):
            errors.append('Bỏ tên thành phần, địa điểm và kỹ thuật làm bánh ngoài ghi chú.')
        if not ('khuôn' in text and 'vỉ' in text and re.search('gấp|gập',text) and re.search('từng|riêng',' '.join(lines[-3:]))):
            errors.append('So sánh vỉ và khuôn, bánh tráng gấp lại và bánh nhỏ lấy ra từng chiếc.')
    if not any(k in text for k in ('mình','bạn','để ý','thử nhìn')):errors.append('Nói với người xem về chi tiết khó thấy.')
    return errors

def phrase_prompts(doc,picked):
    """Turn approved observations into abbreviated cues. Keep the full text for audit."""
    notes={
        'lamian':[
            'khối bột xanh trên bàn, lăn',
            'giữa tay · một dải bột',
            'hai tay kéo bột sang hai bên',
            'hai đầu gặp nhau, gập',
            'sau khi gập · lại kéo ra',
            'về một tay · đoạn giữa thành vòng',
            'dang ra · nhiều sợi song song',
            'gập lại · kéo ra tiếp',
            'đầu chỉ một dải · giờ là cả bó sợi mảnh',
            'nhấc bó sợi'],
        'egg':[
            'vỉ đằng trước, khuôn tròn phía sau',
            'bánh tráng tròn mỏng · rải nhân',
            'thìa · dàn nhân',
            'đổi hướng nhìn · bánh ở vỉ, tay ra khuôn phía sau',
            'quay lại vỉ, bánh tráng',
            'nhấc bánh tráng',
            'tay ở khuôn · bánh vẫn trên vỉ',
            'trên vỉ · gấp đôi bánh tráng',
            'cận khuôn · ô tròn tách riêng',
            'nhân · thêm từng ô',
            'từng phần tròn · màu đỏ',
            'đậy nắp khuôn',
            'hộp · lót rau',
            'gắp từng chiếc bánh trứng · từ khuôn vào hộp',
            'khuôn vơi dần · từng chiếc rời nhau']}
    key=next(k for k,v in SOURCES.items() if v is doc)
    cues={fact:hint for (_,fact,_),hint in zip(doc['observations'],notes[key],strict=True)}
    return {str(i):cues[p['fact']] for i,p in enumerate(picked,1)}

def hook_line(outline,s):
    """The local planner sometimes writes its question only on the title line."""
    start=s['beats'][0];line=start['text']
    if not '?' in line:
        lead=outline.get('lead','')
        if not lead and '?' in s['title']:lead=s['title']
        if lead.endswith('?') and 5<=len(lead.split())<=19:
            if fold(lead)==fold(line):start['text']=lead
            elif sum(len(q.split()) for q in (lead,line))<=21:start['text']=lead+' '+line
    if fold(s['title'])==fold(start['text'].split('?')[0]) and outline.get('title') and fold(outline['title'])!=fold(s['title']):
        if len(outline['title'])<48:s['title']=outline['title']
    s['angle']=outline.get('focus') or start['text']

def framing(doc,t):
    """Shot-specific safe crops. Both wrists must stay visible during a pull."""
    if doc is SOURCES['lamian']:
        centre,height=(.334,1008) if t<3.2 else (.396,818)
        if 5.52<t<6.15 or 9.1<t<10.1 or 14.4<t<15.3:centre,height=.392,908
    elif doc is SOURCES['egg']:
        centre,height=(.516,871) if t<12 or 38<t<120 or 231<t<263 else (.538,1008)
        if t>=272:centre,height=.505,935
    else:raise ValueError('Chưa có mốc cho bản này')
    return dict(framed=False,tracking=[centre,centre],cropHeight=height,guard='kitchen')
