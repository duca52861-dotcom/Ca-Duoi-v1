"""Evidence-led storytelling. Each source pointer resolves to an original passage, never a URL the model wrote."""
from __future__ import annotations
from core import *
from editorial import story_audit,fix_voice,violations,default_pick,identity
from mind import compact,safe_text
from ocean import description_facts
from amounts import missing,metric_claims
# Invented examples used only to teach style and the input/output format.
DEMO=[({'chủ thể':'sao biển','nguồn':{
'1':'We saw a sea star moving past a rock. The original camera recording lasted 36 minutes.',
'2':'Playback here was sped up. The animal moved very slowly.',
'3':'Its small tube feet can be seen against the rock.'},
'số câu':6},'''Sao biển đi nhanh thế sao?
1 | Nhìn con sao biển vừa vượt qua tảng đá kìa.
2 | Bạn có thấy nó đi nhanh một cách lạ thường không?
1 | Đoàn thám hiểm đã quay cảnh này suốt 36 phút.
2 | Còn đoạn mình đang xem đã được tua nhanh.
3 | Để ý những chiếc chân ống bé xíu sát mặt đá nhé.
2 | Tua về tốc độ thật thì nó nhích từng chút một thôi.'''),
({'chủ thể':'cua','nguồn':{
'1':'A crab on the sand was holding a white shell above its back.',
'2':'The animal lifted the shell and moved it as it walked.',
'3':'It is possible that the shell provides shelter. We could not confirm this.'},
'số câu':5},'''Vỏ sò tự đi được à?
1 | Bạn thử nhìn cái vỏ sò trắng trên cát xem.
2 | Nó vừa nhấc lên rồi đi luôn kìa.
1 | Hóa ra có một con cua đang giữ chiếc vỏ trên lưng.
3 | Có thể lớp vỏ ấy giúp nó trú ẩn, nhưng người quay cũng chưa chắc.
2 | Điều mình thấy rõ nhất là con cua đi đến đâu, chiếc vỏ theo đến đấy.''')]
def sources(b):
    if b.get('method')!='ocean' or not b.get('references') or not b.get('assets'):return []
    a=b['assets'][0];d=b['references'][0]
    if not (d.get('url')==a.get('url') and d.get('url','').startswith('https://oceanexplorer.noaa.gov/')):return []
    return description_facts(a.get('caption','')) or [plain(x,525) for x in d.get('facts',[])[:8] if 14<len(x)<526]
# Translation notes refer to facts, not a fixed voice-over. Check the edition
# and the underlying evidence on every use, including on a retry from cache.
def reading_notes(url,facts):
    text=' '.join(facts).casefold()
    prefix='https://oceanexplorer.noaa.gov/multimedia/'
    if url==prefix+'video-playlist-ex2107-bigfinsquid/' and all(q in text for q in ('adult bigfin squid','2,385 meters','widely distributed','roughly a dozen','confirmed worldwide')):
        return {
          'điểm gợi tò mò':'Chọn một nghịch lý. Phạm vi phân bố rộng, vì sao đoạn phim vẫn đáng chú ý? Chỉ giải thích bằng số lần được xác nhận, không đoán nguyên nhân khó gặp.',
          'ghi chú':[
             'Đoàn thám hiểm ghi hình một con mực vây to trưởng thành.',
             'Độ sâu tại lúc quay là 2385 mét.',
             'Loài mực này có mặt ở nhiều vùng biển sâu trên thế giới.',
             'Tại thời điểm bài viết, toàn thế giới mới xác nhận khoảng một chục lần quan sát được loài mực này.']}
    if url==prefix+'okeanos-explorations-express-ex2301-gallery-media-ex2301-dive07-bigjelly/' and all(q in text for q in ('nearly 30 centimeters','oral arms pointed upwards','white balls visible','may be brooded juveniles','not been confirmed')):
        return {
          'điểm gợi tò mò':'Mở bằng những chấm trắng dưới tán sứa, chỉ cách đoàn thám hiểm nhìn thấy rồi khép lại bằng ranh giới giữa quan sát và phỏng đoán.',
          'ghi chú':[
             'Đoàn thám hiểm bắt gặp hai con sứa đỏ, bề ngang mỗi con gần 30 cm.',
             'Các tay quanh miệng sứa hướng lên trên. Nhờ vậy máy quay thấy mặt dưới tán sứa.',
             'Ở mặt dưới tán sứa, người xem có thể thấy những đốm trắng tròn.',
             'Các nhà khoa học cho rằng đó có thể là sứa con. Họ vẫn chưa xác nhận giả thuyết này.']}
    from sea_notes import for_source
    checked=for_source(url,facts)
    if checked:
        return {'điểm gợi tò mò':checked.question+'?',
                'ghi chú':[t[0].upper()+t[1:]+'.' for t in checked.facts]}
    return {}
