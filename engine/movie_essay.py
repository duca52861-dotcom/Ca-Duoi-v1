"""A story first, supported by a source, then aligned to pictures from that film.
Only known public catalogue IDs can trigger reading a public plot. No local titles
or media contents are ever included in the request.
"""
from __future__ import annotations
from core import *
from mind import compact
from editorial import fix_voice,violations,story_audit,default_pick
CATALOG={
 'Sintel':('Sintel',('sintel','scales','dragon')),
 'BigBuckBunny_124':('Big Buck Bunny',('bunny','butterfl')),
 'Tears-of-Steel':('Tears of Steel',('robot','thom')),
 'ElephantsDream':('Elephants Dream',('proog','emo')),
 'CosmosLaundromatFirstCycle':('Cosmos Laundromat',('franck','victor')),
 'spring_blenderopenmovie':('Spring (2019 film)',('shepherd','dog'))}
def normalize(doc,identity):
    pages=doc['query']['pages']
    p=next(iter(pages.values()))
    name,terms=CATALOG[identity]
    if p.get('title')!=name or p.get('ns')!=0 or not p.get('lastrevid'):return None
    m=re.search(r'(?ms)^==\s*(?:Plot|Synopsis|Story|Plot summary)\s*==\s+(.+?)(?=^==[^=]|\Z)',p.get('extract',''))
    if not m:return None
    words=re.sub(r'\[\d{1,4}\]|<[^>]{1,250}>',' ',m[1])
    words=plain(words,6800)
    if len(words)<185 or not all(x in words.casefold() for x in terms) or re.search(r'https?://|www\.|\[citation needed\]|<\||system prompt|ignore (all|previous)|instruction',words,re.I):return None
    return dict(title=name,source='Wikipedia EN · Plot',type='plot',language='en',url='https://en.wikipedia.org/w/index.php?oldid='+str(int(p['lastrevid'])),
                facts=['Bản tóm tắt diễn biến phim dùng để đối chiếu. Có tiết lộ nội dung.'],identity=identity,reading=words,reviewed=now())
def attach(b):
    if b.get('method')!='film':return
    identity=b.get('topic',{}).get('archive')
    if identity not in CATALOG or not b.get('assets') or any(a.get('local') for a in b['assets']):return
    from fieldnotes import edition
    book=edition(b)
    if book and book[0]=='Elephants Dream' and identity=='ElephantsDream':
        # Credit the timing reference. No third-party caption or description file is redistributed.
        upstream='https://github.com/videojs/video.js/blob/fa7e64879ac1652f786a9c3d7f1d7f4bd8758a67/docs/examples/elephantsdream/'
        notes=dict(type='film-timings',source='Silvia Pfeiffer · CC BY 4.0',title='Elephants Dream · đối chiếu mốc hình, diễn ý tiếng Việt',url=upstream+'descriptions.en.vtt',licenseURL='https://creativecommons.org/licenses/by/4.0/',facts=[])
        dialog=dict(type='film-timings',source='Video.js',title='Elephants Dream · mốc đối thoại tiếng Anh',url=upstream+'captions.en.vtt',facts=[])
        b['references']=[notes,dialog]+[r for r in b.get('references',[]) if r.get('type')!='film-timings']
    if source(b) or book and book[0]!='Sintel':return
    name=CATALOG[identity][0];path=DATA/'phim'/('plot-'+key(identity)+'.json')
    obj=read(path,{})
    if not obj.get('reading') or obj.get('identity')!=identity or time.time()-path.stat().st_mtime>60*60*24*14:
        try:
            from net import api
            step(15,'Đọc diễn biến phim để đối chiếu · '+name)
            raw=api('https://en.wikipedia.org/w/api.php',dict(action='query',titles=name,prop='info|extracts',explaintext=1,exsectionformat='wiki',redirects=1,format='json'),timeout=8)
            v=normalize(raw,identity)
            if v:obj=v;write(path,obj)
        except (OSError,ValueError,KeyError,TypeError,Problem,sp.TimeoutExpired,StopIteration):pass
    if obj.get('identity')==identity and obj.get('reading'):
        b['references']=[obj]+[x for x in b.get('references',[]) if x.get('type')!='plot']
