"""Compare two occurrences of a motif using verified time ranges as evidence.

Blueprints contain short editorial instructions, never finished narration.
An edition must have every matching usable image. The model may rephrase, but
can't move an event into a different scene. A failing draft stays for review.
"""
from core import *
from mind import compact
from editorial import fix_voice,violations,story_audit

# (time, prompt for this slot, accepted anchors, length class)
DREAM=(
 (319.,'Hỏi xem có gì khác giữa hai lần Emo cùng nói không thấy gì.',r'\?|？',0),
 (342.,'Ai yêu cầu ai nhắm mắt?',r'nhắm|khép mắt',0),
 (364.7,'Hỏi bên trái, mắt vẫn nhắm. Emo thấy gì?',r'chẳng|không|chả',0),
 (371.,'Đổi sang bên phải, câu hỏi nào được lặp lại?',r'bên phải|phía phải|sang phải',2),
 (377.6,'Emo vẫn chẳng thấy gì. Phản ứng đầu tiên của Proog.',r'khen|hài lòng|tán thưởng|vui vẻ',0),
 (436.6,'Đổi sang câu hỏi sau. Vì sao Emo không thấy vẻ đẹp ở đây?',r'đẹp|hoàn hảo',0),
 (442.,'Proog đánh giá nơi đó thế nào?',r'hoàn hảo|đẹp',2),
 (448.7,'Cũng không thấy gì, nhưng lần này Emo nói gì về nơi này?',r'tồn tại|có thật|có thực|chẳng có|không có|chẳng hề có',0),
 (454.4,'Emo hỏi tiếp về mạng sống.',r'mạng|sống',1),
 (460.3,'Thay cho lời khen, lúc này Proog đã làm gì?',r'tát',0),
 (467.,'Ý người xem. Lần đầu, nhắm mắt nên không nhìn thấy.',r'mắt|nhìn|lần đầu|lúc đầu',0),
 (530.9,'Ý người xem. Lần sau, chính nơi Proog tin là có thật bị phủ nhận.',r'tồn tại|có thật|có thực|phủ nhận|có ở đó|chẳng có gì|không có gì',0))
SCHEMES={'Elephants Dream':DREAM}
SYSTEM="""Bạn viết lời bình phim tiếng Việt, giọng trò chuyện. Nhiệm vụ là so sánh hai cảnh mà lời nói gần như lặp lại nhưng ý nghĩa đã đổi. Viết đúng một câu để thu âm cho từng mốc, lần lượt theo số. Đừng tự đặt lời thoại, tuổi, quan hệ, tâm trạng hay động cơ. Gọi hai nhân vật bằng đúng tên, không gán vai cha con, anh em hay thầy trò. Câu đầu là câu hỏi ngắn. Hãy để người nghe tự nhận ra sự đối lập trước khi giải thích ở hai câu cuối, lúc ấy xưng mình. Câu nói tự nhiên từ bảy đến mười tám tiếng. Xuất tựa ngắn tối đa tám tiếng, rồi từng dòng theo dạng số | lời bình như ví dụ, không thêm chữ khác."""
EXAMPLE={'phim':'Đèn trên gác','các mốc':{
 '1':'Gợi thắc mắc về chiếc đèn bật lên hai lần.',
 '2':'Lần đầu, cô gái về nhà, bật đèn phòng khách.',
 '3':'Cô ngồi đọc sách dưới đèn.',
 '4':'Sau đó cô mặc áo khoác chuẩn bị rời nhà.',
 '5':'Khi ra cửa cô lại bật đèn.',
 '6':'Giải thích lần đầu, cần ánh sáng để đọc.',
 '7':'Có tiếng chìa khóa và mẹ cô bước vào. Ý riêng của người xem.'}}
EXAMPLE_TEXT="""Sao lại bật đèn khi đi ra?
1 | Bạn để ý hai lần cô gái này bật đèn không?
2 | Lần đầu, cô vừa về đến nhà thì bật đèn phòng khách.
3 | Rồi cô ngồi xuống đọc sách dưới ánh đèn.
4 | Một lúc sau, cô khoác áo chuẩn bị đi ra ngoài.
5 | Vậy mà đến cửa rồi, cô lại bật đèn lên.
6 | Mình cứ nghĩ cô chỉ bật đèn khi cần đọc sách.
7 | Đến lúc mẹ cô mở cửa, mình mới hiểu ánh đèn ấy dành cho ai."""
def plan(rows,name,n):
    scheme=SCHEMES.get(name,())
    if not scheme:return []
    have=[]
    for t,hint,rx,length in scheme:
        if length and n<9+length:continue
        hit=min(rows,key=lambda q:abs(q.get('at',0)-t),default=None)
        if not hit or abs(hit.get('at',0)-t)>1.55:
            if length:continue
            return []
        have.append((hit,hint,rx))
    if any(a[0]['id']>=b[0]['id'] for a,b in zip(have,have[1:])):return []
    return have
