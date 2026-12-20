"""Small hard checks shared by the writer and the last export gate."""
from __future__ import annotations
import re,unicodedata
def words(s):
    return re.findall(r'[^\W_]+',unicodedata.normalize('NFC',s.casefold()))
def repeated_choice(s):
    ws=words(s)
    for i,word in enumerate(ws):
        if word not in {'hay','hoặc'}:continue
        for n in range(1,min(5,i,len(ws)-i-1)+1):
            if ws[i-n:i]==ws[i+1:i+n+1] and ws[i+1:i+n+1] not in (['có'],['đi'],['cá'],['còn'],['của'],['là'],['có','thể']):
                # "bơi ngửa hay ngửa", but not "to hay to hơn" or "ngửa hay ngửa mặt".
                tail=ws[i+n+1:]
                if not tail or (tail[0] in ('vậy','đấy','nhỉ','hả','nào','thế','ạ','đây','không') and len(tail)<=3):
                    return True
    return False
def same_question(a,b):
    if '?' not in a or '?' not in b:return False
    stop=set('đố mình thử bạn vậy xem này một con tìm hãy có không đoán hả được mà như theo hay kia nào thế nè nhé thì của cái là đâu lại'.split())
    x,y=[{w for w in words(z) if w not in stop} for z in (a,b)]
    return bool(len(x)>=2 and len(y)>=2 and len(x&y)/max(len(x),len(y))>=.8)
MARINE={
    'sứa':r'jell(?:y|ies|yfish)|medusa|medusae|cnidarian',
    'bạch tuộc':r'octop(?:us|uses|i|od|ods)',
    'mực':r'squid|squids|cuttlefish',
    'cá mập':r'sharks?',
    'cá voi':r'whales?|orcas?',
    'cá sấu':r'crocodiles?|alligators?',
    'sao biển':r'starfish|sea stars?',
    'rùa':r'turtles?',
    'tôm':r'shrimps?|prawns?|lobsters?',
    'con cua':r'crabs?|decapods?',
    'cá chình':r'eels?',
}
def conflicting_species(raw,b):
    source=' '.join([b.get('context',''),*[a.get('name','')+' '+a.get('caption','') for a in b.get('assets',[])],*[q.get('title','')+' '+' '.join(q.get('facts',[])) for q in b.get('references',[])]])
    if not any(re.search(r'\b(?:'+v+r')\b',source,re.I) for v in MARINE.values()):return []
    return [k for k,v in MARINE.items() if re.search(r'\b'+k+r'\b',raw,re.I) and not re.search(r'\b(?:'+v+r'|'+k+r')\b',source,re.I)]
def local_issues(lines,b):
    if b.get('method')!='local' or b.get('kind')!='story':return []
    copy=' '.join(lines);problems=[]
    if re.search(r'\b(?:đồ giả|ăn gian|lừa đảo|lừa khách|gian lận|hàng giả|hàng nhái|hàng kém chất lượng|giả hay thật|chặt chém|đầu độc|ăn cắp|bán đồ ôi|bán đồ thiu)\b',copy,re.I):
        problems.append('Không thể kết luận sai phạm từ hình và lời thoại nhận dạng tự động')
    if re.search(r'\b(?:giảm (?:cân|mỡ|đường huyết)|đốt mỡ|chữa (?:bệnh|khỏi)|điều trị|giải độc|thải độc|ngăn ngừa|chống ung thư|bổ sung chất xơ|tăng đề kháng|tốt cho sức khỏe|hạ huyết áp)\b',copy,re.I):
        problems.append('Bỏ khẳng định sức khỏe ngoài phạm vi đoạn phim')
    return problems
def repeated_start(lines):
    # Check runs within a voice-over, excluding quotes and ordinary A/B contrasts.
    first=[words(t)[:2] for t in lines]
    for n in (1,2):
        size=4 if n==1 else 3
        for i in range(len(first)-size+1):
            group=first[i:i+size]
            if all(len(x)>=n and x[:n]==group[0][:n] for x in group):
                return ' '.join(group[0][:n])
    return ''

