"""Plan on source evidence. Separate the choice of angle from spoken copy.

The model can only point at a sampled frame. A numbered reading script is
aligned to the chosen timeline, never mistaken for actual source frame IDs.
"""
from __future__ import annotations
from core import *
from context import fact_block,visible_facts
from fieldnotes import edition,candidates,window
from mind import safe_text,clean_line,titlefix,compact

VI={
'bigfin squid':'mực vây to','glass squid':'mực thủy tinh','isopod':'giáp xác chân đều','octopus':'bạch tuộc','octopuses':'bạch tuộc','squid':'mực','jellyfish':'sứa','manta ray':'cá đuối manta','stingray':'cá đuối','shark':'cá mập','whale shark':'cá mập voi','orca':'cá voi sát thủ','humpback whale':'cá voi lưng gù','whale':'cá voi','dolphin':'cá heo','coral':'san hô','crab':'cua','shrimp':'tôm','seahorse':'cá ngựa','sea star':'sao biển','starfish':'sao biển','eel':'cá chình','sea turtle':'rùa biển','anemone':'hải quỳ','sea cucumber':'hải sâm','sponge':'bọt biển','lobster':'tôm hùm','cuttlefish':'mực nang','siphonophore':'sứa ống','sea urchin':'nhím biển','anglerfish':'cá cần câu','fish':'cá'}
def identity(b):
    if b.get('method')!='ocean':return ''
    title=fold(b['assets'][0].get('name'))
    desc=fold(b.get('context'))
    for text in (title,desc):
        for k in sorted(VI,key=len,reverse=True):
            if re.search(r'\b'+re.escape(k)+r'(?:s|es)?\b',text):return VI[k]
    return ''
def context(b):
    v=edition(b)
    if v and v[0]=='Penguin Bank':return 'Bạch tuộc màu cam. Đoàn thám hiểm ghi nhận nó tiến về phía tàu lặn rồi vùi mình vào lớp trầm tích. Máy quay không cho biết lý do.'
    name=identity(b);desc=plain(b.get('context'),700)
    return (('Tên Việt trong lời kể là '+name+'. ') if name else '')+desc
def bad_signal(s):
    return bool(re.search(r'\b(?:title card|end credits|closing credits|credit sequence|credit roll|production company|text overlaid|cast and crew|intro logo|end screen|credits roll|scrolling text|names of (?:actors|crew)|credits on|film title|film logo|credits next|credits list)\b',s,re.I))
def pool(b,shots):
    valid=[s for s in shots if s.get('usable') and window(b,s.get('at',0)) and not bad_signal(s.get('seen',''))]
    if (b.get('kitchen') or b.get('actionStudy')) and edition(b):
        known=candidates(b,valid)
        if len(known)>=4:return known,True
    if b['method']=='commons':
        # Suppress discarded rack-focus tails and near-clones before writing.
        filtered=[]
        for ix,asset in enumerate(b.get('assets',[])):
            group=[v for v in valid if v['asset']==ix]
            if not group:continue
            if not any('sharpness' in z for z in group):filtered.extend(group);continue
            clean=[z for z in group if z.get('sharpness',1)>=.38]
            if len(clean)<min(4,len(group)):clean=sorted(group,key=lambda z:-z.get('sharpness',1))[:min(4,len(group))]
            keep=[]
            for s in sorted(clean,key=lambda z:-(z.get('sharpness',.5)+.008*z.get('quality',0))):
                if not any(abs(x['at']-s['at'])<1.65 for x in keep):keep.append(s)
            if len(keep)<min(3,len(clean)):keep=clean
            filtered+=keep
        from primers import food_stock
        clear=[s for s in filtered if s.get('sharpness',1)>=.36]
        if food_stock(b) and len(clear)>=4:filtered=clear
        valid=sorted(filtered,key=lambda z:z['id'])
    noted=candidates(b,valid)
    if len(noted)>=min(5,max(3,round(len(valid)*.45))):return noted,True
    out=[]
    for s in valid:
        seen=plain(s.get('seen'),208)
        if b['method']=='ocean' and re.search(r'\b(?:banner|title|white text|credit line|map of|overlaid with text|text reading|captions? reading)\b',seen,re.I):continue
        if b['method']=='commons' and re.search(r'\b(toy|plush|figurine|statue|souvenir|keychain|cartoon|3d printed|illustration|clipart|screenshot|rendered model|ornament|tattoo|artwork|painting)\b',seen,re.I):continue
        speech=plain(re.sub(r'\([^()]{1,100}\)',' ',s.get('heard') or ''),130)
        if len(fold(speech).split())<3:speech=''
        # Single-frame guesses must not become plot points.
        if re.search(r'\b(?:resembles?|resembling|appears to be|looks like|might be|maybe|probably|possibly|could be|seems to be|likely a|presumably)\b',seen,re.I):continue
        quality=s.get('quality',18)
        out.append(dict(id=s['id'],at=s.get('at',0),weight=round(min(4,quality/12+min(1,s.get('motion',0)/10)),2),
            fact=seen+(' · thoại gần đó (nghe tự động, có thể sai) '+speech if speech else '')))
    return out,False
