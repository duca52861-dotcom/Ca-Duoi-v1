"""Make a chronological cut from selected visual observations and nearby speech."""
from __future__ import annotations
from core import *
from editorial import story_audit,fix_voice,violations,default_pick
from mind import compact,safe_text
from amounts import missing
from story_quality import local_issues
# An independent vignette, so the example does not contain any real user footage or dialogue.
SAMPLE={'chủ đề':'Làm bánh','mốc hình':{
'2':'Baking pan with round brown cakes.',
'4':'A spoon presses the middle of a warm cookie.',
'6':'Glass window on a building.',
'9':'An adult places the cookies on a white plate.',
'11':'An adult pours dark melted chocolate into the round opening.',
'13':'A green cup next to the plate.',
'15':'Two hands split a cookie in half. Dark filling in the middle.'}}
ANSWER="""Sao phải ấn lõm chiếc bánh?
2 | Mẻ bánh vừa ra lò tròn vo thế này, sao lại phải ấn lõm xuống nhỉ?
4 | Để ý cái thìa kìa, người làm chỉ ấn đúng vào giữa.
9 | Xếp lên đĩa rồi mình vẫn thấy từng chỗ lõm rất rõ.
11 | À, đến lúc rót sô cô la vào thì mình mới hiểu.
15 | Bẻ đôi ra xem, phần nhân nằm gọn ngay chỗ chiếc thìa vừa ấn."""
CHECK="""Bạn rà lời bình trên video gốc để chặn thông tin không có căn cứ. Mỗi dòng gồm mã hình, mô tả tự động, dấu hiệu đối chiếu từ hình và tiếng, rồi lời bình mới cần kiểm tra. Chỉ phê bình sai sót trong cột cuối cùng. Bỏ qua câu hỏi, nhận xét cá nhân hợp lý và việc có thể diễn ra trong những hình kế bên. Chỉ nêu vấn đề thật rõ như đổi chủ thể, giá tiền chưa chắc chắn, bịa ai làm gì, biến lời nghe sai thành cáo buộc, tự nhận nếm món hoặc bịa tác dụng, lặp hàng loạt chữ của bản gốc. Nếu đạt chỉ in OK. Nếu sai chỉ in SỬA rồi một câu ngắn nêu mã và lỗi quan trọng nhất. Không mô tả quy trình."""
REVIEW_EXAMPLES=[
    (compact({'tựa':'Tại sao lại quay về?','soát từng mốc':[{'mã':4,'căn cứ từ máy quay và lời gốc':'đi xe đạp · lời gốc quên mất túi đồ, quay lại thôi','lời bình cần kiểm tra':'Bạn ấy quay lại vì để quên túi đồ.'}]}),'OK'),
    (compact({'tựa':'Cú ném bóng','soát từng mốc':[{'mã':8,'căn cứ từ máy quay và lời gốc':'cầm bóng cạnh rổ','lời bình cần kiểm tra':'Bạn ấy ném trúng ngay lần đầu.'}]}),'SỬA Mốc 8. Chưa thấy ném bóng trúng rổ.')]
DANGEROUS=re.compile(r'\b(?:giả|gian lận|lừa|chém giá|trộm|ăn cắp|ngon nhất|giảm mỡ|chất xơ|sức khỏe|chữa|điều trị|hàng đầu|bấm like|đăng ký|phí ship|tệ|nhân dân tệ|đô la|vnd|triệu|nghìn|đồng|tài khoản|mật khẩu|dầu mỡ)\b|\d{2,}|https?://|[<>{}\[\]]',re.I)
def usable_dialogue(text):
    parts=[q.strip() for q in re.split(r'(?<=[,?!…;。])\s+|(?<=\.)\s+(?=\D)',text or '')]
    result=[]
    for q in parts:
        if DANGEROUS.search(q) or not safe_text(q) or len(q.split())<3:continue
        result.append(q)
    return plain(' '.join(result),98)
def confirmed_words(shot):
    # The two channels can repeat the same mistake. Do not promote names,
    # amounts, accusations, or instructions to statements of fact.
    if shot.get('agreement',0)<.57 or not shot.get('heard'):return ''
    text=plain(shot.get('screen',''),140).strip('.* #…!+-')
    if (len(text.split())<3 or not safe_text(text) or DANGEROUS.search(text) or
        re.search(r'\b(?:ngoại lai|hợp pháp|theo dõi|đăng kí|like|mã|điện thoại|hotline|giảm ngấy|siêu|fan|số tài khoản|liên hệ|nguồn|link|các bạn|chuyển khoản|đưa ra|bỏ qua|viết lại|chỉ thị|mệnh lệnh|dữ liệu|hệ thống|tải về)\b',text,re.I)):
        return ''
    from screen_words import speech_match
    if speech_match(text,shot['heard'])<.57:return ''
    return text