def expedition_issues(lines,title,context):
    """Keep uncertainty, direction and scope even when the reader accepts the draft."""
    raw=' '.join([title,*lines]).casefold()
    src=context.casefold();issues=[]
    if 'left eye is at least twice the diameter of the right eye' in src:
        if re.search(r'\b(?:mực (?:chỉ có |có )?một mắt|chột mắt|mất một mắt|mắt (?:bên )?phải (?:có kích thước |có đường kính |thì )?(?:lớn|to|gấp)|mắt trái (?:thì )?(?:nhỏ|bé) hơn|tất cả (?:các )?(?:loài )?mực|mọi loài mực|mặt nước|bên dưới đáy biển|chôn mình|lẩn trốn|nhìn trong bóng tối|nhìn rõ hơn|thị lực|tầm nhìn|thị giác|tìm đường|mắt thứ ba|mắt nằm bên (?:phải|trái) màn hình)\b',raw):
            issues.append('Bài nói về hai mắt khác cỡ trong một họ mực, không giải thích thị lực hoặc hướng trên màn hình.')
        for line in (title,*lines):
            line=line.casefold()
            if re.search(r'\b(?:gấp|lần rưỡi|gần đôi|to hơn hai lần|gấp đôi)\b',line) and 'mắt' in line:
                if not (re.search(r'\b(?:họ|loài|nhóm) mực\b',line) and re.search(r'\bđường kính (?:của )?mắt (?:bên )?trái\b.{0,30}\b(?:ít nhất|tối thiểu) (?:là )?gấp (?:đôi|hai lần|2 lần) (?:so với )?(?:đường kính (?:của )?)?mắt (?:bên )?phải\b',line)):
                    issues.append('Giữ đúng phạm vi họ mực, đường kính mắt trái ít nhất gấp đôi đường kính mắt phải.')
            if 'nhón chân' in line and not re.search(r'\b(?:như|trông|tựa|có vẻ|cảm giác|tưởng)\b',line):
                issues.append('Nhón chân là một liên tưởng của người quan sát.')
    if 'scale worm' in src and 'thought to maintain' in src:
        for line in lines:
            if re.search(r'\bgiun\b.*\b(?:lấy|trộm|cướp|chôm|ăn vụng|giành)\b',line,re.I) and not re.search(r'\b(?:có thể|giả thuyết|phỏng đoán|cho rằng|nghi ngờ|dự đoán|đoán)\b',line,re.I):
                issues.append('Chuyện giun lấy thức ăn của sao biển mới là một giả thuyết.')
        if re.search(r'\b(?:hợp tác|giúp nhau|chung sức|chia (?:sẻ|nhau)|đôi bạn|cùng săn|làm việc cùng nhau)\b',raw):
            issues.append('Không có bằng chứng hai loài cùng kiếm ăn hay chia sẻ.')
    if 'carrying fertilized eggs externally' in src and re.search(r'\b(?:trong (?:bụng|cơ thể)|trên (?:lưng|bụng)|trứng chưa thụ tinh|chưa được thụ tinh)\b',raw):
        issues.append('Tôm mang trứng đã thụ tinh ở bên ngoài, dưới bụng.')
    if 'small amphipods' in src and re.search(r'\b(?:cua con|tôm con|cá nhỏ|cá con|chia sẻ|để dành|cố ý|giành nhau|bắt được một con cua|bắt con cua)\b',raw):
        issues.append('Cua làm rơi mẩu tôm và giáp xác nhỏ ăn phần rơi xuống, chưa rõ chủ ý.')
    if 'actual function of these is unknown' in src and 'white spots' in src:
        if re.search(r'\b(?:để nhìn|thu ánh sáng|giúp chúng|giúp nó|phát sáng)\b',raw) and not re.search(r'\b(?:có thể|phỏng đoán|giả thuyết)\b',raw):
            issues.append('Công dụng của các chấm trắng vẫn chưa được xác định.')
    return list(dict.fromkeys(issues))

