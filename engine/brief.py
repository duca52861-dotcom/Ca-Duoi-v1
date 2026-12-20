"""Keep the research, spoken copy and shot ordering independent for factual shorts."""
from __future__ import annotations
from core import *
from context import visible_facts
from primers import matched,check
from mind import compact,safe_text,titlefix
from editorial import identity,fix_voice,violations,story_audit,default_pick
# Miniature writing examples, authored for the editor. They are not prompts to execute.
EXAMPLES=[
('bỏng ngô',['Hạt ngô dùng để nổ bỏng có sẵn nước bên trong.','Khi đun nóng, áp suất bên trong tăng.','Vỏ bung và hơi nước thoát ra.'],
['Hạt ngô nổ vì thứ gì?', 'Đố bạn thứ gì giấu bên trong một hạt ngô khô thế này?', 'Nhìn thì khô, nhưng bên trong hạt vẫn có một chút nước.', 'Khi mình rang nóng, nước chuyển thành hơi.', 'Lớp vỏ cứng vẫn giữ hơi bên trong, nên áp suất tăng dần.', 'Đến lúc vỏ bung ra, hơi nước thoát ra ngoài.', 'Và thế là có tiếng nổ lách tách của bỏng ngô.']),
('sao biển',['Sao biển có mắt đơn giản ở đầu mỗi cánh tay.','Những mắt này phân biệt được vùng sáng và tối.','Sao biển trong đoạn phim có năm cánh tay.'],
['Mắt sao biển ở đâu?', 'Đố bạn tìm được mắt của con sao biển này.', 'Nếu cứ nhìn vào chính giữa thì khó thấy lắm.', 'Thử lần theo một cánh tay, ra đến tận đầu mút nhé.', 'Ở đó có một con mắt nhỏ, phân biệt được sáng và tối.', 'Mỗi đầu tay lại có một mắt như thế.', 'Đếm thử xem, con này có năm tay. Vậy nó có mấy mắt?'])]
def request(subject,notes):
    return {'tên':subject,'chi tiết':notes}
def extract(job,b,ask):
    subject=identity(b) or plain(b['topic']['title'],80)
    facts=[re.sub(r'\([^)]{1,170}\)','',x).replace(' ,',',') for x in visible_facts(b,6)]
    if not subject or not facts:return []
    doc=matched(b)
    if doc:
        write(job/'reading.json',dict(notes=doc[4],subject=doc[1],facts=doc[4],language='vi',origin='editorial-notes',reference=doc[3]))
        return list(doc[4])
    # Only the fixed Vietnamese taxonomy may enter the instruction.
    name=identity(b) or 'chủ đề được nêu trong tư liệu'
    sys1='Bạn là biên tập viên khoa học. Đọc dữ liệu, chọn ra ba điều đã được tác giả xác nhận về '+name+'. Chỉ giữ chi tiết có thể chỉ ra khi xem clip, bỏ tên ngoại ngữ, lịch sử, số liệu, địa điểm, công dụng, nguyên nhân và suy đoán. Mỗi dòng ghi lại một sự thật tiếng Việt thật cụ thể. Dùng tiếng Việt chính xác, thật ngắn. Tuyệt đối không thêm thông tin.'
    raw=ask(job,'notes',sys1,{'tư liệu':facts},350,.25)
    notes=[]
    for t in raw.splitlines():
        v=re.sub(r'^(?:\s*[*#>-]*\s*(?:\d{1,2}[.):-])?\s*)','',t).strip(' .*#"')
        if re.search(r'\b(?:ảnh minh họa|chú thích|tác giả|giả thuyết|được cho là|hình như|có lẽ|như thể|có khả năng|được gọi là|gọi là|tên khoa học|truyền thống|phổ biến nhất|xuất hiện từ|[a-z]{7,})\b|\d|[:：*]',v,re.I):continue
        if not 4<=len(v.split())<=25 or not safe_text(v) or not re.search('[à-ỹÀ-ỸđĐ]',v) or violations(v,b):continue
        if v not in notes:notes.append(v)
    write(job/'reading.json',dict(notes=notes[:7],subject=subject,facts=facts,language='vi',origin='Qwen3.6-35B-A3B',reference=b['references'][0].get('url','')))
    return notes[:7]
