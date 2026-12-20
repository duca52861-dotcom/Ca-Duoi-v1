"""Timed observations for short movement studies, matched to a single verified file.

Each row is a cue, not a narration. The local writer chooses beats, then writes
and checks a new script. The edition cannot attach to a merely similar title.
"""
from __future__ import annotations
from core import fold,plain
import re

SOURCES={
'cast':dict(label='Quăng chài',category='wild',pageid=196772115,author='Nesnad',duration=12.933,
    file='Cast fish net - slow motion - kanagawa japan 2026 3 4.webm',licence='CC BY 4.0',
    aliases=('quăng chài','quăng lưới','thả chài','thả lưới','chài cá','bắt cá','cast net','cast fishing net','đánh chài'),
    size=5120932,sha1='6e1d0620680d118d7ba2a3da0d0050d63dad479d',
    sha256='a46709411c981f0ad3b64107c5437affc810083a91dfaa6a059f7040513209e2',
    source='Một người quăng chài ở Kanagawa, Nhật Bản. Đoạn quay chậm chỉ ghi lại lúc tung chài và mặt nước ngay sau đó.',
    angle='Hai mép lưới có chạm nước cùng lúc không? Để ý một bên mép lưới đã chạm nước khi bên kia vẫn còn ở trên không.',
    bounds='Gọi là chài hoặc lưới. Chỉ nói về hai mép và vệt nước. Không nói về cá hay thu lưới. Đừng thêm hướng trái phải, nguyên nhân hay kỹ thuật.',
    observations=[
      (.84,'Lưới còn túm gọn trên tay người đứng sát bờ.',5),
      (2.25,'Người quăng chài xoay người, vung lưới ra trước.',3),
      (3.68,'Lưới đang xòe trên không, một bên thấp, một bên cao.',5),
      (5.28,'Một mép lưới đã chạm nước, mép bên kia vẫn ở trên không.',5),
      (6.53,'Đầu lưới còn lại hạ dần xuống.',3),
      (7.61,'Bên còn lại cũng chạm nước, bọt nước bắn lên.',4),
      (9.86,'Chỉ còn một vòng gợn trên mặt nước, lưới đã chìm xuống.',5)]),
'wonton':dict(label='Gói hoành thánh',category='food',pageid=31613371,author='Popo le Chien',duration=15.073,
    file='Preparation wonton.webm',licence='CC0 1.0',
    aliases=('hoành thánh','gói hoành thánh','vằn thắn','gói vằn thắn','sủi cảo hoành thánh','wonton','wontons'),
    size=2171940,sha1='027e2ecccf5831c550554de5268b3eb5f3363eea',
    sha256='ecd5fec5035f479a0cc1306f9f2f2b31460c8b5b2d62f96772661f9e73dc3b0d',
    source='Cảnh gói hoành thánh ở Hồng Kông. Một tay giữ lá vỏ, tay còn lại cầm dụng cụ lấy nhân. Có một khay ở phía sau.',
    angle='Tay nào khép miệng hoành thánh khi tay kia vẫn đang cầm que? Chú ý các ngón tay giữ lá vỏ khi gói.',
    bounds='Gọi dụng cụ là que. Chỉ nói về tay, vỏ, nhân và khay. Không đoán thành phần, hương vị, tay trái hay phải. Không có cảnh nấu.',
    observations=[
      (.88,'Một tay cầm lá vỏ, tay kia cầm que.',5),
      (1.8,'Que được đưa sang đĩa nhân.',3),
      (3.06,'Tay cầm que đưa nhân lên lá vỏ đang nằm trong bàn tay kia.',5),
      (4.39,'Các mép lá vỏ bắt đầu chụm lại trong tay.',3),
      (5.82,'Tay giữ lá vỏ co các ngón lại quanh phần nhân.',5),
      (7.41,'Tay cầm que vẫn giữ que, tay giữ vỏ khép lại thành một gói nhỏ.',5),
      (9.53,'Tay vừa khép vỏ đặt chiếc hoành thánh vào khay phía sau.',5),
      (11.67,'Tay lấy thêm một lá vỏ.',4),
      (13.57,'Tay cầm que lại đưa que về đĩa nhân.',3)]),
'heron':dict(label='Diệc bắt cá',category='wild',pageid=147951074,author='Lucastphotography',duration=57.8,
    file='Great Blue Heron Catching Fish at Colonel Samuel Smith Park.webm',licence='CC BY 4.0',
    aliases=('diệc bắt cá','con diệc bắt cá','chim diệc bắt cá','diệc xanh','diệc xanh lớn','great blue heron','diệc','chim diệc'),
    size=16130503,sha1='c3907167df2e5cc7821c91ec9a9b25c953c82823',
    sha256='beff46989d03d5b3e652a9f43389d0f99008820216d08f3646efbff7f73c1fd6',
    source='Tác giả Lucastphotography quay một con diệc xanh lớn ở công viên Colonel Samuel Smith. Nó dang cánh hai lần, một lần lúc lao xuống nước, lần sau lúc bay lên.',
    angle='Lần đầu con diệc dang cánh, bạn có nghĩ nó sắp bay lên? So hướng chuyển động ở hai lần dang cánh. Giữ câu trả lời thứ hai tới đoạn cuối.',
    bounds='Chỉ so hai lần dang cánh của con diệc. Lần đầu lao xuống, lần sau bay lên. Tránh đoán ý định, cách săn mồi, con cá trong mỏ, ăn hay nuốt. Không thêm kiến thức bên ngoài.',
    observations=[
      (.95,'Con diệc đứng trên mặt nước nông, cổ còn dựng lên.',5),
      (4.18,'Cổ nó vươn dài về phía trước.',3),
      (8.02,'Con diệc hạ thấp mình, mỏ gần chạm mặt nước.',4),
      (10.65,'Đôi cánh bật mở, thân diệc lại lao xuống nước.',5),
      (15.32,'Đầu và cổ chìm hẳn dưới nước. Chỉ thấy phần lưng nổi lên.',5),
      (21.58,'Đầu con diệc vừa nhô lên khỏi mặt nước.',4),
      (26.35,'Con diệc ở thấp sát mặt nước, nhìn về phía ống kính.',3),
      (31.33,'Con diệc nhô đầu lên, lại dang hai cánh phía trên mặt nước.',4),
      (35.57,'Lần này khi đập cánh, nó nhấc mình lên khỏi mặt nước.',5),
      (40.36,'Đôi chân rời nước, con diệc bay qua một cành cây.',3),
      (45.55,'Con diệc bay về phía bờ cây sau khi đã nhấc mình lên.',5),
      (52.64,'Đôi cánh khép lại gần bờ cây.',2)])
}
def find(q):
    key=fold(plain(q,96))
    return next((d for d in SOURCES.values() if key in {fold(x) for x in d['aliases']}),None)