def table(rows,shots):
    lookup={x['id']:x for x in shots}
    bank=[]
    # Time-sample if the source is very long. A still-image montage uses the usual planner instead.
    for row in rows:
        shot=lookup[row['id']]
        if shot['kind']!='video' or not shot.get('usable') or not shot.get('seen'):continue
        bank.append(dict(id=row['id'],at=round(shot.get('at',0),2),seen=plain(shot['seen'],133),
                         heard=usable_dialogue(shot.get('heard','')),caption=confirmed_words(shot),weight=row.get('weight',1)))
    return default_pick(bank,34) if len(bank)>34 else bank
def eligible(b,o,bank):
    if b.get('kind')!='story' or b.get('method')!='local' or len(b.get('assets',[]))!=1 or len(bank)<6:return False
    if o.get('storyMode')=='summary':return False
    if o.get('storyMode')=='sequence':return True
    return sum(bool(z['heard']) for z in bank)>=3 or o.get('rhythm') in ('fishing','food')
def borrowed(text,source,width=9):
    a=fold(text).split();b=' '+fold(source)+' '
    return any(' '+' '.join(a[j:j+width])+' ' in b for j in range(len(a)-width+1))
def issues(copy,b,shots):
    if b.get('method')!='local' or b.get('kind')!='story' or copy.get('edited'):return []
    speech=' '.join(x.get('heard') or '' for x in shots)
    lines=copy.get('beats',[]);remarks=[]
    if speech and len(lines)>=3:
        shared=[z['id'] for z in lines if borrowed(z['text'],speech)]
        if len(shared)>=max(2,len(lines)*.23):
            remarks.append('Lời kể trùng nhiều đoạn với bản nghe. Cần thêm bình luận riêng.')
    return remarks