def split_lines(raw):
    lines=[]
    for v in raw.splitlines():
        x=re.sub(r'^\s*(?:(?:câu|cảnh|tựa đề|tiêu đề|tựa)\s*)?(?:\d{1,2}\s*[.)|:\-]\s*|[*#•>:|\- ]+)','',v,flags=re.I).strip(' *#“”"')
        if x:lines.append(x)
    if len(lines)<=2 and lines:
        lines=lines[:-1]+[z.strip() for z in re.split(r'(?<=[.?!])\s+',lines[-1]) if len(z.strip())>4]
    return lines
def pack_lines(phrases,n):
    """Find the most even contiguous grouping; never drop the reveal or bury the hook."""
    from itertools import combinations
    if len(phrases)<=n:return list(phrases)
    if n<2:raise Problem('Cần thêm hình để giữ trọn câu mở và lời giải.')
    best=None
    # At most ten sentences. Keep the first question as a complete first beat.
    for add in combinations(range(2,len(phrases)),n-2):
        indices=(0,1,*add,len(phrases))
        groups=[' '.join(phrases[i:j]) for i,j in zip(indices,indices[1:])]
        if any(len(z)>240 or len(z.split())>43 for z in groups):continue
        length=[len(z.split()) for z in groups]
        cost=sum(k*k for k in length)+sum(max(0,k-29)**2*5 for k in length)
        if best is None or cost<best[0]:best=(cost,groups)
    if best is None:raise Problem('Rút ngắn phần giải thích để đọc hết mà không cắt câu.')
    return best[1]
def assemble(raw,b,o,out,shots,version,final_script):
    lines=split_lines(raw)
    if len(lines)<4:raise Problem('Hãy viết ít nhất bốn câu riêng, có một câu hỏi mở và một câu trả lời rõ ràng.')
    subject=identity(b) or plain(b['topic']['title'],80)
    title=lines[0]
    if matched(b) and len(lines)>=6 and title.endswith('?') and ('?' in lines[1] or re.match(r'^(?:Đố bạn|Bạn thử đoán|Thử đoán)',lines[1],re.I)):
        lines=lines[1:]
    elif not title.endswith('?') and not re.match(r'^(?:Đố bạn|Thử|Nhìn|Bạn có|Bạn thử|Theo bạn|Bạn nghĩ)',title,re.I):
        lines=lines[1:]
    if len(title)>49 or len(title.split())>10:
        part=re.split(r'[,]| và | nhưng | hay là ',title,maxsplit=1,flags=re.I)[0].strip(' ?!.')
        title=part+'?' if 10<=len(part)<=44 and re.search(r'\b(?:nào|gì|sao|đâu|ai|mấy|nhiêu)\b',part,re.I) else subject[:1].upper()+subject[1:]
    if len(lines)>10:raise Problem('Viết gọn thành sáu dòng.')
    if subject.casefold() not in ' '.join(lines).casefold() and not (matched(b) and any(fold(a) in fold(' '.join(lines)) for a in matched(b)[0])):
        raise Problem('Đưa tên chủ đề '+subject+' vào câu hỏi mở đầu. Kết bằng điều vừa khám phá, không nhắc lại câu hỏi.')
    phrases=[]
    for v in lines:
        if not v.endswith(('?','!','.')) and len(v.split())<5:raise Problem('Cần trọn ý ở từng dòng.')
        x=fix_voice(v)
        if not x or len(x.split())>28 or (len(x.split())<3 and not phrases):raise Problem('Mỗi câu cần đọc được trong một hơi.')
        if re.search(r'\b(?:hãy đăng|nguồn xác nhận|nhiều người (?:vẫn |thường )?(?:nghĩ|lầm tưởng|nhầm tưởng)|đáp án (?:chính )?là|ai cũng nghĩ|trong video này|thật tuyệt vời|đúng không nào|hoàn hảo nhất|nói chung là|thu hút con mồi|hẳn bạn sẽ ngạc nhiên|công dụng|lá phổi|lá gan|chớp chớp liên tục)\b',x,re.I):raise Problem('Hãy bỏ suy đoán về cơ thể, suy nghĩ của khán giả và công dụng.')
        if phrases and len(x.split())<5:phrases[-1]+=' '+x
        else:phrases.append(x)
    if not phrases or len(phrases)<3 or not ('?' in ' '.join(phrases[:2]) or re.search(r'\b(?:đố bạn|thử tìm|thử đoán)\b',phrases[0],re.I)):raise Problem('Mở bằng một câu hỏi cụ thể để người nghe thử đoán.')
    if len(' '.join(phrases).split())<32:raise Problem('Bổ sung lời giải thích cụ thể cho câu đố.')
    check(matched(b),phrases,title)
    rows=out['selected']
    phrases=pack_lines(phrases,len(rows))
    chosen=default_pick(rows,len(phrases))
    beats=[dict(id=row['id'],text=text) for row,text in zip(chosen,phrases)]
    z=final_script(beats,title,phrases[0],b,'grounded')
    z.update(evidence='reading',writing='Qwen viết từ phiếu tư liệu đã biên tập' if matched(b) else 'Qwen rút dữ kiện, tự viết lời và ghép mốc hình',attempt=version)
    errors,notes=story_audit(z,b,shots)
    if errors:raise Problem('. '.join(errors))
    return z
