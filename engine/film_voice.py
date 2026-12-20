"""Write and check two alternate openings and endings over a locked film timeline."""
from core import *
from mind import compact
from editorial import default_pick,fix_voice,story_audit,violations
from opinion import terms
from amounts import missing,normalize
def package(rows,focus=''):
    return {'đầu':[v['fact'] for v in rows[:2]],'điểm ngoặt':[v['fact'] for v in default_pick(rows[2:-2],min(3,len(rows)-4))],'kết':[v['fact'] for v in rows[-2:]],**({'góc kể':focus} if focus else {})}
DUO=[
({'đầu':['Mâm cơm của bà.','Hai cái bát đặt đối diện.'],'điểm ngoặt':['Bà ăn một mình. Cửa mở, con mèo bước vào.'],'kết':['Bà đặt bát xuống cạnh con mèo.','Bà và mèo ăn hai bên mâm.']},
'Nhìn hai cái bát này, bạn đoán bà đợi ai về ăn cơm?\nMình thích nhất là chuyện cả hai cái bát đều đã bày sẵn từ đầu. Chỉ có mình đoán sai vị khách.'),
({'đầu':['Hai chị em đứng trước vũng nước.','Cô chị cầm tấm ván.'],'điểm ngoặt':['Chị gái đặt ván bắc ngang vũng nước. Cả hai qua được.'],'kết':['Cô em quay đầu nhìn.','Một ông cụ bước lên tấm ván.']},
'Bạn đoán xem còn ai cần đến tấm ván của hai chị em này nữa?\nMình mà cắt ngay sau khi hai chị em qua được thì tiếc lắm. Đến khi ông cụ bước lên, mình mới thấy để lại tấm ván hay thế nào.')]
INST='Viết đúng hai dòng như hai ví dụ. Dòng một hỏi người xem đoán thử một chuyện liên quan đến vật hoặc người đang thấy ở đầu. Dòng hai, mình thích chi tiết nào nhất ở đoạn kết và nó gợi lại đầu phim như thế nào. Chỉ dùng sự việc thật có trong ghi chú của phim mới. Không đưa ra kết luận về mục đích, nhân quả hoặc tâm lý nhân vật. Nói tiếng Việt đơn giản như đang chỉ phim cho bạn mình, dưới 55 từ.'

COVER='Hãy viết một câu hỏi về một chi tiết cụ thể ban đầu và một câu bình của riêng mình về sự thay đổi của chính chi tiết đó đến cuối phim. Thoại nói tiếng Việt tự nhiên, làm như hai ví dụ. Chỉ dùng hình đã cho, không thêm sự việc. Không dùng chữ số, chấm than, lý do hay giải thích về nhân vật. Hai dòng, tổng dưới năm mươi từ.'
PAIRS=[({'hình đầu':'Hai cái bát đặt đối diện trên mâm cơm.','kết':'Bà và mèo ngồi hai bên mâm cơm.'},'Nhìn hai cái bát, bạn nghĩ bà đang đợi ai về ăn cơm?'),({'hình đầu':'Cậu bé mặc áo sọc ngồi cạnh cửa sổ đang mở.','kết':'Con chim đậu vào tay cậu bé.'},'Để ý ô cửa sổ đang mở nhé. Bạn đoán ai sắp ghé qua?')]
OPENING='Viết một câu hỏi rất ngắn để mở đầu một lời bình phim, như hai ví dụ. Chỉ được nhắc tới chi tiết thực sự thấy trong hình đầu. Dùng hình kết để nghĩ xem điều gì sẽ làm bạn chú ý khi xem lại. Đừng tiết lộ đoạn kết. Đừng thêm người, thời gian, đồ vật hoặc nguyên nhân. Chỉ một câu. Dưới mười sáu từ.'
NEED=re.compile(r'\b(?:không dám|nhìn chằm chằm|may mắn|xui xẻo|thua cuộc|chạy trốn|thất vọng|nhảy vào|lên xe cứu thương|không thể mở|không mở được|là lý do|vết thương lòng|bị thương nặng|bí mật|vì thế|do đó|chính vì|tuyệt vọng|kẻ thù|suýt chết|cuốn đi|tình yêu|hóa ra|hy sinh|như thể|lời chào mời|mất tích|chết đi|ngủ say|quyết định|quyết tâm|tức giận|nỗi sợ|chắc chắn|sợ hãi|lần đầu tiên|nhiều năm sau|năm sau|trả thù|bị giết|ngu ngốc|bị bắt|âm mưu)\b',re.I)
def supported(line,corpus):
    original=corpus.casefold()
    return not any(m[0].casefold() not in original for m in NEED.finditer(line)) and not missing(line,corpus)
def keyset(text):
    return (terms(text)|{t for t in re.findall(r'\w+',text.casefold()) if t in {'áo','bé','mẹ','xe','bố','cá','bà','ăn','đá','bé','đỏ','màu','em','ly','lá','đi','tay','tô','ô'}})-set('cảnh hình nhất thích khỏi nhất phim đoạn lúc đầu cuối mình muốn thấy cách ban đang thích trông hiểu nhìn xem mới gì hơn chuyện'.split())