def note_for(assets):
    if len(assets)==1:
        return next((d for d in SOURCES.values() if d['sha256']==assets[0].get('sha256')),None)

def framing(doc,c):
    t=c['anchor']
    if doc is SOURCES['cast']:
        center,height=(.546,1334) if c['end']<3.1 else (.589,950) if c['start']<7.8 else (.604,964)
    elif doc is SOURCES['wonton']:
        center,height=(.332,1710) if c['end']<8 else (.394,1390)
    elif doc is SOURCES['heron']:
        if c['end']<=9.9:center,height=.533,1750
        elif c['start']<12.3:center,height=.551,1190
        elif c['end']<30.2:center,height=.645,1540
        elif c['end']<39:center,height=.579,818
        elif c['start']<45:center,height=.502,804
        else:center,height=.501,1150
    else:return {}
    return dict(framed=False,guard='kitchen' if doc['category']=='food' else 'motion',
                tracking=[center,center],cropHeight=height)

def assess(s,b):
    if not b.get('actionStudy') or s.get('edited'):return []
    d=note_for(b.get('assets',[]))
    if not d:return ['Chưa đối chiếu được tư liệu với bản đã xem.']
    beats=s.get('beats',[])
    if len(beats)<4:return ['Cần ít nhất bốn câu, mỗi câu gắn với một chuyển biến trong cảnh.']
    issues=[]
    if any(a['id']>=z['id'] for a,z in zip(beats,beats[1:])):issues.append('Giữ thứ tự động tác từ đầu tới cuối.')
    lines=[x['text'].lower() for x in beats]
    all_text=s['title'].lower()+' '+' '.join(lines);body=' '.join(lines)
    if '?' not in lines[0] or len(lines[0].split())>20:issues.append('Mở bằng một câu hỏi ngắn về động tác chính.')
    if re.search(r'\b(?:tuyệt vời|ngoạn mục|điêu luyện|khéo léo|bậc thầy|bí mật|bí quyết|hoàn hảo|ảo thuật|lợi nhuận|đảm bảo|giá tiền|triệu|mỗi giây|chính xác|trí tuệ|đắc ý)\b|\d',all_text):
        issues.append('Bỏ lời khen, con số và suy đoán ngoài cảnh.')
    if re.search(r'\b(?:mình|tôi) (?:cũng |vẫn )?(?:(?:đang|đã|vừa|tự tay) )?(?:gói|đặt|nhào|khép|cầm|vung|quăng|giăng|thả|chụm|nặn|nhấc|bắt|lặn|gấp|dùng que|lấy nhân)\b',body):
        issues.append('Mình là người xem. Chỉ xưng mình khi kể một nhận xét, đừng nhận đã làm động tác trong cảnh.')
    if any(re.search(r'\b(?:trên mặt|khỏi mặt|dưới mặt|sát mặt|bên kia còn|trên|dưới|thì|vẫn|trong khi|nhưng|đang|xong rồi)[.?!]$',x) for x in lines):
        issues.append('Viết trọn cụm từ và câu kết. Nếu nói mặt nước phải có đủ cả hai chữ.')
    if any(re.search(r'\b(?:bóng đỏ|bóng vàng|hai quả bóng|chỗ cát lõm|cú thả bóng)\b',x) for x in lines):
        issues.append('Bỏ chi tiết lẫn từ ví dụ.')
    if len(lines)>=5 and not re.search(r'\b(?:mình|tôi|để ý|hóa ra|hoá ra|cứ tưởng|thử nhìn|cứ nghĩ)\b',body):
        issues.append('Mô tả còn giống danh sách động tác. Cần một nhận xét riêng gắn với câu hỏi đầu.')
    if d is SOURCES['cast']:
        if re.search(r'\b(?:cá|mồi|kéo lên|thu lưới|thu chài|chì|sức gió|dòng chảy|bên trái|bên phải|mẻ lưới đầy|bay lên trời|nửa vòng tròn|hình vuông)\b',all_text):
            issues.append(d['bounds'])
        if (re.search(r'\b(?:nước cuốn|bên kia kia|túm chặt|mắc vào|trôi dạt|vẫn đứng đó)\b',body)
            or any(re.search(r'\b(?:cả hai|hai (?:bên |đầu |mép )?(?:lưới|chài)|chúng).{0,45}(?:cùng(?: một)? lúc|đồng thời)',x)
                   and not re.search(r'\b(?:không|chưa|tưởng|nghĩ|đoán|liệu)\b|\?',x) for x in lines)):
            issues.append('Hai mép chạm nước lệch nhau. Không có cảnh nước cuốn lưới đi.')
        if not re.search(r'\b(?:mép|bên|đầu|phần)\b',body) or 'nước' not in body or not re.search(r'chưa|trên (?:không|cao)|vẫn|còn|trước|sau|lệch',body):
            issues.append('Cần so lúc một mép đã chạm nước nhưng bên kia còn ở trên không.')
    elif d is SOURCES['wonton']:
        if re.search(r'\b(?:thịt|tôm|cua|rau|thìa|muỗng|đũa|xào|giòn|mềm|chiên|luộc|nấu|chín|hấp|dầu|tay trái|tay phải|mắm|ngon|mùi|thơm|bột mì|nước dùng|tốc độ|tay không|không cần dùng tay)\b',all_text):
            issues.append(d['bounds'])
        if re.search(r'\bhai tay.{0,42}\bai (?:đang |vẫn )?cầm que\b|\btay (?:bên |phía )?(?:trên|dưới)\b',body):
            issues.append('Hỏi tay nào gói khi tay còn lại cầm que. Phân biệt theo vật đang cầm.')
        if re.search(r'\bmón (?:này|ấy) có hai tay|\b(?:tay|ngón tay).{0,25}là (?:người|kẻ)|\btay kia.{0,18}tay kia\b|tay cầm que (?:kia |này |đó )?vẫn (?:cầm|giữ) (?:chặt )?que',body):
            issues.append('Bàn tay có thể khép lại. Tránh gọi bàn tay là người hoặc lặp tay kia.')
        if 'hoành thánh' not in body or not re.search(r'(?:tay |ngón tay |bàn tay )(?:đang |cầm |nắm |vừa |đỡ |giữ |có |còn )?(?:lấy |lá |phần |miếng )?vỏ|tay (?:cầm|giữ|đỡ|gói) (?:lá |miếng )?bánh|chính (?:bàn )?tay (?:này|đó)|tay (?:nâng|giữ|đỡ) lá|trong lòng bàn tay', ' '.join(lines[1:])):
            issues.append('Nói rõ chính bàn tay giữ vỏ khép hoành thánh. Tránh chỉ nói tay kia.')
        if 'tay' not in body or 'que' not in body or not re.search(r'khép|túm|gói|chụm|bóp|gập|gấp|níu',body):issues.append('Chỉ ra tay giữ que, tay giữ vỏ và động tác khép vỏ.')
    elif d is SOURCES['heron']:
        if re.search(r'\b(?:cá|nuốt|tóm|săn|bắt mồi|miếng mồi|trúng|thất bại|ăn|trượt|chim cò|con cò|cố ý|tấn công|thở|nghỉ ngơi|thăng bằng|dọa|định bay)\b',all_text):
            issues.append(d['bounds'])
        if any(re.search(r'cánh.{0,44}(?:dưới (?:mặt )?nước|ngập trong nước)|(?:dưới (?:mặt )?nước|ngập trong nước).{0,40}cánh',s) and not re.search(r'(?:đầu|cổ) (?:chìm|ngụp)',s) for s in lines):
            issues.append('Cánh dang ở trên mặt nước. Chỉ đầu và cổ chìm hẳn.')
        if 'diệc' not in body or 'cánh' not in body or not re.search(r'chìm|cắm|xuống|chúi',body) or not re.search(r'nhấc|vút|bay|rời|lên khỏi',' '.join(lines[-3:])):
            issues.append('So sánh một lần lao xuống với một lần bay lên của con diệc.')
    return list(dict.fromkeys(issues))