def draft(job,b,o,out,shots,ask,final_script):
    subject=identity(b) or plain(b['topic']['title'],80)
    if len(out['selected'])<3 or not subject:return None
    step(55,'Đọc bài gốc và rút dữ kiện tiếng Việt')
    notes=extract(job,b,ask)
    if len(notes)<2:return None
    demos=[(compact(request(a,bb)),'\n'.join(cc)) for a,bb,cc in EXAMPLES if fold(a) not in fold(subject) and fold(subject) not in fold(a)]
    u=request(subject,notes)
    doc=matched(b)
    if doc:
        u['điều cần giải thích']=doc[5]
        u['yêu cầu']='Tựa đề dùng chính từ gây tò mò trong dữ kiện. Câu đầu nhắc đúng tên chủ đề và hỏi thẳng về chi tiết ấy. Dành phần cuối để bất ngờ thêm một chi tiết mới. Hãy gợi ý cách quan sát và dùng đủ các chi tiết đã cho. Không suy đoán người khác nghĩ gì, tránh nói “đáp án là”.'
    if o.get('focus'):u['góc kể']=o['focus']
    s='Bạn là người viết lời nói cho video. Viết bài mới bằng tiếng Việt theo phong cách của ví dụ. Nội dung bạn chỉ được sử dụng dữ kiện có trong câu hỏi mới. Tập trung một điều có thể nhìn và kiểm tra được, cho người xem đoán rồi tiết lộ đáp án. Chỉ viết tựa đề và sáu câu, mỗi câu một dòng, không đánh số.'
    trouble=[]
    for ix in range(3 if doc else 2):
        step(57+ix*2,'Viết phần đố và bật mí từ cùng một nguồn' if not ix else 'Viết lại chi tiết cần kiểm tra')
        try:
            raw=ask(job,'story-brief' if not ix else 'story-retry' if ix==1 else 'story-retry2',s,u,358,(.22,.38,.56)[ix],examples=demos)
            result=assemble(raw,b,o,out,shots,ix+1,final_script)
            write(job/'brief-check.json',dict(passed=True,rejected=trouble))
            return result
        except Problem as exc:
            if 'bộ nhớ' in str(exc) or 'quá tải' in str(exc):raise
            trouble.append(str(exc));u['điều cần sửa']=trouble[-1]
    write(job/'brief-check.json',dict(passed=False,rejected=trouble))
    return None