def terms(facts):
    doc=' '.join(facts)
    glossary=[]
    for pat,message in [
        (r'\bbigfin squid\b','Bigfin squid = mực vây to.'),
        (r'\boral arms\b','Oral arms là các tay quanh miệng. Phân biệt tay và miệng.'),
        (r'\bsubumbrella\b','Subumbrella là mặt dưới tán sứa.'),
        (r'\broughly a dozen\b','Roughly a dozen là khoảng một chục, không phải con số đếm chính xác.'),
        (r'\b(?:may|might|not been confirmed|possibly|not known)\b','Phải phân biệt phỏng đoán với sự thật quan sát được.'),
        (r'\bdepth record\b','Phân biệt độ sâu lúc quay và mức sâu nhất từng ghi nhận. Gắn kỷ lục với thời điểm bài viết.'),
        (r'\b(?:ctenophore|comb jell(?:y|ies))\b','Comb jelly là sứa lược.'),
        (r'\bglass squid\b','Glass squid là mực thủy tinh.'),
        (r'\bsea star\b','Sea star là sao biển.')]:
        if re.search(pat,doc,re.I):glossary.append(message)
    return glossary
def clean_fact(x):
    x=re.sub(r'\(\s*[\d,.]+(?:\s+(?:feet|ft|inches|miles|miles? deep))\s*\)',' ',x,flags=re.I)
    x=re.sub(r'\bwe\b','the research team',x,flags=re.I)
    x=re.sub(r'\bour\b',"the team's",x,flags=re.I)
    x=re.sub(r'\b(?:During Dive|Dive) \d+ of [^,]{0,125}(?:expedition,|,)', 'On this dive,',x,flags=re.I)
    return plain(re.sub(r'(?<=\d),(?=\d{3}\b)','',x),525)
HINTS=[
 (r'\b(?:chấm|đốm|quả cầu|hạt|điểm|viên)(?: nhỏ| tròn)? (?:màu )?trắng\b',r'white (?:balls?|dots?|spots?)'),
 (r'\b(?:sứa con|con non|con của|nuôi con)\b',r'\bjuveniles?\b'),
 (r'\b(?:chưa|vẫn chưa) (?:thể |được )?xác nhận\b',r'not (?:yet )?(?:been )?confirmed'),
 (r'\b(?:quanh miệng|hướng lên trên|dưới tán|dưới chiếc tán)\b',r'oral arms|view under the umbrella'),
 (r'\b(?:phân bố|ở nhiều vùng|rộng khắp|khắp các vùng|một chục|quan sát được|lần nhìn thấy)\b',r'widely distributed|sightings.+confirmed'),
 (r'\b(?:trưởng thành|cá thể lớn)\b',r'\badult\b'),
 (r'\b(?:kỷ lục)\b',r'depth record')]
def resolve_passages(text,facts,model_index):
    # A sentence can combine two passages. Correct an off-by-one response
    # when one and only one source states the measurement or observation.
    found=[]
    for quantity in sorted(metric_claims(text)):
        choices=[i+1 for i,f in enumerate(facts) if quantity in metric_claims(f)]
        if not choices:raise Problem('Sai số hoặc đơn vị đo. Kiểm tra lại đúng kích thước và độ sâu trong bài.')
        if len(choices)==1:found.append(choices[0])
    for vi,en in HINTS:
        if not re.search(vi,text,re.I):continue
        choices=[i+1 for i,f in enumerate(facts) if re.search(en,f,re.I)]
        if len(choices)==1:found.append(choices[0])
    return list(dict.fromkeys(found)) or [model_index]