def default_pick(pool,n):
    if len(pool)<=n:return pool
    picks=[]
    # Cover setup and resolution, then maximize both visual quality and novelty in time.
    def choose(z):picks.append(z)
    choose(pool[0]);choose(pool[-1]) if n>1 else None
    times=[x.get('at') or j for j,x in enumerate(pool)]
    while len(picks)<n:
        def rank(row):
            i=pool.index(row)
            distance=min(abs(i-pool.index(p)) for p in picks)
            dt=min(abs(times[i]-times[pool.index(p)]) for p in picks)
            return row.get('weight',1)+min(distance,4)*.36+min(1,dt/6)*1.45
        choose(max((z for z in pool if z not in picks),key=rank))
    return sorted(picks,key=lambda z:z['id'])
def plain_answer(s):
    return re.sub(r'^(?:\s*[-#*>•]+\s*)+','',s.strip()).strip(' *“”"').strip()
def parsed_lines(raw):
    # Accommodate "n |", "n.", "[n]", and a line break between cue and utterance.
    rows=[];preamble=[];pending=None
    for ln in raw.splitlines():
        v=plain_answer(ln)
        if not v:continue
        m=re.fullmatch(r'(?:[Cc]ảnh\s*|[Cc]âu\s*|[Ii][Dd]\s*)?\[?(\d{1,3})\]?(?:\s*(?:[.):-]\s*)?\|\s*|\s*[.\):–-]\s+|\s*\]\s*|$)(.*)',v)
        if m:
            pending=int(m[1]);v=m[2].strip();v=re.sub(r'^(?:\d{1,3}\s*\|\s*)+','',v)
            if not v:continue
        if pending is not None:
            s=plain_answer(v)
            if s and not any(j==pending for j,_ in rows):rows.append((pending,s))
            pending=None
        elif v and not rows:preamble.append(v)
    title=re.sub(r'^(?:tiêu đề|tựa đề|nhan đề|tựa|title)\s*[:|–-]\s*','',preamble[0],flags=re.I) if preamble else ''
    if not rows and len(preamble)>=3:rows=list(enumerate(preamble[1:],1))
    return title,rows
def fix_voice(s):
    # Keep exactly what will be heard; never slice a sentence in the middle.
    s=clean_line(s,3000).replace(' | ',' ').strip()
    s=re.sub(r'^(?:Lời (?:đọc|bình|dẫn|kể)|Mở bài|Gợi ý|Đoạn kết|Nhận xét|Kết luận|Câu hỏi)\s*[:|]\s*','',s,flags=re.I)
    s=re.sub(r'[,;]\s*$', '.', s)
    if not s or len(s)>240 or not safe_text(s) or '|' in s:return ''
    if not s.endswith(('!','?','.','”')):s+='?' if re.match(r'^(?:Tại sao|Vì sao|Sao |Có ai|Liệu |Bạn có|Ai |Nếu là bạn|Theo bạn|Đố bạn)',s,re.I) else '.'
    return s