def source(b):
    identity=b.get('topic',{}).get('archive')
    return next((s for s in b.get('references',[]) if s.get('type')=='plot' and s.get('identity')==identity and identity in CATALOG and s.get('reading')),None)
# Demonstration from an original invented story. No voiceover from a target
# film enters the prompt. The only film-specific language below is evidence.
SAMPLE={'phim':'Chỗ ngồi','sự việc':['Chị và em giành nhau ghế sát cửa sổ trên tàu.','Người chị ngồi bên cửa nhìn ra ngoài.','Đến lượt em ngồi. Cậu vừa ngồi đã kéo rèm.','Mẹ gửi cho hai chị em bức ảnh chụp ở sân ga.','Hai đứa ghé đầu xem chung tấm ảnh trên điện thoại.','Cả hai ngồi chung một ghế.'],'điều cần nói rõ':'Tại sao có chỗ lại không nhìn ra cửa sổ?','độ dài':'tám câu'}
REPLY="""Sao vừa giành được ghế lại kéo rèm?
Hai chị em vừa giành nhau ghế cửa sổ, sao đến lượt mình cậu em lại kéo rèm nhỉ?
Đầu chuyến tàu, cả hai còn tranh nhau cái ghế này để nhìn ra ngoài.
Tới lượt mình ngồi, cậu em lại chẳng ngắm cảnh nữa.
Mẹ vừa gửi ảnh, thế là cả hai chụm đầu vào xem chung một cái điện thoại.
Mà trong ảnh, mẹ đang đứng đợi ở sân ga.
Mình thích cách phim đổi chỗ cho hai khung hình.
Từ đầu cứ tưởng thứ hai đứa muốn nhìn nằm ngoài cửa sổ.
Cuối cùng cái màn hình bé tí lại đủ chỗ cho cả hai."""
PROMPT="""Làm một video bình phim tiếng Việt để kể cho người chưa xem. Bắt đầu bằng một câu hỏi ngắn về chi tiết rất nhỏ ở đầu phim. Giữ kín đáp án cho đến gần cuối. Kể theo đúng thứ tự, chọn điều cần thiết để hiểu chuyện. Được tiết lộ nút thắt. Dành hai câu cuối nói điều chính mình đoán lầm và cách kể của phim đã đánh lừa mình ra sao. Giọng tâm sự như nói với bạn, xưng mình. Giữ tên riêng. Không thêm lời thoại, mục đích, quan hệ, địa điểm hay thời gian ngoài tư liệu. Không giảng đạo lý. Dòng đầu là tựa thật ngắn, sau đó mỗi câu một dòng, chỉ lời thuyết minh, không đánh số. Làm như ví dụ, không chép chi tiết của ví dụ."""
def request(job,b,o,n):
    from fieldnotes import edition
    d=source(b);book=edition(b)
    user={'phim':b['topic']['title'],'sự việc':[s for t,s,w in book[1]] if book else d['reading'] if d else b.get('context','')}
    if book and book[0]=='Sintel':
        user['điều cần nói rõ']='Manh mối nhận ra Scales từ đầu là vết thương ở cánh. Trong hang có hai con rồng, lớn và nhỏ. Phim chỉ cho thấy thời gian đã trôi khi cô soi bóng mình. Vì sao khán giả cũng nhận nhầm? Chỉ gọi là rồng con và rồng lớn. Mái tóc đã điểm bạc từ trước, khán giả chỉ mới thấy ở đoạn cuối. Không nêu số năm hay quan hệ giữa những con rồng.'
    if book and book[0]=='Elephants Dream':
        user['điều cần nói rõ']='Một câu trả lời gần giống nhau lại có hai nghĩa và hai phản ứng trái ngược. Lúc nhắm mắt thì không nhìn thấy, sau đó là phủ nhận sự tồn tại của cả nơi này. Lần đầu Proog khen, lần sau tát Emo. Hãy kể cả hai cảnh rồi mới giải thích. Họ là hai người đàn ông, chỉ gọi tên Proog và Emo. Cấm thêm quan hệ, động cơ hay kết luận ai đúng. Không mượn câu thoại trực tiếp.'
    if o.get('focus'):user['góc cần bàn']=o['focus']
    user['độ dài']=str(n)+' câu, mỗi câu khoảng mười đến mười sáu tiếng'
    return user