def writing(doc,rows,focus):
    n=len(rows)
    system=('Bạn đang xem một đoạn phim và bình luận bằng tiếng Việt. Viết như đang chỉ một chi tiết dễ bỏ lỡ cho bạn ngồi cạnh. '
        'Câu mở là một câu hỏi trực tiếp, ngắn. Dẫn đến chỗ người xem có thể nhầm rồi giải đáp bằng hình. '
        'Chỉ viết lời đọc đúng mỗi thời điểm. Thay đổi nhịp giữa các câu, có một nhận xét xưng mình. '
        'Không kể lại lời hướng dẫn. Không thêm kiến thức, nguyên nhân, lời quảng cáo hay lời khen, không phóng đại. '
        'Tựa khác câu đầu. Mỗi dòng khớp một mốc. Từ dùng đơn giản, tự nhiên khi đọc lên.')
    data={'chi tiết cần để ý':focus or doc['angle'],'cảnh theo thứ tự':{str(i):x['fact'] for i,x in enumerate(rows,1)},
        'giới hạn':doc['bounds'],'định dạng':f'Tựa đề ngắn, không có số. Tiếp theo là đúng {n} dòng, dạng số thứ tự | một câu tự nhiên từ tám đến mười bốn tiếng. Câu đầu phải có dấu hỏi. Dừng sau dòng {n}.'}
    # Teach pacing on an unrelated scene. This exercise is never mixed into the
    # real observations or included as a fallback.
    from mind import compact
    example=compact({'chi tiết cần để ý':'Cả hai quả bóng đều có nảy lại không?','cảnh theo thứ tự':
        {'1':'Một bàn tay cầm hai quả bóng.','2':'Cả hai cùng rơi.','3':'Bóng vàng bật lên, bóng đỏ nằm lại trên cát.','4':'Một vết lõm in trên cát bên quả đỏ.'}})
    demo=('Sau cú thả bóng\n1 | Bạn đoán hai quả bóng này có cùng nảy lên không?\n'
          '2 | Mình cứ tưởng thả cùng lúc thì chúng cũng bật lên cùng nhau.\n'
          '3 | Nhưng nhìn quả đỏ kìa, quả vàng bật lên rồi mà nó vẫn nằm im.\n'
          '4 | Để ý chỗ cát lõm xuống xem, quả đỏ vẫn nằm ngay cạnh đấy.')
    system+=' Học cách nói trong mẫu. Đừng đem chi tiết của ví dụ sang cảnh mới. Câu hỏi phải nằm ở dòng 1 sau dấu gạch đứng.'
    if doc is SOURCES['heron']:
        data['điểm chốt']='Câu đầu nhắc đến con diệc. Đừng ngắt cụm mặt nước. Chốt bằng cách so hai hướng ngược nhau. Giữ giọng nói tự nhiên, xưng mình.'
    if doc is SOURCES['wonton']:
        data['điểm chốt']='Nêu tên món, nói rõ hai tay đang làm hai việc khác nhau. Tay giữ vỏ khép các ngón lại, tay cầm que không phải đặt que xuống. Không dùng từ người để chỉ bàn tay. Kết ở lúc đặt hoành thánh vào khay.'
        data['chi tiết cần để ý']=focus or 'Một tay còn cầm que, vậy tay nào gói hoành thánh?'
        data['giọng kể']='Đừng tả lại từng dòng ghi chú. Câu đầu hỏi bạn, câu hai xưng mình và nói điều mình tưởng nhầm. Câu ba rủ nhìn vào chỗ then chốt. Câu bốn giải đáp. Câu năm nói chuyện đặt bánh vào khay.'
        data['chọn từ']='Mỗi câu bắt đầu một cách khác nhau. Gọi tên vật đang cầm thay vì nói tay kia. Tránh nhắc lại chính điều vừa nói.'
        data['cảnh theo thứ tự']={str(i):{.88:'một tay bận cầm que / tay còn lại đỡ lá vỏ',1.8:'lấy nhân',3.06:'nhân trên lá vỏ',4.39:'mép vỏ chụm lại',5.82:'nhìn các ngón đang đỡ lá vỏ',7.41:'chính tay giữ vỏ khép các ngón lại, không cần đặt que xuống',9.53:'cho chiếc vừa gói vào khay',11.67:'chiếc vỏ kế tiếp',13.57:'bắt đầu lấy nhân lần nữa'}[next(t for t,f,_ in doc['observations'] if f==x['fact'])] for i,x in enumerate(rows,1)}
    return system,data,[(example,demo)]