def violations(text,b,include_identity=False):
    raw=text.casefold();v=[];ident=identity(b)
    if not safe_text(text) or re.search(r'\b(?:cảnh số|dữ kiện|ghi chép|câu lệnh|tiêu đề|lời dẫn|bản nháp|kịch bản|đăng ký kênh|mày|tao|chúng ta hãy cùng|kêu gọi hành động)\b',raw):v.append('Chép nhãn hoặc lời ngoài nội dung')
    if re.search(r'\b(?:salmon|drizzle|garnish|seaweed|plate|platter|rice|frame|slides?|pictured|shot|unverified|SKIP)\b',text,re.I):v.append('Sót mô tả tiếng Anh')
    if b.get('method')=='ocean':
        evidence=b.get('context','').casefold()
        for pattern,source in [
            (r'\b(?:ngụy trang|nguỵ trang|ẩn mình để|hòa lẫn vào|trốn tránh kẻ thù)\b',r'camoufl|conceal|disguis|hiding'),
            (r'\b(?:giao tiếp|liên lạc|tìm bạn tình|thu hút bạn tình)\b',r'communicat|signal|attract|matin[g]'),
            (r'\b(?:săn mồi|dụ con mồi|thu hút con mồi|tìm mồi)\b',r'predator|prey|forag|hunt'),
            (r'\b(?:tự vệ|tự bảo vệ|xua đuổi)\b',r'defen|protect|deter'),
            (r'\b(?:nhịp tim|máu chảy|trái tim|tim đập)\b',r'heart|circulat|blood')]:
            if re.search(pattern,raw) and not re.search(source,evidence):v.append('Suy ra công dụng mà nguồn không nói tới')
        if re.search(r'\b(?:taonius borealis|tuyến tiêu hoá phát sáng|đang nháy mắt với|phụ lục cơ quan|định mệnh|mình đã phát hiện|mình vừa phát hiện|tôi đã phát hiện)\b',raw):v.append('Cần diễn đạt ngắn và đúng phạm vi quan sát')
        if ident and re.search(r'\b(?:lá gan|lá phổi|gan tiêu hóa|trái tim|cách nó nhìn|ảo giác|đổi màu để|nháy mắt liên tục|chớp chớp liên tục|lặn xuống đáy biển|dưới đáy biển Alaska|photophores?|blink|đèn pha)\b',raw):v.append('Kiểm tra cách gọi bộ phận và hành vi trong hình.')
        if ident and include_identity and ident not in raw:v.append('Thiếu tên loài '+ident)
        if ident=='bạch tuộc' and re.search(r'\b(?:thằn lằn|mực ống|con mực|đuôi|vây lưng|cá sấu|kỳ nhông|con cua|chân sau|chân trước)\b',raw):v.append('Sai loài hoặc bộ phận')
        if re.search(r'\b(?:ngủ trưa|đi ngủ|hoảng loạn|sợ hãi|mưu mẹo|đánh lừa|quyết tâm|giận dữ|tức giận|trốn chạy|kẻ săn mồi|phục kích|ăn thịt|thách thức|tấn công|tự vệ|mắc cỡ|đang săn|muốn trốn)\b',raw) and not re.search(r'\b(?:predator|attack|foraging|feeding|hunting)\b',b.get('context',''),re.I):v.append('Suy đoán động cơ')
        if edition(b) and re.search(r'(?<!không )(?<!chưa )(?:biến mất (?:hoàn toàn|không dấu vết|khỏi tầm mắt)|ẩn mình hoàn toàn|tan biến|tàng hình hoàn toàn|mất hút|biến mất hẳn|đổi màu|phun mực|chui vào hang|lòng đất)',raw):v.append('Không khớp đoạn kết của cảnh quay')
    if b.get('topic',{}).get('archive')=='CaminandesLlamigos':
        if re.search(r'\b(?:chó|sóc|con cáo|gấu|ngựa|cừu|con bò|chú thỏ|gà con|bông hoa|chết|tuyệt vọng|khóc|bị tàu đâm|tàu đâm|lời xin lỗi|cảm thấy|vẫy tay|gục ngã)\b',raw,re.I):v.append('Sai nhân vật hoặc bịa nội tâm')
    if b.get('method')=='commons':
        if re.search(r'\b(?:làm sạch vị giác|cách đây (?:hàng|vài|hai|ba|bốn|năm|một)|tươi ngon|ngon tuyệt vời|khiến món ăn trở nên|giống sanke|sang chảnh)\b',raw):v.append('Kiểm tra chi tiết ngoài nguồn.')
        if re.search(r'\b(?:phông nền|bối cảnh phía sau|nền mờ|mờ ảo|gợi ý một|tổng thể phong phú|của tầng lớp|thời kỳ|chōnin)\b',raw):v.append('Lời tả nền hoặc lịch sử xa hình')
    if b.get('kind')=='threads':
        if re.search(r'(?:nhiều người|cư dân mạng|ai cũng|phần lớn|bình luận|mọi người|mọi người) (?:đã |đều |lại |đang )?(?:nói|chê|cười|khẳng định|bảo|bình luận|gợi ý|tranh cãi|chỉ trích|đồng tình|cho rằng|bàn tán|tranh luận|chia sẻ|phản đối)|\b(?:chủ thớt đã|phía dưới bài|có người trả lời|một bạn trả lời|phản hồi bên dưới|dân tình)\b',raw):v.append('Không có phản hồi thật để dẫn')
    return list(dict.fromkeys(v))