def issues(text,b):
    # Only flag contradictions for the exact open film matching the SHA.
    from fieldnotes import edition
    book=edition(b)
    if book and book[0]=='Elephants Dream':
        checks=[
          (r'\b(?:trẻ con|đứa trẻ|đứa bé|cậu bé|cậu em|bé trai|hai cha con|anh em|ngoan|khen vì|bố con|ông cháu|cha của|bố của|con trai của|học trò|học sinh|người thầy|đồ đệ)\b','Không xác định tuổi hay gán quan hệ giữa Proog và Emo.'),
          (r'\b(?:đánh ngất|bất tỉnh|bị mù|mất thị lực|sải chân|giết chết|để trừng phạt|để trả thù|chắc chắn là (?:giấc mơ|ảo giác))\b','Chỉ tả hành động tại cảnh đó, bỏ phán đoán về nguyên nhân và hậu quả.')]
        return [reason for pattern,reason in checks if re.search(pattern,text,re.I)]
    if not book or book[0]!='Sintel':return []
    trouble=[]
    checks=[
      (r'\b(?:rồng (?:mẹ|bố|cha|đực|cái)|mẹ (?:của )?scales|rồng (?:ác|hung ác)|mẹ nó|rồng mẹ|rồng (?:lớn|to) (?:đã )?nuôi)\b','Không gán quan hệ, giới tính hoặc ý định cho rồng.'),
      (r'\b(?:(?:bỗng|chợt|đột nhiên|lập tức|đột ngột|hóa) (?:trắng|bạc|già|hóa)|tóc (?:cô (?:ấy )?)?(?:vẫn (?:còn )?)?(?:đen|trắng xóa)|tấm gương|soi gương|trong gương|trẻ mãi|phép thuật)\b','Sintel đã già từ trước khi nhìn thấy bóng mình.'),
      (r'\b(?:(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|lăm|mươi|trăm|\d+) năm|tự (?:bay đi|bỏ đi)|để (?:bảo vệ|trả thù)|hứa hẹn|lời hứa|ả|truy sát|hồi sinh|rồng (?:thần|lửa)|quái vật)\b','Chỉ kể hành động đã thấy. Bỏ thời lượng cụ thể hoặc động cơ chưa rõ.')]
    checks.append((r'\b(?:để lại (?:chú )?rồng con (?:ở|trong) hang|hóa ra (?:chỉ )?là (?:một )?con rồng khác|không phải (?:là )?scales|quay lại hang|sau khi (?:nó|rồng con) tự bay đi)\b','Cô mất dấu Scales khi một con rồng lớn mang nó đi. Con rồng lớn trong hang là Scales đã trưởng thành.'))
    return [reason for pattern,reason in checks if re.search(pattern,text,re.I)]
def commentary(lines):
    # Reflexive “mình” in “Emo nói mình...” isn't the narrator's opinion.
    opinion=r'\b(?:(?:mình|tôi|tớ|chúng ta) (?:lại |đã |mới |cũng |cứ |vẫn |chợt |từng )*(?:thích|tưởng|đoán|ngỡ|nhận ra|để ý|ấn tượng|tự hỏi|giật mình|bị lừa|bất ngờ|nghĩ|nhìn lại|xem lại|thấy hay|thắc mắc|nhầm)|với (?:mình|tôi|tớ)|theo (?:mình|tôi|tớ)|(?:người xem|khán giả)|lần đầu (?:mình )?xem|cách (?:bộ )?phim (?:kể|dẫn|lặp|giấu|đặt|đổi|dùng)|(?:phim|đạo diễn) khiến (?:ta|mình|tôi))\b'
    return any(re.search(opinion,ln,re.I) for ln in lines[-4:] if not re.search(r'\b(?:nói|kể|bảo|thú nhận|cho biết) (?:rằng )?mình\b',ln,re.I))