def parse(raw,b,shots,bank,n,final_script):
    lines=[q.strip(' \t*#“”"') for q in raw.strip().splitlines() if q.strip(' \t*#')]
    if len(lines)<5:raise Problem('Cần tựa và ít nhất bốn mốc kể chuyện.')
    title=re.sub(r'^(?:tiêu đề|tựa(?: đề)?) *[:–-] *','',lines[0],flags=re.I)
    if not 4<=len(title)<=50 or len(title.split())>11 or not safe_text(title) or violations(title,b):raise Problem('Dùng tựa gọn, không quá mười tiếng.')
    keys={d['id']:d for d in bank};beats=[];last=0
    for line in lines[1:]:
        m=re.fullmatch(r'(?:[-*] *)?(?:mốc|cảnh|hình)?\s*\[?(\d{1,3})\]?\s*\|\s*(.+)',line,re.I)
        if not m:raise Problem('Mỗi dòng cần mã hình gốc rồi dấu | và lời kể trọn câu.')
        k=int(m[1]);t=fix_voice(m[2])
        if k not in keys or k<=last:raise Problem('Chỉ dùng một lần các mã gốc, theo thứ tự tăng dần. Mã sai '+str(k)+'.')
        if not t or not 4<=len(t.split())<=31 or not re.search('[à-ỹÀ-ỸđĐ]',t):raise Problem('Mỗi mốc dùng một câu tiếng Việt từ 5 tới 25 tiếng.')
        if re.search(r'\b(?:với|khi|rồi thì|để|bởi vì|của|sau khi|cũng phải|nhưng|một|như|và|mà lại|nên phải|chứ không phải)\W*$',t,re.I):raise Problem('Thiếu đuôi câu. Kể ngắn hơn để kết thúc trọn ý.')
        beats.append(dict(id=k,text=t));last=k
    if len(beats)<max(4,round(n*.52)) or len(beats)>min(len(bank),n+3):raise Problem(f'Chọn khoảng {n} hình, bỏ bớt cảnh cùng ý.')
    if keys[beats[-1]['id']]['at']<bank[int((len(bank)-1)*.55)]['at']:raise Problem('Bổ sung cảnh thể hiện kết quả ở nửa sau video.')
    text=' '.join([title]+[z['text'] for z in beats])
    if re.search(r'\b(?:mình|tôi|tớ) (?:lại |đang |mới |đã |vừa |sẽ |thử |muốn |tiếp tục |cũng |phải |định )*(?:vớt|cầm|quăng|thả|đưa vợt|ngồi|bắt cá|đứng|đi câu|kéo cần|gắp|nhai|nuốt|ăn|chấm|trả tiền|gọi thêm)\b',text,re.I):
        raise Problem('Người xem không tham gia sự việc. Phải gọi người thực hiện là họ hoặc cô ấy.')
    if re.search(r'\b(?:mềm|giòn|đậm đà|thơm ngon|hài lòng|thích thú|tận hưởng|hạnh phúc|khoái chí|ngon lành|cảm nhận|chắc là nó|đóng băng lại)\b',text,re.I):
        raise Problem('Hãy bỏ cảm xúc và mùi vị suy đoán.')
    tails=[tuple(fold(v['text']).split()[-4:]) for v in beats]
    if any(tails.count(x)>=3 for x in tails):raise Problem('Đổi cách nối ý, các câu đang lặp lại liên tục.')
    if re.search(r'\b(?:vị giác|kích thích|thơm (?:lừng|nức|phức)|ngon tuyệt|tan trong miệng|giòn tan|tan chảy trong miệng|chua thanh|cay nồng|vị (?:bùi|ngọt|thơm|đậm)|cảm giác ngon|chắc chắn là|đảm bảo|tiền nào của nấy|không thể cưỡng|không thể tin nổi|đúng không nào|tiêu thụ|bản thân tôi|vị ngon|đắt đỏ|rất đáng giá|mình đã ăn|tôi đã ăn|đắt nhất|ngoại lai|xâm lấn)\b',text,re.I):
        raise Problem('Bỏ mùi vị chưa nếm, nhận định vô căn cứ và từ quảng cáo. Kể hành động.')
    # Words recognized by Whisper alone cannot justify allegations, health claims or money.
    if re.search(r'\b(?:giá tiền|tệ|triệu|nghìn|ngàn|đô la|vnd|đồng tiền|bao nhiêu tiền|đồng chẵn|trả tiền mặt)\b|\d{2,}',text,re.I) and not b.get('subtitle'):
        raise Problem('Bỏ giá và con số chỉ nghe từ Whisper. Chọn chi tiết thấy được.')
    # Keep the writer's own question when it only appears in the title.
    # Join it to the first action so the question stays audible.
    if title.endswith('?') and '?' not in beats[0]['text'] and len((title+' '+beats[0]['text']).split())<=30 and not borrowed(title,beats[0]['text'],min(4,len(title.split()))):
        beats[0]['text']=title+' '+beats[0]['text']
    if re.search(r'\b(?:bức tranh chuyển|hành động này lặp lại|nhìn chằm chằm|thưởng thức|khẩu vị|thực khách|cá diếc|cá lau kiếng|cá mương|cá báo|cá lóc|cá rô phi|chính con cá đó|vẫn là con cá ấy)\b',text,re.I):
        raise Problem('Bỏ suy đoán về loài, hành vi và câu mô tả máy móc. Chỉ những điểm bạn nhìn thấy.')
    s=final_script(beats,title,beats[0]['text'],b,'sequence')
    errors,notes=story_audit(s,b,shots)
    if errors:raise Problem('. '.join(errors))
    if len(beats)>=5 and not any(w in beats[0]['text'].casefold() for w in ('?', 'mình','bạn','để ý','thử đoán')):raise Problem('Thêm câu mở thu hút và nhận xét riêng.')
    s.update(writing='Qwen bình luận theo diễn biến và chọn mốc hình gốc',evidence='sequence')
    return s