def story_audit(s,b,shots):
    lines=s.get('beats',[]);ids=[v['id'] for v in lines];problems=[];notes=[]
    if not lines:return ['Không có câu nào'],[]
    from story_quality import issue_list
    problems+=issue_list(s,b)
    if b.get('kitchen'):
        from open_kitchen import assess as cooking_issues
        problems+=cooking_issues(s,b)
    if b.get('actionStudy'):
        from open_actions import assess as motion_issues
        problems+=motion_issues(s,b)
    if b.get('method')=='local':
        from chronology import issues as speech_issues
        problems+=speech_issues(s,b,shots)
    text=' '.join(z['text'] for z in lines)
    if b.get('kind')!='threads':
        if b.get('method')!='commons' and any(a>=z for a,z in zip(ids,ids[1:])):problems.append('Mạch cảnh bị đảo')
        if not set(ids)<={x['id'] for x in shots if x.get('usable')}:problems.append('Cảnh không nằm trong tư liệu đã xem')
    if s.get('decision')!='discussion':
        commentary=' '.join(z['text'] for z in lines if not z.get('quoted'))
        problems+=violations(commentary,b,True)+violations(s['title'],b)
    if b.get('kind')=='threads' and s.get('decision')=='opinion':
        from opinion import assess
        problems+=assess(s,b)
    repeated=set();seen=set()
    for v in lines:
        if len(v['text'])>250 and b.get('kind')!='threads':problems.append('Câu quá dài')
        words=fold(v['text']).split()
        for i in range(len(words)-7):
            ngram=' '.join(words[i:i+8])
            if ngram in seen:repeated.add(ngram)
            seen.add(ngram)
    if len(repeated)>=4 and s.get('decision')!='discussion':problems.append('Lặp nguyên cụm dài')
    corpus=compact([b.get('context',''),fact_block(b),b.get('topic',{}).get('title'),[z.get('heard','')+' '+z.get('seen','') for z in shots],[z[1] for z in (edition(b) or ('',[],[]))[1]]])
    from amounts import missing
    numbers=missing(text+' '+s['title'],corpus)
    if numbers and s.get('decision')!='discussion':problems.append('Kiểm tra con số chưa có trong dữ liệu chữ · '+', '.join(sorted(numbers))[:80])
    if b.get('method') in ('ocean','commons') and len(lines)>=3:
        if len(lines[0]['text'].split())>22:problems.append('Câu mở quá dài, hãy đặt một câu hỏi ngắn.')
        if len(lines)>4 and not any(t in text.casefold() for t in ('?', 'bạn','mình','tôi','thử','để ý')):problems.append('Đang liệt kê hình, cần một ý riêng để dẫn dắt.')
        if len(lines)>4 and len(text.split())<len(lines)*6:problems.append('Chưa kể đủ ý cho từng cảnh.')
    if len(text.split())<26 and s.get('decision')!='discussion':notes.append('Lời kể ngắn. Có thể thêm góc nhìn riêng ở phần sửa lời.')
    return list(dict.fromkeys(problems)),notes