def score(line,facts,role,b):
    if not line or violations(line,b) or not supported(line,' '.join(facts)):return -1
    if not 5<=len(line.split())<=(22 if role=='open' else 39):return -1
    if role=='open' and ('?' not in line or line.count('?')>1 or re.search(r'\b(?:khiến bạn (?:cảm thấy|nghĩ)|bạn có thấy lạ không|cảm thấy thế nào|bạn cảm thấy gì|bạn nghĩ gì về)\b',line,re.I)):return -1
    if role=='take' and not re.search(r'\b(?:mình|tôi|với tớ)\b',line,re.I):return -1
    if role=='take' and ('?' in line or not line.endswith(('.','!'))):return -1
    line=normalize(line)
    w=keyset(line);intro=keyset(' '.join(facts[:2]));end=keyset(' '.join(facts[-min(len(facts)-1,4):]));all_terms=keyset(' '.join(facts))
    matches=w&all_terms
    if len(matches)<2 or (role=='open' and len(w&keyset(facts[0]))<2) or (role=='take' and len(w&end)<2):return -1
    if re.search(r'\b(?:hay ở chỗ này|càng xem càng hay|đáng suy ngẫm|thông điệp sâu sắc|thật ngầu|điều kỳ diệu|thú vị lắm|đầy bất ngờ|thú vị chưa|đầy ý nghĩa|mình thích nhất là cách phim kể)\b',line,re.I):return -1
    score=len(matches)*.25+min(1.2,len(matches)/max(1,len(w)))
    if role=='take':
        score+=float(bool(w&intro))*2+1.3*bool(re.search(r'\b(?:ban đầu|xem lại|đầu phim|từ đầu|lúc đầu|ban nãy|hóa ra|thế mà|vậy mà|lúc nãy)\b',line,re.I))
    if role=='open':score+=int(len(line.split())<=16)
    return round(score,2)
def apply(job,b,o,script,outline,shots,ask):
    rows=outline.get('selected',[])
    if len(rows)<5 or len(script['beats'])<5 or (not o.get('focus') and o.get('guides',True) and outline.get('source')=='fieldnotes'):return script
    if b.get('method') not in ('film','comic','local'):return script
    # For unseen editions a Vietnamese reading is taken from the first draft.
    # It is never represented as a human observation of the film.
    noted=outline.get('source')=='fieldnotes'
    f={x['id']:x['fact'] for x in rows}
    rows=[dict(fact=f[x['id']] if noted else x['text'],id=x['id'],weight=next((y.get('weight',1) for y in rows if y['id']==x['id']),1)) for x in script['beats']]
    facts=[v['fact'] for v in rows]
    report={'basis':'matched-edition' if noted else 'first-draft','trial':[],'accepted':{}}
    candidates={'open':[],'take':[]}
    for i in range(2):
        step(61+i,'So cảnh mở với đoạn sau để viết lời bình' if not i else 'Đọc lại lời kết và đối chiếu với cảnh đầu')
        if i==0:
            data={'ban đầu':' '.join(facts[:2]),'về sau':' '.join(q['fact'] for q in default_pick(rows[2:],min(len(rows)-2,4)))}
            if o.get('focus'):data['góc kể']=o['focus']
            examples=[(compact({'ban đầu':' '.join(a['đầu']),'về sau':' '.join(a['điểm ngoặt']+a['kết'])}),v) for a,v in DUO]
            params=('commentary-open',COVER,data,196,.38,'')
        else:
            data=package(rows,o.get('focus',''))
            examples=[(compact(a),v) for a,v in DUO]
            params=('commentary-callback',INST,data,209,.29,'Bạn đoán ')
        try:
            raw=ask(job,*params,examples=examples)
        except (OSError,Problem,ValueError,sp.TimeoutExpired) as e:
            report['trial'].append(dict(name=params[0],error=plain(e,120)))
            if 'bộ nhớ' in str(e) or 'quá tải' in str(e):break
            continue
        lines=[fix_voice(t) for t in raw.splitlines() if t.strip()]
        if len(lines)!=2:continue
        for kind,s in zip(candidates,lines):
            value=score(s,facts,kind,b)
            report['trial'].append(dict(name=params[0],kind=kind,line=s,score=value))
            if value>0:candidates[kind].append((value,normalize(s),params[0]))
    if not candidates['open']:
        try:
            q={'hình đầu':facts[0],'kết':facts[-1]}
            if o.get('focus'):q['góc kể']=o['focus']
            raw=ask(job,'single-opening',OPENING,q,102,.39,examples=[(compact(a),z) for a,z in PAIRS])
            line=fix_voice(raw) if len(raw.splitlines())==1 else ''
            value=score(line,facts,'open',b)
            report['trial'].append(dict(name='single-opening',kind='open',line=line,score=value))
            if value>0:candidates['open'].append((value,normalize(line),'single-opening'))
        except (OSError,Problem,ValueError,sp.TimeoutExpired) as e:report['trial'].append(dict(name='single-opening',error=plain(e,120)))
    copy={**script,'beats':[dict(x) for x in script['beats']]}
    for role,ix in [('open',0),('take',-1)]:
        opts=sorted(candidates[role],reverse=True)
        if not opts:continue
        for value,line,where in opts:
            orig=copy['beats'][ix]['text']
            copy['beats'][ix]['text']=line
            if story_audit(copy,b,shots)[0]:
                copy['beats'][ix]['text']=orig;continue
            report['accepted'][role]=dict(origin=where,score=value,before=orig,after=line)
            copy['beats'][ix]['origin']='commentary'
            break
    if report['accepted']:
        copy['writing']='Qwen viết lời theo cảnh rồi đối chiếu đầu và cuối'
        copy['angle']=o.get('focus') or copy['beats'][0]['text']
    if noted:
        # Never let the model fill a gap with a new, unsupported plot event.
        for z in copy['beats']:
            if not supported(z['text'],' '.join(facts)):
                report.setdefault('unverified',[]).append(z['id'])
    write(job/'film-review.json',report)
    return copy