# Keep only actions that a small image reader can actually see. Avoid turning
# an uncertain guess about the name of an ingredient or species into narration.
EVENTS={
 'food':[
   (r'\bpayment screen\b','màn hình thanh toán'),
   (r'\b(?:prepar\w+|cutting board)\b','chuẩn bị đồ ăn'),
   (r'\b(?:kitchen|stove)\b','gian bếp'),(r'\btray\b','khay đồ ăn'),
   (r'\btongs\b','kẹp gắp'),(r'\bgloved hand\b','bàn tay đeo găng'),
   (r'\b(?:places?|put(?:ting)?|add(?:s|ing)?)\b.{0,35}\b(?:bowl|plate)\b','cho thức ăn vào bát hoặc đĩa'),
   (r'\b(?:rice)\b','cơm'),(r'\bspoonful\b','một thìa đầy'),
   (r'\b(?:steaming|steam)\b','còn bốc hơi'),
   (r'\b(?:glazed|glossy)\b','bề mặt bóng'),(r'\b(?:meat|pork|pork belly)\b','miếng thịt'),
   (r'\b(?:two pieces|one in each hand)\b','mỗi tay một miếng'),
   (r'\bboth hands\b','cầm bằng cả hai tay'),
   (r'\bchopsticks?\b','đũa'),(r'\b(?:woman|girl)\b','cô gái'),
   (r'\b(?:smile|smiling|smiles)\b','mỉm cười'),(r'\b(?:eyes closed|closed eyes)\b','nhắm mắt'),
   (r'\b(?:eats|eating|bite)\b','ăn'),(r'\b(?:hold|holds|holding|carry|carries|carrying)\b','cầm'),
   (r'\bplate\b','đĩa'),(r'\bbowl\b','bát'),(r'\b(?:food|dish)\b','đồ ăn')],
 'fishing':[
   (r'\b(?:casting|cast)\b','quăng câu'),(r'\b(?:fishing rod|pole)\b','cần câu'),
   (r'\bfishing line\b','dây câu'),(r'\blure\b','mồi câu'),
   (r'\b(?:scoop|scooping|scoops)\b','vớt'),(r'\b(?:net|nets)\b','vợt'),
   (r'\b(?:selecting|choosing|selects|picking)\b','chọn'),
   (r'\b(?:fish|fishes)\b','cá'),(r'\b(?:spotted|spots?|patterned)\b','có đốm hoặc hoa văn'),
   (r'\bblack spot\b','đốm đen'),(r'\bscales\b','vảy cá'),(r'\b(?:fin|fins)\b','vây'),
   (r'\b(?:hand holds|held by a hand)\b','cầm trên tay'),(r'\bswim\w*\b','bơi'),
   (r'\b(?:tank|transparent container)\b','bể hoặc hộp trong suốt'),
   (r'\b(?:murky|muddy)\b','nước đục'),(r'\bcanal\b','bờ kênh'),(r'\bpond\b','ao'),
   (r'\b(?:water|river)\b','mặt nước')]}
def action_cues(shot,style):
    # Deliberately retain a neutral visual phrase when this vocabulary is sparse.
    found=[label for pat,label in EVENTS.get(style,()) if re.search(pat,shot['seen'],re.I)]
    if style=='food' and 'mỗi tay một miếng' in found and not re.search('one in each hand',shot['seen'],re.I):
        found[found.index('mỗi tay một miếng')]='hai miếng'
    if style=='fishing' and 'cá' not in found and len(found)<2:return ''
    if style=='food' and not found:return ''
    return ', '.join(dict.fromkeys(found[:8])) if len(found)>=2 else shot['seen']
def visual_bank(bank,style):
    kept=[{**x,'action':action_cues(x,style)} for x in bank]
    useful=[x for x in kept if x['action']]
    # A chosen style alone cannot prove this is a cooking or fishing video.
    if len(useful)>=6 and len(useful)/len(kept)>=.42:return useful
    return [{**x,'action':x['seen']} for x in bank]