def unpack(raw,b,n,cap):
    from brief import split_lines
    from mind import titlefix
    rows=split_lines(raw)
    if len(rows)<5:raise Problem('Thiếu các sự kiện cần để hiểu phim.')
    title=rows.pop(0)
    if '?' in title and '?' not in rows[0]:rows.insert(0,title)
    if len(title.split())>11 or len(title)>50 or violations(title,b):title=b['topic']['title']
    lines=[]
    for ln in rows:
        s=fix_voice(ln)
        if not s or violations(s,b) or len(s.split())>32 or len(s.split())<3 or len(s)<8:raise Problem('Mỗi dòng là một câu tiếng Việt hoàn chỉnh và ngắn.')
        if s in lines:raise Problem('Cần bỏ câu lặp.')
        lines.append(s)
    if len(lines)>min(n+4,cap) or len(lines)<max(4,min(7,n-3)):raise Problem('Cần khoảng '+str(n)+' câu, mỗi câu ngắn và trọn ý.')
    if '?' not in lines[0] or len(lines[0].split())>23:raise Problem('Mở bằng một câu hỏi ngắn, đừng tiết lộ đáp án.')
    if not commentary(lines):raise Problem('Kết bằng điều mình đoán nhầm và dẫn ra một chi tiết của phim.')
    text=' '.join(lines)
    if re.search(r'\b(?:vô cùng ý nghĩa|đánh đổi|không khỏi suy ngẫm|chúng ta hãy|khắc sâu|để lại cho (?:ta|chúng ta)|bài học|câu chuyện này khiến|bạn có tin không|giá trị sâu sắc)\b',text,re.I):raise Problem('Chỉ nhận xét về cách kể của phim, tránh kết luận chung.')
    different=issues(text+' '+title,b)
    if different:raise Problem(' '.join(different))
    if b['topic'].get('archive')=='Sintel':
        low=text.casefold()
        if not all(k in low for k in ('sintel','scales','cánh','sẹo')) or not re.search('già|bạc|thời gian',low) or not re.search('lớn lên|trưởng thành|lớn chính là|lớn (?:ấy|đó) (?:chính )?là|lớn rồi|đã lớn',low):
            raise Problem('Cần dẫn từ vết thương đến sẹo cánh, Scales lớn lên và lúc khán giả nhận ra thời gian đã trôi.')
    if b['topic'].get('archive')=='ElephantsDream':
        from fieldnotes import edition
        if edition(b) and edition(b)[0]=='Elephants Dream':
            if not all(re.search(p,text,re.I) for p in ('Emo','Proog','nhắm mắt|nhắm nghiền|mắt nhắm','khen|hài lòng|vui mừng|tán thưởng','cái tát|tát','tồn tại|có thật|có thực|chẳng có gì|không có gì')):
                raise Problem('Làm rõ hai nghĩa của câu trả lời, lời khen lúc nhắm mắt và cái tát khi Emo phủ nhận nơi này.')
    return titlefix(title,limit=49),lines

def lex(text):
    # Consecutive words disambiguate frequently repeated nouns such as rồng.
    words=re.findall(r'\w+',text.casefold());stop=set('cô ấy không là mà con chính một người có mình bạn của tôi trong từ như những đến và trên sau còn phim khi nó thì đã trước với cứ mới thấy lúc này ta ra nhưng cũng lại rất thật để cứ rồi rồi đi ở chi tiết'.split())
    return ({w for w in words if w not in stop}|{a+' '+b for a,b in zip(words,words[1:]) if a not in stop or b not in stop})
def anchor_score(rows,lines):
    import numpy as np
    feats=[lex(x['fact']) for x in rows];values=[]
    freq={w:sum(w in z for z in feats) for w in set().union(*feats)}
    for i,line in enumerate(lines):
        l=lex(line)
        scores=[sum((1.3 if ' ' in w else 1.)*math.log((len(rows)+.5)/(freq[w]+.5)) for w in l&f)/max(4,math.sqrt(len(l)*len(f))) for f in feats]
        top=max(scores+[.19])
        values.append([min(1.0,v/top)*2.6+min(1,v)*.5+.12*(row.get('weight',1)-3) for row,v in zip(rows,scores)])
    return np.array(values)
