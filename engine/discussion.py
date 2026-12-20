"""Turn one real comment into an original channel take. Never invent a reply."""
from core import *
from mind import compact,titlefix,safe_text
from editorial import fix_voice
from opinion import terms
def data(post,comments,focus=''):
    return {'bài đăng':post,'ý kiến':[x[:300] for x in comments],**({'góc người dẫn':focus} if focus else {})}
demo=[
(data('Bỏ tiền mua máy ảnh hay chụp điện thoại thôi?',['Có máy xịn có động lực chụp.','Nhiều khi đi chơi sợ nặng, mình lại để ở nhà.']),'Máy ảnh ở đâu khi cần?\nMình sẽ mượn máy mang đi chơi trước. Đến tối thử mở thư viện xem, những tấm mình muốn giữ lại được chụp bằng máy nào? Mua chiếc máy hay nằm ở nhà thì hơi phí.\nBạn có chịu mang máy theo?'),
(data('Đứa bạn định mở quán bánh vì ai ăn thử cũng khen.',['Bánh làm ngon thì nên bán luôn.','Có ai ăn miễn phí mà chê.']),'Một lời khen có đáng mở quán?\nMình thích lời khen, nhưng trước khi thuê mặt bằng, cứ báo giá rồi nhận đặt bánh cho cuối tuần. Đến lúc ấy mới biết ai muốn ăn thêm đến mức sẵn sàng trả tiền.\nBạn sẽ thử bán món gì?')]
def angle(content,focus=''):
    if focus:return plain(focus,195)
    s=fold(content)
    for exp,direction in [
        (r'\b(?:phan mem|ung dung|san pham|nguyen mau|demo|viet code|lap trinh|vibe cod\w*|mot app|app minh)\b',
         'Đưa sản phẩm cho người khác dùng thử và quan sát lúc họ bị kẹt. Không được hướng dẫn họ.'),
        (r'\b(?:an chung|chia tien|tra tien|tinh tien|chia deu|di an cung)\b','Chọn thời điểm nói rõ cách chia trước khi gọi món. Dùng món đã nêu để làm ví dụ.'),
        (r'\b(?:mua|dat hang|chot don|nen thue|nen ban)\b','Đánh giá bằng số lần dùng thực tế hoặc người thật sẵn lòng mua. Đề xuất cách thử trước khi phải bỏ tiền.'),
        (r'\b(?:lich hop|tan ca|lam them|het gio|ngoai gio|dong nghiep)\b','Đặt mình vào một lần đi làm cụ thể và nói cách xử lý có thể dùng ngay ngày mai.'),
        (r'\b(?:mon an|goi mon|quan an|nau an|bep|nau com|di cho)\b','Chọn một chi tiết về cách gọi hoặc chuẩn bị món trong bài. Nêu một phép thử tại bàn ăn.')]:
        if re.search(exp,s):return direction
    return 'Bám một chi tiết trong ý kiến, lấy ví dụ một việc mình có thể làm ngay để thử và nói rõ mình sẽ quan sát điều gì.'
def key_comment(chosen):
    def rank(c):
        words=terms(c['text'])
        return min(28,len(words))*.12+min(4,math.log1p(c.get('likes') or 0))*.48-2*bool(re.search(r'(?:mày|ngu|phế vật|thằng|điên)',c['text'],re.I))
    return max(chosen,key=rank)['text']
def clean(raw):
    vals=[re.sub(r'^\s*(?:(?:câu|dòng)?\s*[1-3]\s*[.|:)-]\s*|(?:tựa đề|tiêu đề|góc nhìn|lời bình|câu hỏi(?: chốt)?)\s*[:|]\s*)','',t.strip(' *#“”"'),flags=re.I) for t in raw.splitlines() if t.strip()]
    if len(vals)<3:return None
    title=vals[0];take=fix_voice(' '.join(vals[1:-1]));question=fix_voice(vals[-1])
    if not all(safe_text(l) for l in [title,take,question]) or re.search(r'\d|@|\b(?:mày|tao|lũ|bọn|ai cũng|mọi người đều|lừa dối|nguyên nhân gây nghiện|thật vô dụng|sản phẩm rác|công cụ hỗ trợ|hãy theo dõi|hãy cho mình biết|định kiến|không bàn code)\b',' '.join(vals),re.I):return None
    if not 15<=len(take.split())<=56 or len(take)>285:return None
    if len(title)>41 or len(title.split())>11 or re.search(r'(?:nữa|có phải|cho|hay|đang|thật|còn|nhưng|đến)$',title,re.I):title=''
    if not 3<=len(question.split())<=11 or not question.endswith('?') or len(question)>54:question=''
    return dict(title=titlefix(title,'',41),take=take,question=question)
def discuss(job,meta,chosen,o,ask):
    top=key_comment(chosen)
    d={'vấn đề':plain(meta['MO'],400),'lời phản bác đáng chú ý':plain(top,300),'góc muốn kể':angle(meta['MO']+' '+top,o.get('focus',''))}
    msg='Trả lời bằng tiếng Việt như hai ví dụ trên. Tựa đề xoáy vào mâu thuẫn. Lời bình của mình phải nhắc điều cụ thể người phản bác nói và cách quan sát kết quả, dưới bốn mươi từ. Câu hỏi chốt. Không dịch hoặc tự bịa thêm số liệu, không lặp lại lời miệt thị. Chỉ ba dòng.'
    examples=[(compact(a),b) for a,b in demo]
    for j in range(2):
        raw=ask(job,'commentary' if not j else 'commentary-revise',msg,d,295,.22 if not j else .45,examples=examples)
        result=clean(raw)
        if result and (terms(result['take']+' '+result['title'])&terms(meta['MO']+' '+top) or o.get('focus')):
            if not result['title'] and j==0:
                d['chỉnh sửa']='Cần tựa đề dưới bảy từ. Chỉ ba dòng, câu hỏi cuối dưới chín từ.'
                continue
            write(job/'commentary-check.json',dict(attempt=j+1,topic=d['góc muốn kể'],selected=next(z['id'] for z in chosen if z['text']==top)))
            return result
        d['chỉnh sửa']='Bám vào đúng cụm từ cụ thể của bài gốc. Nói tự nhiên, có một phép thử và nêu rõ kết quả nào khiến mình thay đổi ý. Không dùng số liệu.'
    raise Problem('Lời kết chưa đủ cụ thể để đặt lên thẻ.')