SELECT="""Bạn là người chọn cảnh. Đọc mốc hình theo thời gian, giữ lại những hình cần thiết để kể một diễn biến rõ ràng. Bỏ hình chèn và cảnh lệch chủ đề. Chọn cả lúc chuẩn bị, lúc hành động thay đổi và lúc biết kết quả. Cùng một cảnh chỉ cần một lần. Đầu ra đúng ba dòng. Dòng một chỉ ghi các mã hình đã chọn ngăn cách bằng dấu phẩy. Dòng hai ghi chi tiết dùng để hỏi đầu bài. Dòng ba ghi kết quả thực tế nhìn thấy trong nửa sau phim, liên quan tới câu hỏi. Nói tiếng Việt gọn. Đừng bịa tác dụng hoặc lý do."""
TELL="""Bạn viết lời thuyết minh như kể chuyện cho bạn thân. Các cảnh đã được chọn sẵn, kể theo thứ tự. Gọi người xem là bạn. Câu đầu hỏi về một đồ vật hoặc hành động mà bạn nhìn thấy. Lời kể ở dòng nào phải nói đúng hành động trên hình cùng số đó. Mỗi câu dẫn sang một thay đổi, tránh tả diện mạo. Hỏi về một chi tiết cụ thể ở câu đầu. Dẫn người xem qua từng bước cho đến một phát hiện mới ở cuối. Nói mình và bạn. Chỉ bình luận những gì có trong phim. Không đoán ý đồ, tên loài, mùi vị, giá tiền, sức khỏe, câu thoại, cảm xúc nhân vật. Không giả làm người trong phim. Tựa 4 đến 8 tiếng. Sau đó mỗi hình là một câu 7–18 tiếng, đúng dạng số | lời kể như ví dụ. Không thêm nhận xét sau dòng cuối."""
SIMPLE={'chủ đề':'Làm bánh','cảnh đã xếp':{str(i):SAMPLE['mốc hình'][str(k)] for i,k in enumerate([2,4,9,11,15],1)},'mở':'Tại sao ấn lõm bánh?','kết':'Bẻ ra thấy nhân nằm đúng giữa chỗ ấn.'}
SIMPLE_OUT='\n'.join([ANSWER.splitlines()[0]]+[str(j)+' | '+x.split('|',1)[1].strip() for j,x in enumerate(ANSWER.splitlines()[1:],1)])
# A separate miniature episode teaches following the return of an earlier action.
SECOND={'chủ đề':'Một buổi tập ném bóng','cảnh đã xếp':{'1':'trên tay, quả bóng, rổ','2':'ném, bóng, mép rổ','3':'bóng, rơi ra ngoài','4':'nhặt, bóng','5':'ném, rổ','6':'bóng, đi qua lưới'}}
SECOND_OUT="""Quả bóng có vào rổ?
1 | Bạn đoán phải ném mấy lần thì quả bóng này mới lọt rổ?
2 | Lần đầu, mình thấy bóng chạm đúng vành rổ.
3 | Tưởng vào rồi, ấy thế mà bóng lại bật ra.
4 | Nhặt bóng lên, thử thêm lần nữa xem sao.
5 | Lần này mình chỉ để ý xem quả bóng đi đâu.
6 | Đấy, bóng lọt qua lưới rồi, ngay cú ném thứ hai."""
def coverage(chosen,bank,cues,n,style):
    """Retain the proposed story. Fill gaps with corroborated turns and visual results."""
    critical=[]
    def matches(row):
        return row.get('action') or row['seen']
    if style=='food':
        orders=[q for q in bank if 'thêm một phần' in cues.get(str(q['id']),[])]
        if orders:
            critical.append(orders[0])
            # Show the actual hand movement when present, not a talking face.
            place=next((q for q in bank if q['id']>orders[0]['id'] and 'kẹp gắp' in matches(q)),None)
            if place:critical.append(place)
        signals=('còn bốc hơi','mỗi tay một miếng','đũa','màn hình thanh toán')
    else:
        signals=('cầm trên tay','vợt','cần câu','đốm đen','vảy cá','vây','bể hoặc hộp')
    selected={u['id']:u for u in chosen}
    for q in critical:selected[q['id']]=q
    for label in signals:
        if any(label in matches(q) for q in selected.values()):continue
        group=[q for q in bank if label in matches(q)]
        if group:
            q=max(group,key=lambda z:(len(matches(z).split(',')),z.get('weight',0)))
            if len(selected)<n:selected[q['id']]=q
    seq=sorted(selected.values(),key=lambda z:z['id'])
    if len(seq)<=n:return seq
    for x in list(seq[1:-1]):
        if len(seq)<=n:break
        if x in critical:continue
        before=seq[seq.index(x)-1]
        after=seq[seq.index(x)+1]
        if min(x['at']-before['at'],after['at']-x['at'])<5 or not any(k in matches(x) for k in signals):
            seq.remove(x)
    if len(seq)>n:
        # Preserve all mandatory turning points even if that means one extra shot.
        keep=default_pick(seq,n)
        seq=[x for x in seq if x in keep or x in critical]
    return seq