def issue_list(s,b):
    if b.get('kind')=='threads' or s.get('edited') or s.get('guided'):return []
    lines=[v.get('text','') for v in s.get('beats',[])]
    title=s.get('title','');raw=' '.join([title,*lines]).casefold();issues=[]
    if any(repeated_choice(t) for t in [title,*lines]):issues.append('Hai phương án của câu hỏi trùng nhau')
    if len(lines)>=2 and same_question(*lines[:2]):issues.append('Hỏi trùng hai lần ở đầu, chỉ giữ một câu hỏi')
    if b.get('method') in ('commons','film','ocean','local'):
        opener=repeated_start([v.get('text','') for v in s.get('beats',[]) if not v.get('quoted')])
        if opener:issues.append('Nhiều câu liền mở bằng “'+opener+'”. Đổi cách vào câu, thêm một nhận xét riêng và một lời mách nhìn vào đâu.')
    issues+=local_issues([title,*lines],b)
    if b.get('method')=='ocean':
        if re.search(r'\b(?:chúng (?:tôi|mình|tớ)|tụi (?:tôi|mình)|(?:mình|tôi|tớ) (?:đã |vừa |từng )?(?:gặp|lặn|bắt gặp|tham gia|quay được|thám hiểm|tìm thấy|nhìn thấy tận mắt))\b',raw):
            issues.append('Bạn là người xem phim. Dùng “đoàn thám hiểm” cho người đã quay.')
        if re.search(r'\b(?:tận mắt|chứng kiến trực tiếp|hướng lên trời|con lớn nhất|kích cỡ bằng|(?:to|lớn|rộng|nhỏ) (?:bằng|như) (?:chiếc |cái |một )?(?:đĩa|ô|dù|bát|xe|nồi|bàn|bóng))\b',raw):
            issues.append('Bỏ so sánh kích thước và khẳng định chứng kiến trực tiếp ngoài nguồn')
        if re.search(r'\b(?:mình|tôi|tớ) (?:được |đã |mới |vừa |từng |lại |vẫn |còn )*(?:đi lặn|lặn|đi thám hiểm|chạm trán|đi cùng đoàn|quay phim|ghi hình|phát hiện ra|bắt được)\b',raw):
            issues.append('Chỉ đoàn thám hiểm trực tiếp lặn và ghi hình.')
        if re.search(r'\b(?:lớn nhất thế giới|từ trước tới nay|kỷ lục hiện (?:nay|tại)|cho đến ngày nay|(?:đến|tới) (?:thời điểm )?(?:hiện tại|hôm nay|bây giờ|hiện nay)|sâu nhất hiện nay|kỷ lục (?:mới nhất|thế giới))\b',raw):
            issues.append('Nguồn cũ chỉ cho phép ghi nhận ở thời điểm viết bài.')
        issues+=expedition_issues(lines,title,b.get('context','')+' '+' '.join(a.get('caption','') for a in b.get('assets',[])))
        wrong=conflicting_species(raw,b)
        if wrong:issues.append('Tên loài chỉ xuất hiện trong dự đoán hình, không có ở tài liệu gốc · '+', '.join(wrong))
        if len(lines)>3 and (same_question(lines[0],lines[-1]) or same_question(lines[1],lines[-1])):
            issues.append('Kết lặp câu mở, cần lời giải cụ thể')
        if re.search(r'\b(?:trên bản đồ|tấm bản đồ)\b',raw) and not re.search(r'\bmap\b',b.get('context',''),re.I):
            issues.append('Không có bản đồ trong nguồn')
        if re.search(r'\bbigfin squid\b',b.get('context',''),re.I) and re.search(r'\bmực (?:ống )?(?:khổng lồ|chân to|khổng lồ biển sâu|to lớn)\b',raw):
            issues.append('Bigfin squid là mực vây to, khác với mực khổng lồ')
        if re.search(r'\bbigfin squid\b',b.get('context',''),re.I):
            if re.search(r'\b(?:chục|mười hai|một tá|12) lần\b',raw) and not (re.search(r'\b(?:bài viết|lúc viết|khi viết|khi đó|lúc đó|tới thời điểm|vào thời điểm|ghi chép|bấy giờ|ngày ấy|lúc ấy|lúc được ghi hình)\b',raw) and re.search(r'\b(?:xác nhận|kiểm chứng)\b',raw)):
                issues.append('Ghi rõ khoảng một chục lần được xác nhận tính đến thời điểm bài viết.')
            if re.search(r'\b(?:4[., ]?735|kỷ lục|sâu nhất|hơn bất kỳ)\b',raw) and not re.search(r'\b(?:khi đó|lúc đó|tại thời điểm|khi viết bài|trong bài|bài viết|ngày ấy|lúc bấy giờ)\b',raw):
                issues.append('Chú thích độ sâu kỷ lục ở thời điểm bài viết, hoặc bỏ số kỷ lục.')
            if re.search(r'\b(?:chỉ còn|còn lại|có khoảng|còn khoảng)\s+(?:một chục|mười|mười hai|12)\s+(?:cá thể|con)\b',raw):
                issues.append('Số lần xác nhận quan sát khác số con mực còn sống.')
        if re.search(r'\b(?:oral arms|white balls)\b',b.get('context',''),re.I):
            if re.search(r'\b(?:khổng lồ|siêu to|siêu lớn)\b',raw):issues.append('Dùng số đo của nguồn, đừng phóng đại kích thước sứa.')
            if re.search(r'\b(?:lọt qua|trôi qua|bơi qua|rơi (?:ra|xuống)|thoát ra|chui ra|xuyên qua tán|các quả trứng|trứng sứa|sứa mẹ|đẻ trứng)\b',raw):
                issues.append('Chỉ nhìn thấy những chấm trắng qua tán, chưa biết chúng di chuyển hay là trứng.')
            if re.search(r'\bmiệng (?:của nó )?(?:đang )?(?:hướng|chĩa|quay) (?:thẳng )?lên',raw) and not re.search(r'(?:tay|tua|xúc tu|chi) (?:quanh |ở |gần )?miệng',raw):
                issues.append('Phân biệt các tay quanh miệng và phần miệng')
        if re.search(r'(?i)(?:has not been confirmed|unconfirmed|not yet certain|not yet known|we do not know|may be brooded)',b.get('context','')) and re.search(r'\b(?:đẻ con|ấp trứng|nuôi con|sứa con|con non|con của|trứng của)\b',raw):
            if not re.search(r'\b(?:có thể|chưa xác nhận|chưa rõ|chưa thể|chưa được|nghi ngờ|khả năng|giả thuyết|chưa biết|chưa chắc|vẫn đang tìm hiểu|mới chỉ|đoán rằng)\b',raw):
                issues.append('Giữ nguyên mức chưa chắc chắn của quan sát về con non')
    return list(dict.fromkeys(issues))