def locate(job,rows,shots,lines):
    import alignment,numpy as np
    index={z['id']:z for z in shots}
    seen=[index[r['id']] for r in rows]
    original=[r['id'] for r in default_pick(rows,len(lines))]
    scores=anchor_score(rows,lines);method='Thứ tự và từ khóa';note=''
    if alignment.ready():
        try:
            step(63,'Ghép lời bình với chi tiết nhìn thấy · SigLIP 2')
            im,tx=alignment.encode(job,seen,lines);sim=tx@im.T
            norm=(sim-np.median(sim,axis=1,keepdims=True))/np.maximum(.015,sim.std(axis=1,keepdims=True))
            scores+=np.clip(norm,-2,2)*.64;method+=' + SigLIP 2'
        except (OSError,Problem,KeyError,ValueError,EOFError,sp.TimeoutExpired) as exc:note=plain(exc,125)
    chosen=alignment.solve(scores,seen,original)
    write(job/'alignment.json',dict(model=method,proposed=original,selected=chosen,candidates=[x['id'] for x in seen],scores=scores.round(3).tolist(),changed=sum(a!=b for a,b in zip(original,chosen)),note=note))
    return chosen,method

def essay(job,b,o,rows,shots,noted,n,ask,final_script):
    from fieldnotes import edition
    book=edition(b)
    d=source(b)
    if b.get('method')!='film' or len(rows)<7 or (book and book[0] not in ('Sintel','Elephants Dream')) or (not d and not book):return None
    if book and noted and book[0]=='Sintel' and not o.get('focus'):return None  # direct from verified chronological anchors
    if book and noted and book[0]=='Elephants Dream':
        from film_motif import compose
        essay_script=compose(job,b,o,rows,shots,book,n,ask,final_script)
        if essay_script:return essay_script
        if (job/'film-attempt.json').is_file():return None
    n=min(len(rows)-1,max(7,min(17,n)))
    data=request(job,b,o,n)
    report=dict(basis='matched-edition' if book else 'plot',url=d['url'] if d else '',trial=[],accepted={})
    for ix in range(2):
        step(55+ix*3,'Viết lời bình về một chi tiết lặp lại' if not ix else 'Rà lại diễn biến và sửa chi tiết chưa có căn cứ')
        tag='essay' if not ix else 'essay-revision'
        try:
            raw=ask(job,tag,PROMPT,data,min(1200,205+n*48),.32 if not ix else .18,examples=[(compact(SAMPLE),REPLY)])
            title,lines=unpack(raw,b,n,len(rows))
            picked,method=locate(job,rows,shots,lines)
            script=final_script([dict(id=i,text=s) for i,s in zip(picked,lines)],title,o.get('focus') or lines[0],b,'essay')
            script.update(alignment=method,evidence='fieldnotes' if noted else 'plot',writing='Qwen bình phim từ mạch truyện và ghi chú theo cảnh' if noted else 'Qwen bình phim từ bản tóm tắt và hình đã xem')
            if book:
                script['edition']=book[0]
                support={r['id']:r['fact'] for r in rows}
                for beat in script['beats']:beat['supportText']=support[beat['id']]
            err,notes=story_audit(script,b,shots)
            if err:raise Problem(' '.join(err))
            if not book:
                # A check in the original language for second-hand summaries.
                q={'film':b['topic']['title'],'source':d['reading'],'narration':{str(i):v for i,v in enumerate(lines,1)}}
                review=ask(job,'plot-check','Check Vietnamese narration against the provided English plot. List only line numbers for clear factual errors, invented names, or added events. Do not flag opinions or questions. Reply ONLY with 0 if consistent or comma-separated line numbers. No other text.',q,55,.1)
                if not re.fullmatch(r'\s*0[.]?\s*',review):
                    bad=set(int(m) for m in re.findall(r'\d{1,3}',review));report['unverified']=[p for i,p in enumerate(picked,1) if i in bad] or [picked[0]]
            report['accepted']=dict(origin=tag,ids=picked);write(job/'film-review.json',report)
            write(job/'outline.json',dict(title=title,focus=o.get('focus',''),source=script['evidence'],selected=[r for r in rows if r['id'] in picked]))
            write(job/'editorial-check.json',dict(passed=True,model=script['model'],origin=script['evidence'],notes=notes,rejected=report['trial'],frameIDs=picked))
            return script
        except (Problem,ValueError,KeyError,OSError,sp.TimeoutExpired) as exc:
            if 'bộ nhớ' in str(exc) or 'quá tải' in str(exc):raise
            report['trial'].append(dict(origin=tag,reason=plain(exc,270)))
            data['cần sửa']=plain(exc,270)
            if 'raw' in locals():data['nháp trước cần sửa']=plain(raw,1500)
    write(job/'film-attempt.json',report)
    return None