def parse(raw,facts,rows,b,shots,final_script):
    lines=[s.strip(' #\t*“”"') for s in raw.strip().splitlines() if s.strip(' #\t*')]
    if not 5<=len(lines)<=13:raise Problem('Kể trong 4–12 câu có căn cứ, mỗi dòng một câu và đúng mã nguồn.')
    title=re.sub(r'^(?:tựa(?: đề)?|tiêu đề)\s*[:\-]\s*','',lines[0],flags=re.I)
    if not 4<len(title)<=50 or len(title.split())>11 or not safe_text(title) or violations(title,b):raise Problem('Tựa quá dài, có ý sai hoặc còn nhãn.')
    group=[];used=set()
    for line in lines[1:]:
        m=re.fullmatch(r'(?:[-*] *)?(?:\d{1,2}[.)] +)?\[?(\d{1,2})\]?\s*\|\s*(.+)',line)
        if not m or not 1<=int(m[1])<=len(facts):raise Problem('Thiếu số nguồn có thật trước dấu |. Số này chỉ tới câu gốc, không phải số thứ tự lời đọc.')
        ix=int(m[1]);t=fix_voice(m[2])
        if not t or not 4<=len(t.split())<=30 or re.search(r'\b(?:squid|bigfin|jellyfish|tiburonia|underwater|meters|tentacles|Magnapinna|oral arms|NOAA|Tiburon|là vì sao|theo như nguồn|dựa theo nguồn|nguồn số)\b',t,re.I):raise Problem('Dùng câu tiếng Việt trọn ý và gọn. Đừng đọc tên ngoại ngữ hoặc mã nguồn.')
        if not re.search('[à-ỹÀ-ỸđĐ]',t):raise Problem('Dùng tiếng Việt có dấu.')
        if re.search(r'\b(?:nhưng|để|của|và|gần|sau khi|bởi vì|không chỉ|một|những|với|hoặc|khoảng|như thể|đến mức)\W*$',t,re.I):raise Problem('Có câu chưa nói hết ý.')
        indexes=resolve_passages(t,facts,ix)
        if missing(t,' '.join(facts[k-1] for k in indexes)):raise Problem('Sai số, đơn vị hoặc mã tham chiếu. Giữ nguyên số đo theo đúng câu gốc hoặc bỏ số.')
        used.update(indexes);group.append((indexes,t))
    if len(used)<2:raise Problem('Cần ít nhất hai chi tiết ở hai chỗ khác nhau trong nguồn.')
    if len(group)>len(rows):raise Problem(f'Chỉ còn {len(rows)} cảnh rõ, viết tối đa từng ấy câu.')
    if group[-1][1].endswith('?'):raise Problem('Kết bằng một nhận xét giải đáp cho câu mở.')
    complete=' '.join(t for i,t in group)
    if len(complete.split())<39:raise Problem('Thiếu thông tin, dùng thêm một chi tiết cụ thể của đoàn thám hiểm.')
    if complete.count('?')>2:raise Problem('Không hỏi liên tục. Giữ một câu hỏi duy nhất rồi trả lời.')
    chosen=default_pick(rows,len(group));beats=[]
    for (indexes,t),row in zip(group,chosen):
        beats.append(dict(id=row['id'],text=t,passage=indexes[0],passages=indexes,supportText=' '.join(facts[k-1] for k in indexes)))
    result=final_script(beats,title,group[0][1],b,'documentary')
    result.update(evidence='passages',writing='Qwen viết theo từng đoạn nguồn và tự đọc lại bản dịch')
    errors,notes=story_audit(result,b,shots)
    if errors:raise Problem('. '.join(errors))
    return result
def link_passages(raw,size,maximum):
    # Only the reader may select these letters. Never assume line number == source number.
    candidate=plain(raw,520).strip(' .*'+chr(96))
    if not re.fullmatch(r'(?:OK[\s:.-]*)?[A-H](?:[,，\s]*[A-H])*',candidate):return []
    keys=[ord(k)-64 for k in re.findall(r'[A-H]',candidate.removeprefix('OK'))]
    return keys if len(keys)==size and max(keys,default=0)<=maximum and len(set(keys))>=2 else []