def motion_answer(raw,demo,n,label):
    """Recognize a complete copied example before parsing the current scene.

    Never infer missing words. A truncated or mixed example is a rejected
    response. Preserve the model's raw reply in decisions for inspection.
    """
    from core import Problem
    from editorial import parsed_lines,plain_answer
    title,examples=parsed_lines(demo)
    known=[fold(t) for _,t in examples]
    lines=[v.strip() for v in raw.splitlines() if v.strip()]
    def norm(v):
        # Only ignore the formatting of a line, not its words.
        return fold(re.sub(r'^(?:(?:Cảnh|Câu|ID)\s*)?\[?\d{1,3}\]?(?:\s*\|\s*|[.):–-]\s+|\s+)', '',plain_answer(v),flags=re.I))
    words=[norm(v) for v in lines]
    off=int(bool(words) and words[0]==fold(title))
    copied=bool(known) and words[off:off+len(known)]==known
    if copied:
        pos=off+len(known)
        lines=lines[pos:];words=words[pos:]
        if len(lines) not in (n,n+1):
            raise Problem('Sau đoạn lặp lời mẫu chưa đủ đúng số câu cho cảnh mới.')
    if any(w in known or w==fold(title) for w in words):
        raise Problem('Còn lẫn câu của ví dụ. Chỉ kể tư liệu mới.')
    if len(lines)==n and lines[0].endswith('?') and not any(re.match(r'^\[?\d',v) for v in lines):
        lines=[label]+[f'{j} | {v}' for j,v in enumerate(lines,1)]
    return '\n'.join(lines),copied