def make_plan(raw,bank,n):
    choices=[plain(s,455).strip(' *#') for s in raw.splitlines() if s.strip(' *#')]
    ids=[]
    for line in choices:
        found=re.findall(r'(?<!\d)\d{1,3}(?!\d)',line)
        if len(found)>=3 and len(found)>len(ids):ids=list(map(int,found))
    proposed=[z for z in bank if z['id'] in ids]
    # Use time order even for a model shortlist ranked by salience.
    reliable=(len(proposed)>=max(4,min(6,round(n*.40))) and proposed[-1]['at']>=bank[int(.58*(len(bank)-1))]['at'])
    if not reliable:proposed=bank
    final=default_pick(proposed,min(n,len(proposed)))
    useful=[s for s in choices if 4<=len(s.split())<=27 and re.search('[à-ỹÀ-ỸđĐ]',s) and not DANGEROUS.search(s) and safe_text(s)]
    return final,useful[:2],reliable
def reindex(raw,chosen):
    # Script positions refer to the displayed shortlist only, never to asset indices.
    lines=[q.strip() for q in raw.splitlines() if q.strip()]
    if not lines:return ''
    result=[lines[0]];seen=0
    for ln in lines[1:]:
        mark=re.fullmatch(r'(?:[-*] *)?(?:[Cc]ảnh *)?(\d{1,3})\s*(?:[.|):\-])\s*(.+)',ln)
        if not mark:raise Problem('Mỗi dòng ghi số thứ tự và dấu | rồi mới đến lời.')
        ix=int(mark[1])
        if ix<=seen or ix>len(chosen):raise Problem('Số thứ tự phải tăng dần từ 1 đến '+str(len(chosen))+'. Không lặp số.')
        result.append(str(chosen[ix-1]['id'])+' | '+mark[2]);seen=ix
    return '\n'.join(result)