def original_draft(text,rows,b):
    lines=[re.sub(r'^(?:(?:tựa đề|tiêu đề|câu|dòng) *\d* *[:.-] *|\d{1,2} *[\|.)\-:] *)','',s.strip(' #\t*“”"'),flags=re.I) for s in text.splitlines() if s.strip(' #\t*')]
    if len(lines)<5 or len(lines)>min(len(rows)+1,13):raise Problem('Cần một tựa rồi từ 4 đến '+str(min(12,len(rows)))+' câu, mỗi câu một dòng.')
    if any('|' in s for s in lines):raise Problem('Chỉ in lời nói, không ghi mã.')
    # If the model makes its first line the hook and begins immediately with
    # an answer, that question belongs in the narration and must also be checked.
    if lines[0].endswith('?') and not any('?' in x or re.match(r'Đố bạn|Bạn thử|Thử nhìn|Để ý|Nhìn kìa',x,re.I) for x in lines[1:3]) and len(lines)<=min(len(rows),12):
        if len(lines[0].split())<=20:
            title=lines[0] if len(lines[0])<=50 and len(lines[0].split())<=11 else identity(b).capitalize()
            lines.insert(0,title)
    if len(lines[0])>50 or len(lines[0].split())>11 or violations(lines[0],b):raise Problem('Rút tựa còn tám tiếng Việt.')
    if any(re.search(r'\b(?:Tiburonia|Bigfin|Squid|jellyfish|T\. granrojo|Magnapinna|EX\d+|NOAA|chi [A-Z][a-z]{3,}|chuyến lặn \d+)\b',s,re.I) for s in lines):raise Problem('Chỉ dùng tên thông thường tiếng Việt. Bỏ tên Latin, tên chuyến đi và năm.')
    if not any('?' in ln or re.match(r'Đố bạn|Bạn thử|Thử nhìn|Để ý|Nhìn kìa',ln,re.I) for ln in lines[1:3]):raise Problem('Hai câu đầu của lời kể cần có một câu hỏi trực tiếp với người xem.')
    if len(lines[1].split())>21 or len(lines[-1].split())<5 or not lines[-1].endswith(('.','!','”')):raise Problem('Cần câu mở gọn và lời giải trọn ý ở cuối, có dấu chấm.')
    from story_quality import issue_list
    issues=issue_list(dict(title=lines[0],beats=[{'text':q} for q in lines[1:]]),b)
    if issues:raise Problem(' '.join(issues))
    return lines