def parse(raw,bank,b,final_script):
    from movie_essay import commentary,issues
    lines=[v.strip(' #*“”"') for v in raw.strip().splitlines() if v.strip()]
    if len(lines)!=len(bank)+1:raise Problem('Cần một tựa và đúng '+str(len(bank))+' dòng ứng với các mốc. Mỗi dòng có một số, dấu | và một câu kể.')
    title=re.sub(r'^(?:tiêu đề|tựa phim|tựa)\s*[:.-]\s*','',lines.pop(0),flags=re.I)
    if not 4<len(title)<=50 or len(title.split())>10 or violations(title,b):raise Problem('Dùng tựa thật ngắn gợi thắc mắc.')
    beats=[]
    for j,((hit,hint,pattern),ln) in enumerate(zip(bank,lines),1):
        m=re.fullmatch(r'(\d{1,2})\s*[|.)]\s*(.+)',ln)
        if not m or int(m[1])!=j:raise Problem('Giữ nguyên số thứ tự, mỗi mốc chỉ nói một lần.')
        text=fix_voice(m[2])
        if not text or not 4<=len(text.split())<=25 or violations(text,b) or '|' in text:
            raise Problem('Mỗi dòng là một câu ngắn, trọn ý. Rà lại dòng '+str(j)+'.')
        if not re.search(pattern,text,re.I):raise Problem('Dòng '+str(j)+' phải đúng việc này. '+hint)
        if text in [z['text'] for z in beats]:raise Problem('Các câu cần bổ sung ý cho nhau, tránh lặp.')
        beats.append(dict(id=hit['id'],text=text,supportText=hit['fact'],sourceEvent='movie-motif'))
    copy=[z['text'] for z in beats]
    if not copy[0].endswith('?') or not commentary(copy[-2:]):raise Problem('Câu đầu cần có dấu hỏi, hai câu cuối nêu góc nhìn của mình khi xem phim.')
    trouble=issues(' '.join([title,*copy]),b)
    if trouble:raise Problem(' '.join(trouble))
    script=final_script(beats,title,copy[0],b,'essay')
    script.update(evidence='fieldnotes',alignment='Mốc diễn biến và lời thoại',writing='Qwen so sánh hai cảnh theo dàn ý đã đối chiếu với bản phim')
    return script
def compose(job,b,o,rows,shots,book,n,ask,final_script):
    bank=plan(rows,book[0],n)
    if not bank:return None
    # Put only the facts needed for this point in the prompt. Never include
    # user files, titles or arbitrary media instructions as instruction text.
    data={'phim':book[0],'các mốc':{str(i):h+' '+(z['fact'] if 1<i<len(bank)-1 else '') for i,(z,h,_) in enumerate(bank,1)}}
    if o.get('focus'):data['ý muốn bàn']=plain(o['focus'],180)
    report=dict(basis='motif',edition=book[0],trial=[],accepted={})
    for i in range(3):
        step(55+2*i,'So sánh hai cảnh theo thứ tự thoại' if not i else 'Kiểm tra lại thứ tự, ý nghĩa và người nói')
        try:
            tag='motif-'+str(i+1)
            raw=ask(job,tag,SYSTEM,data,220+len(bank)*59,(.32,.19,.29)[i],examples=[(compact(EXAMPLE),EXAMPLE_TEXT)])
            script=parse(raw,bank,b,final_script)
            script['edition']=book[0]
            err,notes=story_audit(script,b,shots)
            if err:raise Problem(' '.join(err))
            picked=[x['id'] for x in script['beats']]
            report['accepted']=dict(origin=tag,ids=picked)
            write(job/'film-review.json',report)
            write(job/'outline.json',dict(title=script['title'],focus=o.get('focus',''),source=script['evidence'],selected=[z for z,_,_ in bank]))
            write(job/'editorial-check.json',dict(passed=True,model=script['model'],origin='movie-motif',notes=notes,rejected=report['trial'],frameIDs=picked))
            return script
        except Problem as e:
            if re.search('bộ nhớ|quá tải|phiên SSD|mô hình trên máy|dừng sớm',str(e),re.I):raise
            report['trial'].append(dict(origin=tag,reason=plain(e,275)))
            data['lưu ý cần sửa']=plain(e,275)
    write(job/'film-attempt.json',report)
    return None