def compact_story(brain,b,o,shots):
    """Use the same ordered evidence when a smaller MLX model is writing.

    Keep known observations out of the general stock-photo prompt. Its
    independent-image instructions are wrong for a continuous movement.
    """
    from mind import compact
    from core import write,Problem
    from editorial import pool,default_pick,story_audit,target_count
    from writer import from_script
    doc=note_for(b.get('assets',[]))
    if not doc:return None
    available,noted=pool(b,shots)
    if not noted or len(available)<4:return None
    n=target_count(b,o,available)
    keys=[v for v in available if v['weight']==5]
    if len(keys)>n:keys=default_pick(keys,n)
    extra=default_pick(available,n)
    picked=sorted(sorted(available,key=lambda r:(r in keys,r in extra,r['weight']),reverse=True)[:n],key=lambda v:v['id'])
    outline=dict(selected=picked,source='fieldnotes',focus=o.get('focus',''),title=doc['label'])
    system,data,demos=writing(doc,picked,outline['focus'])
    write(brain.job/'outline-small.json',outline)
    prefix=system+'\n'+'\n'.join('Ví dụ khác '+s+'\n'+v for s,v in demos)+'\nTư liệu mới '
    rejected=[];draft=None;echoes=[]
    for i in range(2):
        if i:
            prefix='Bạn là người xem và kể bằng tiếng Việt. Chỉ viết lời cho tư liệu này, mỗi câu một dòng. Chỉ xưng mình để nói điều đã nghĩ hoặc nhìn thấy. Không nhận mình là người trong cảnh.\nTư liệu mới '
        raw=brain.reply('motion-small-'+str(i+1),prefix+compact(data),160+64*n,temp=.12 if not i else 0)
        try:
            raw,copied=motion_answer(raw,demos[0][1],n,doc['label'])
            if copied:echoes.append(i+1)
            s=from_script(raw,b,outline,'narration' if not i else 'rewrite')
            s.update(model=brain.name,edition=doc['label'],writing='Qwen viết lời theo ghi chú từng mốc của đúng video')
            anchor={x['id']:x for x in picked}
            for beat in s['beats']:
                row=anchor[beat['id']]
                beat.update(sourceEvent='action',supportText=f"Mốc {row['at']:.1f} giây · "+row['fact'])
            draft=s
            issues,notes=story_audit(s,b,shots)
            if issues:raise Problem('. '.join(v.rstrip('.') for v in issues)+'.')
            write(brain.job/'editorial-check.json',dict(model=brain.name,origin='fieldnotes',passed=True,notes=notes,rejected=rejected,examplePrefixes=echoes))
            return s
        except Problem as e:
            rejected.append(str(e))
            data['cần sửa']=str(e)
    write(brain.job/'editorial-check.json',dict(model=brain.name,origin='fieldnotes',passed=False,rejected=rejected,examplePrefixes=echoes))
    if draft:
        draft['needsReview']=True
        return draft
    from angles import recover_edition
    return recover_edition(brain.job,b,o,brain.name)