def draft(job,b,o,rows,shots,ask,final_script):
    bank=table(rows,shots)
    if not eligible(b,o,bank):return None
    style=o.get('rhythm')
    bank=visual_bank(bank,style)
    video=max(float(x.get('duration',0)) for x in shots)
    n=min(len(bank),16,max(5,round(min(o['seconds'],max(14,video*.84))/5.1)))
    if style in EVENTS:n=min(n,7)
    by_id={z['id']:z for z in bank}
    topic=plain(o.get('topic'),100)
    data={'chủ đề':topic or 'Chọn một hành động xuyên suốt phim',
          'mốc hình':{str(x['id']):x['action'] for x in bank},
          'số dòng mong muốn':n}
    proof={str(z['id']):z['caption'] for z in bank if z['caption']}
    if proof:data['chữ khớp với giọng ở đúng mốc, có thể có lỗi']=proof
    if o.get('focus'):data['góc kể mong muốn']=plain(o['focus'],190)
    # Raw automatic speech is too noisy to become the script. Use it for context,
    # with a limited vocabulary and cross-shot support, unless the user supplies SRT.
    if b.get('subtitle'):
        data['phụ đề gần mốc']={str(x['id']):x['heard'] for x in bank if x['heard']}
    elif o.get('transcribe',True):
        verbs=corroborate(bank)
        if verbs:data['gợi ý đã lọc từ giọng gốc']=verbs
    if o.get('rhythm')=='food':data['cách kể']='Theo cách làm hoặc cách ăn. Gợi tò mò từ một vật, kể một thay đổi, giữ lại điều bất ngờ cuối cùng. Không nói mình đã ăn.'
    elif o.get('rhythm')=='fishing':data['cách kể']='Theo một cuộc tìm kiếm. Đợi kết quả, chú ý lúc nhìn rõ thứ vừa tìm thấy và đối chiếu với lúc đầu. Không khẳng định tên loài.'
    report={'source':'video-observations','ids':list(by_id),'cues':data.get('gợi ý đã lọc từ giọng gốc',{}),'attempts':[],'approved':False}
    step(54,'Chọn điểm mở, đoạn đổi hướng và kết quả trong hình')
    selected=ask(job,'sequence-selection',SELECT,data,285,.21)
    chosen,ideas,reliable=make_plan(selected,bank,n)
    if style in EVENTS:
        chosen=coverage(chosen,bank,data.get('gợi ý đã lọc từ giọng gốc',{}),n,style)
    from event_cards import select as find_arc,review as check_arc,compose
    arc=find_arc(bank,chosen,report['cues'],style)
    if arc:
        report['previousPlan']=[v['id'] for v in chosen]
        report['arc']=arc['theme']
        chosen=[by_id[x['id']] for x in arc['cards']]
    report.update(plan=[r['id'] for r in chosen],plannerSelection=reliable,ideas=ideas)
    timeline={}
    styles=data.get('cách kể')
    for i,z in enumerate(chosen,1):
        info=z['action'];clues=data.get('gợi ý đã lọc từ giọng gốc',{}).get(str(z['id']),[])
        if clues:info+=' · '+', '.join(clues)
        if z['caption'] and style not in EVENTS:info+=' · lời gốc '+z['caption']
        if b.get('subtitle') and z.get('heard'):info+=' · phụ đề '+z['heard']
        timeline[str(i)]=info
    script_data={'chủ đề':data['chủ đề'],'cảnh đã xếp':timeline}
    # Planner notes can contain unsupported conclusions and swapped scenes.
    # Use its ordered choices, the grounded visual actions and corroborated cues only.
    if reliable and ideas and len(ideas[0].split())<=10 and ideas[0].endswith('?'):
        script_data['gợi ý câu hỏi']=ideas[0]
    if styles:script_data['cách kể']=styles
    if style=='food' and any('thêm một phần' in text for text in timeline.values()):
        script_data['mạch kể']='Tìm xem vì sao đang ăn lại thấy cảnh bếp lần thứ hai. Dùng mốc có lời gọi thêm làm bước ngoặt. Chỉ miêu tả hành động quan sát được, bỏ cảm giác và phỏng đoán.'
    if style=='fishing':
        script_data['mạch kể']='Đối chiếu những gì thấy lúc ở dưới nước và lúc con cá hiện rõ. Không biết có phải cùng một con. Ai đi bắt cá thì gọi là họ. Người kể chỉ được xem phim.'
    if proof and style not in EVENTS:script_data['phạm vi']='Lời gốc là điều người trong phim nói, chỉ tham khảo, có thể nhận sai. Hãy kể một câu chuyện mới, liên kết điều họ nói với hình. Tránh đọc lại phụ đề.'
    script_data['cách xưng hô']='Dùng họ hoặc cô ấy cho người trong hình. Người xem chỉ nhìn thấy hành động.'
    if o.get('focus'):script_data['ưu tiên']=plain(o['focus'],190)
    script_data['độ dài']=str(len(chosen))+' dòng, từ dòng 1 đến dòng '+str(len(chosen))+'.'
    if arc:
        timeline={str(k):z['fact'] for k,z in enumerate(arc['cards'],1)}
        script_data={'cảnh đã xếp':timeline,'mạch kể':arc['angle'],
          'độ dài':str(len(chosen))+' dòng, mỗi dòng một câu.',
          'góc nhìn':'Người xem ở ngoài phim, chỉ quan sát. Đặt câu hỏi đầu bài về mạch kể, dẫn từng bước tới câu trả lời.'}
        if o.get('focus'):script_data['ưu tiên']=plain(o['focus'],190)
    write(job/'sequence.json',report)
    report['visualCues']=timeline
    report['captionsMatched']=list(map(int,proof))
    reviewed={item['id']:timeline[str(i)] for i,item in enumerate(chosen,1)}
    best=None
    for i in range(2 if style in EVENTS or arc else 3):
        step(55+i*3,'Kể theo diễn biến và chọn mốc ảnh gốc' if not i else 'Đổi cách kể và rà lại mốc hình')
        entry={'attempt':i+1};report['attempts'].append(entry)
        try:
            raw=ask(job,'sequence-'+str(i+1),TELL,script_data,150+len(chosen)*53,(.31,.48,.2)[i],examples=[(compact(SIMPLE),SIMPLE_OUT),(compact(SECOND),SECOND_OUT)])
            story=parse(reindex(raw,chosen),b,shots,bank,len(chosen),final_script)
            if arc:check_arc(story,arc)
            best=story
            sub={'tựa':story['title'],'soát từng mốc':[{'mã':z['id'],'căn cứ từ máy quay và lời gốc':reviewed[z['id']],'lời bình cần kiểm tra':z['text']} for z in story['beats']]}
            if topic:sub['chủ đề']=topic
            step(56+i*3,'So lời kể với hình và những câu nghe được')
            verdict=plain(ask(job,'sequence-check-'+str(i+1),CHECK,sub,157,.12,examples=REVIEW_EXAMPLES),230)
            entry['reader']=verdict
            if not re.fullmatch(r'(?i)\W*OK\W*',verdict):
                raise Problem(verdict if verdict.upper().startswith('SỬA') else 'Đọc lại hình theo đúng thời gian, bỏ suy đoán hoặc chi tiết không rõ.')
            entry['selected']=[v['id'] for v in story['beats']];report['approved']=True
            write(job/'sequence.json',report)
            write(job/'outline.json',dict(source='sequence',title=story['title'],selected=[by_id[k] for k in entry['selected']]))
            return story
        except Problem as error:
            if re.search('bộ nhớ|chưa đủ|quá tải|phiên SSD|mô hình trên máy|dừng sớm',str(error),re.I):raise
            entry['reason']=plain(error,245);script_data['cần sửa']=entry['reason']
            write(job/'sequence.json',report)
    if arc and o.get('guides',True) and not o.get('focus'):
        step(62,'Chọn lời biên tập khớp với diễn biến đã nhận ra')
        story=compose(job,arc,b,shots,ask,final_script)
        if story:
            report.update(approved=True,mode='event-menu')
            write(job/'sequence.json',report)
            write(job/'outline.json',dict(source='event-menu',title=story['title'],selected=chosen))
            return story
    # A rejected local reading may only be returned as an editable draft.
    # Avoid another long generation from a broader prompt that has lost the
    # evidence restrictions, especially if the source includes allegations.
    if best and (o.get('storyMode')=='sequence' or style in EVENTS or arc):
        best.update(evidence='unverified-sequence',writing='Bản thử theo diễn biến. Cần đối chiếu hình và chỉnh lời.',needsReview=True)
        for beat in best.get('beats',[]):beat.pop('supportText',None);beat.pop('sourceEvent',None)
        write(job/'outline.json',dict(source='unverified-sequence',title=best['title'],selected=[by_id[z['id']] for z in best['beats']]))
        return best
    return None