STORY="""Kể một chuyện lạ từ ghi nhận của các nhà thám hiểm như trong ví dụ. Dùng tiếng Việt, xưng mình, nói với bạn. Mở bằng câu hỏi ngắn dẫn vào phát hiện, giải đáp từ đúng những gì ghi nhận được. Mỗi câu nối tiếp câu trước, có thêm ý mới. Người đi lặn là đoàn thám hiểm. Mình chỉ xem qua màn hình. Hãy gọi người ghi hình là đoàn thám hiểm. Bỏ các tên riêng, tên Latin, số hiệu chuyến đi và năm. Nếu có số đo, ghi bằng chữ số, không đổi đơn vị. Giữ lời phỏng đoán ở mức có thể. Không gọi tên tiếng Anh, không đọc lời chỉ dẫn. Viết một tựa ngắn rồi lời kể, mỗi câu trên một dòng. Không đánh số. Kết bằng một khám phá, không kết bằng câu hỏi."""
CHECK="""Đọc từng dòng lời kể, tìm câu trong tư liệu tiếng Anh làm căn cứ chính cho dòng đó. Mỗi dòng phải gắn với một chữ cái có thật. Có thể dùng một chữ nhiều lần. Với câu hỏi hoặc nhận xét, chọn câu liên quan nhất. Kiểm tra cả tựa, con vật, bộ phận, đơn vị, con số, sự kiện và mức chắc chắn. Nếu có thông tin bịa, tráo số liệu hoặc coi giả thuyết là thật, chỉ in SỬA và một câu ngắn giải thích lỗi bằng tiếng Việt. Nếu đúng, chỉ in các chữ cái tương ứng, cách nhau bằng khoảng trắng, đủ một chữ cho mỗi dòng lời kể, không tính tựa."""
def draft(job,b,o,out,shots,ask,final_script):
    rows=out['selected'];facts=sources(b);name=identity(b)
    if len(rows)<4 or len(facts)<2 or not name:return None
    guide=terms(facts)
    n=max(4,min(len(rows),7,round(o.get('seconds',36)/3.55),max(5,len(facts)+1)))
    base={'chủ thể':name,'nguồn':[clean_fact(x) for x in facts],'số câu':n}
    sheet=reading_notes(b['references'][0]['url'],facts)
    if sheet:
        base={'chủ thể':name,'nguồn':sheet['ghi chú'],'số câu':n}
        if not o.get('focus'):base['điểm gợi tò mò']=sheet['điểm gợi tò mò']
    elif guide:base['lưu ý khi dịch, không đọc ra']=guide
    if o.get('focus'):base['góc ưu tiên']=plain(o.get('focus'),220)
    demos=[];verdicts=[]
    for a,reply in DEMO:
        text=re.sub(r'(?m)^\d \| ','',reply)
        demos.append((compact({**a,'nguồn':list(a['nguồn'].values())}),text))
        verdicts.append((compact({'nguồn':{chr(64+int(k)):v for k,v in a['nguồn'].items()},'tựa':text.splitlines()[0],'lời kể':text.splitlines()[1:]}),' '.join(chr(64+int(s)) for s in re.findall(r'(?m)^(\d) \|',reply))))
    log={'source':b['references'][0]['url'],'passages':facts,'attempts':[],'accepted':False,'reviewer':'Qwen3.6-35B-A3B · lượt riêng, cùng mô hình'}
    if sheet:
        log['readingNotes']=sheet['ghi chú']
        log['noteOrigin']='Bản tóm lược tiếng Việt đã đối chiếu đúng bài gốc'
    for ix in range(3):
        step(56+ix*2,'Kể lại phát hiện của đoàn thám hiểm' if not ix else 'Viết lại sau khi đối chiếu nguồn gốc')
        rec={'attempt':ix+1};log['attempts'].append(rec)
        try:
            raw=ask(job,'documentary-'+str(ix+1),STORY,base,150+58*n,(.38,.31,.22)[ix],examples=demos)
            lines=original_draft(raw,rows,b)
            step(58+ix*2,'Đọc lại lời kể cùng tài liệu gốc trên Mac')
            review={'nguồn':{chr(65+j):clean_fact(x) for j,x in enumerate(facts)},'tựa':lines[0],'lời kể':lines[1:]}
            output=ask(job,'documentary-read-'+str(ix+1),CHECK,review,195,.1,examples=verdicts)
            rec['checked']=True;codes=link_passages(output,len(lines)-1,len(facts))
            if not codes:
                if re.search(r'^SỬA\b',output.strip(),re.I):raise Problem(plain(output,244))
                raise Problem('Lời bình chưa có đủ căn cứ riêng cho từng câu. Rút gọn, bám sát bản gốc.')
            marked='\n'.join([lines[0]]+[f'{ix} | {s}' for ix,s in zip(codes,lines[1:])])
            proposal=parse(marked,facts,rows,b,shots,final_script)
            if sheet:
                proposal.update(writing='Qwen viết từ ghi chú tiếng Việt và dò lại từng câu với bài gốc tiếng Anh')
                write(job/'reading.json',dict(notes=sheet['ghi chú'],subject=name,origin='editorial-notes',reference=log['source'],language='vi'))
            rec.update(accepted=True,readerAssignments=codes,assignments=[x['passages'] for x in proposal['beats']]);log['accepted']=True
            write(job/'passages.json',log)
            write(job/'editorial-check.json',dict(passed=True,origin='passages',model=proposal['model'],prior=log['attempts'][:-1]))
            return proposal
        except Problem as e:
            if re.search('bộ nhớ|chưa đủ|quá tải|phiên SSD|mô hình trên máy|dừng sớm',str(e),re.I):raise
            rec['reason']=plain(e,320);base['cần sửa']=rec['reason']
            write(job/'passages.json',log)
    return None