def constraints(b,o,n):
    t=b.get('method')
    if t=='ocean':return 'Chọn một chi tiết khác thường mà đoàn thám hiểm có giải thích. Đố người xem thử đoán, dùng màu sắc hoặc hình dạng để chỉ vị trí, bật mí giải thích từ ghi chép của đoàn. Phân biệt điều chắc chắn và phỏng đoán. Không suy ra mục đích hoặc cảm xúc của con vật. Tránh lặp màu sắc, mô tả phông nền hoặc bịa kiến thức mới.'
    if t=='film':return 'Bình phim. Chọn một chi tiết được nhắc lại hoặc lựa chọn bất ngờ của nhân vật. Giữ đúng nhân vật và hành động. Giải thích xem cách kể này hay ở đâu, không giảng đạo lý.'
    if b['kind']=='comic':return 'Bình truyện. Giữ mạch tranh và cú gây cười đến cuối. Đừng chép lời thoại hay bịa nội tâm. Nhắc lại một manh mối từ đầu truyện khi bật mí.'
    if t=='commons':return 'Chọn một câu đố thật cụ thể mà người xem có thể đoán qua hình, bật mí từ ghi chép rồi chỉ cách nhận ra lần sau. Tránh tả bố cục, màu nền, động tác chụp, lịch sử, niên đại, tên nước ngoài. Không đoán nguyên liệu từ màu sắc, giá, nơi chụp, trải nghiệm hay mùi vị. Không kể các cảnh độc lập như cùng một sự kiện.'
    return 'Bám hành động người thật trong hình và lời thoại đã nghe, chọn đoạn thay đổi quan trọng, nêu ý nghĩa của một chi tiết. Không tự nhận là người trong cuộc. Không thêm tên, giá, thời lượng hoặc địa điểm nếu chưa rõ.'
def target_count(b,o,clips):
    sec=o['seconds']
    if b['method']=='commons' and b.get('assets') and all(x.get('duration') for x in b['assets']):
        sec=min(sec,max(12,sum(x['duration'] for x in b['assets'])*.9))
    if b['method']=='ocean':
        d=float(b['assets'][0].get('duration',90));sec=min(sec,max(13,d*.68))
    from rhythm import chosen
    spec=chosen(o) if b.get('kind')!='comic' else None
    pace=max(2.6,spec['pace']) if spec and spec.get('layout')!='cards' else 4.25
    if b.get('actionStudy'):return min(len(clips),max(5 if b.get('actionStudy')=='food' else 4,round(sec/3.3)),8)
    if b.get('kitchen'):return min(len(clips),max(5,round(sec/3.8)),10)
    return min(len(clips),max(3,round(sec/pace)),30)
def director_data(b,o,rows,n,reviewed):
    d={'chủ đề':plain(b['topic'].get('title'),100),'bối cảnh':context(b),'góc mong muốn':o.get('focus') or None}
    if b.get('references') and b['method']!='ocean':d['thông tin đọc thêm']=visible_facts(b)
    if b.get('kitchen'):
        from open_kitchen import note_for
        doc=note_for(b['assets'])
        if doc and not o.get('focus'):d['góc mong muốn']=doc['angle']
    if b.get('actionStudy'):
        from open_actions import note_for
        doc=note_for(b['assets'])
        if doc:
            if not o.get('focus'):d['góc mong muốn']=doc['angle']
            d['giới hạn lời kể']=doc['bounds']
    d['các mốc hình theo thứ tự']=[[x['id'],x['fact']] for x in rows]
    d['chọn tối đa']=n
    return {k:v for k,v in d.items() if v}
def link_frame_ids(rows,ordered,minimum):
    # Only the planner uses frame IDs. For free prose, choose a monotone alignment
    # with an explicit skip penalty and matches to the corresponding Vietnamese notes.
    if not rows or not ordered:return []
    rows=[(i,z) for i,z in rows if z and len(z.split())>=4]
    if not rows:return []
    def terms(s):return {t for t in fold(s).split() if len(t)>2 and t not in {'trong','cho','cung','tren','mot','qua','van','cua','vay','nhung','khong','nay','khi','roi','nhin','minh','chi','voi','cung','kia','khac','cung'}}
    m=len(rows);n=len(ordered)
    dp={(0,0):(0.,[])}
    for i in range(m+1):
        for j in range(n+1):
            if i==0 and j==0:continue
            opt=[]
            if i>0:
                a,p=dp[i-1,j];opt.append((a-1.12,p))
            if j>0:
                a,p=dp[i,j-1];opt.append((a-.34,p))
            if j>0 and i>0:
                a,p=dp[i-1,j-1];z=rows[i-1];e=ordered[j-1]
                w=terms(z[1]);q=terms(e['fact'])
                sim=min(3,len(w&q))*.93
                shift=abs((i-.5)/m-(j-.5)/n)
                score=.2+sim-1.2*shift+(.4 if z[0]==j else 0)+(.48 if (i,j) in ((1,1),(m,n)) else 0)
                opt.append((a+score,p+[dict(id=e['id'],text=z[1])]))
            dp[i,j]=max(opt,key=lambda z:z[0])
    beats=dp[m,n][1]
    if len(beats)<minimum:raise Problem('Bản kể thiếu mốc hình hợp lệ.')
    return beats