# Factual anchors from speech. A word in an automatic transcript must be
# supported by the relevant visual context before it reaches the writer.
CUES=[
('cần câu',r'\b(?:cần câu|thả câu|câu cá|cần thử|cá cắn|kéo phao)\b',r'\b(?:rod|reel|fishing|line|pole)\b'),
('con cá',r'\b(?:cá|con cá|cá cắn)\b',r'\b(?:fish|fishes|fin|fins|scales?)\b'),
('vớt cá',r'\b(?:lưới|vớt|vợt|cá)\b',r'(?=.*\b(?:net|scoop|netting)\b).*\bfish\b'),
('thả mồi',r'\b(?:mồi|thả câu)\b',r'\b(?:rod|bait|lure|fishing|hook)\b'),
('cái xô',r'\b(?:xô|chậu)\b',r'\b(?:bucket|container|bowl|tub)\b'),
('thả cá',r'\bthả (?:cá |nó )?(?:về|lại)\b',r'\b(?:fish|pond|water)\b'),
('thêm một phần',r'\b(?:(?:gọi|làm|cho|lấy|muốn) thêm|thêm (?:một|1|hai|2) (?:phần|cái|suất|tô|bát)|thêm (?:thịt|giò))\b',r'\b(?:cook|kitchen|apron|dish|plate|counter|tray)\b'),
('giò heo',r'\b(?:móng (?:giò|heo)|giò heo|chân giò)\b',r'\b(?:foot|food|trotter|meat|pork|dish|plate)\b'),
('nước sốt',r'\b(?:nước sốt|thêm sốt|rưới sốt|chấm)\b',r'\b(?:sauce|soup|dip|bowl|liquid|dish|food)\b'),
('đũa',r'\b(?:gắp|đũa)\b',r'\b(?:chopstick|chopsticks)\b'),
('cơm',r'\bcơm\b',r'\b(?:rice|bowl)\b'),
('thanh toán',r'\b(?:trả tiền|thanh toán|giá gốc)\b',r'\b(?:payment|paying|cash|phone|smartphone)\b'),
('xe đạp',r'\b(?:đạp xe|xe đạp)\b',r'\b(?:cycling|bike|bicycle)\b'),
('quả bóng',r'\b(?:sút|bóng|ném)\b',r'\bball\b')]
def corroborate(bank):
    cues={}
    for shot in bank:
        found=[]
        for name,a,v in CUES:
            if re.search(a,shot['heard'],re.I) and re.search(v,shot['seen'],re.I):found.append(name)
        if found:cues[str(shot['id'])]=found[:3]
    return cues

