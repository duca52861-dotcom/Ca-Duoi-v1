"""Short factual narration for a bounded local context.

A source card is an editorial aid. Every generated sentence is kept unchanged,
linked to its original source and validated, or held for a human to check.
"""
from __future__ import annotations
from core import Problem,plain,fold,re,step,write,read
from mind import safe_text
from editorial import pool,fix_voice
from sea_notes import for_source
from documentary import parse,sources
from amounts import missing
from writer import final_script

demoData=[('cua','Con vật nào đang giữ chiếc vỏ sò',[
 'trên nền cát có một chiếc vỏ sò trắng',
 'vỏ sò nhấc lên rồi di chuyển',
 'con cua bước đi đến đâu thì chiếc vỏ sò đi theo đến đó',
 'con cua giữ chiếc vỏ sò trên lưng']),
 ('sao biển','Vì sao sao biển trông như bò nhanh',[
 'đoàn thám hiểm quay con sao biển bò qua tảng đá',
 'đoàn quay liên tục trong 36 phút',
 'ở tốc độ thật con sao biển bò rất chậm',
 'đoạn phim đã được tua nhanh'])]
outs=['''Chiếc vỏ biết đi
Bạn có thấy thứ gì đang đội cái vỏ sò này không?
Thoạt nhìn mình chỉ thấy một chiếc vỏ trắng trên cát.
Bỗng dưng nó nhấc lên, rồi đi luôn kìa.
Nhìn kỹ nhé, con cua bước đến đâu là chiếc vỏ theo đến đấy.
Hóa ra con cua đang giữ cả chiếc vỏ trên lưng.''','''Tốc độ thật của sao biển
Bạn có thấy con sao biển này bò nhanh lạ thường không?
Đoàn thám hiểm đã quay nó bò qua tảng đá này.
Bạn đoán xem họ quay bao lâu? Tận 36 phút đấy.
Nếu xem ở tốc độ thật, nó chỉ nhích từng chút một thôi.
Mình thấy nó bò nhanh vì đoạn này đã được tua nhanh rồi.''']
def form(item):
    name,topic,lines=item
    return ('Hãy viết lời bình cho phim về '+name+'. Đổi từng gợi ý thành một câu để nói với bạn đang xem cùng. Bắt đầu ngay bằng câu hỏi. Giữ nguyên số thứ tự.\n1 | Hỏi người xem: '+topic+'?\n'+'\n'.join(f'{i} | {v}.' for i,v in enumerate(lines,2)))
def answer(copy):
    return '\n'.join(f'{i} | {v}' for i,v in enumerate(copy.splitlines()[1:],1))
system='Bạn bình luận video bằng tiếng Việt. Mỗi gợi ý viết thành một câu nói tự nhiên, gọn, như đang kể chuyện cho bạn thân. Đầu tiên hỏi, cuối cùng giải đáp. Chỉ trả về 5 dòng, dạng số | lời nói. Bám đúng từng ý. Không đánh tráo các bộ phận, không suy diễn thêm. Giữ số đo, mức độ và các từ chỉ phỏng đoán.'
def concise(item):
    name,topic,lines=item
    return ('Chủ đề phim: '+name+'. Viết câu hỏi mở đầu và bốn câu trả lời bằng giọng trò chuyện. Chỗ nào có số đo phải giữ cả cụm.\n1 | Đố người xem: '+topic+'?\n'+'\n'.join(f'{i} | {v}.' for i,v in enumerate(lines,2)))
def polished(item):
    name,topic,lines=item
    return ('Phim về '+name+'. Viết cho khán giả nghe, mỗi dòng thành một câu tự nhiên. Bắt đầu bằng một câu hỏi ngắn. Giữ chính xác các dữ kiện và tên gọi trong mỗi dòng.\n1 | Hỏi: '+topic+'?\n'+'\n'.join(f'{i} | {v[0].upper()+v[1:]}.' for i,v in enumerate(lines,2)))
system2='Bạn là người dẫn chuyện bằng tiếng Việt. Nói như hai người bạn đang cùng xem một đoạn phim. Mỗi ý kể đúng một câu. Mở bằng một câu hỏi thật ngắn và kết bằng lời giải. Giữ nguyên các cụm từ về khoa học, vị trí, số đo và mức độ phỏng đoán. Đầu ra chỉ có 5 dòng, mỗi dòng giữ nguyên số và dấu | rồi đến lời đọc.'
# One set per idea. Some details are essential to the scientific claim, e.g.
# "at least twice" must never become "exactly twice", regardless of wording.
REQUIRE={
 'squid':('mắt&mực&khác|lạ','đoàn&561 mét&sâu','như|có vẻ|tựa&nhón chân&đáy biển',
          'mắt&một bên to|một bên lớn|kích thước|to nhỏ','họ mực|loài mực&đường kính mắt trái ít nhất gấp đôi đường kính mắt phải'),
 'star':('giun&sao biển','vảy&sao biển&gần|sát|cạnh','nghiên cứu|khoa học&thường&gần|cạnh|sát',
          'sao biển&nước&thức ăn&bắt|lấy','giun&có thể|phỏng đoán&lấy|cướp&thức ăn&sao biển&bắt'),
 'crab':('cua&tôm&ai|con gì|con nào|thứ gì','đoàn&cua&ăn tôm','rơi&mẩu tôm&đáy',
         'thức ăn&khan hiếm|ít ỏi&biển sâu|sâu dưới','giáp xác nhỏ&ăn&tôm&rơi'),
 'shrimp':('bụng&tôm&gì','đoàn&gặp|thấy&không xương sống','hai loại hải quỳ|hai loài hải quỳ',
           'tôm cái&bên ngoài&dưới bụng','trứng đã thụ tinh&hạt'),
 'feeder':('sao biển&tay&đâu|nào','đoàn&quần đảo cook','dinh dưỡng&nghèo|rất ít',
           'sao biển&đang ăn','tay&duỗi|vươn&nước'),
 'flapjack':('bạch tuộc&trắng&gì','hai con bạch tuộc&814 mét&đáy biển','gần|cận&trắng',
             'trắng&tay&đầu','chưa biết|chưa rõ&công dụng|tác dụng|chức năng'),
 'sponge':('bọt biển&lớn|to','2015&hawaii&bọt biển','điều khiển từ xa&ghi hình|quay',
           '2130 mét&sâu','ước tính|khoảng|cỡ&xe&minivan'),
 'red':('sứa đỏ&đèn&gì|nào','sứa đỏ&suốt&lặn','sâu&995 mét','thiết bị lặn&điều khiển từ xa',
        'đèn sương mù&quay|ghi hình'),
 'shark':('cá mập&vây lưng&mấy|bao nhiêu|đếm','khoảng 600 mét&cá mập đực',
          'hơn 2 mét&dài','đa số|hầu hết|phần lớn&hai vây lưng','chỉ&một vây lưng'),
 'jelly':('đốm trắng|chấm trắng&gì|đoán','sứa&gần 30 cm&ngang|rộng',
          'tay quanh miệng&hướng lên&mặt dưới','mặt dưới&trắng tròn',
          'có thể&sứa con&chưa xác nhận|chưa được xác nhận'),
 'glass':('mực&đỏ&giữa&gì|đoán','mực thủy tinh&700 mét&sâu','giữa&đỏ',
          'hai bên&trắng&lưỡi liềm','đỏ&tuyến tiêu hóa'),
 'bigfin':('mực vây to&sao|đặc biệt|đáng chú ý','mực vây to&trưởng thành','2385 mét&sâu',
           'nhiều vùng|phân bố rộng&thế giới','thời điểm bài viết|khi viết bài&xác nhận&khoảng một chục lần'),
}
def checked_lines(raw,sheet,facts):
    rows=[v.strip() for v in raw.strip().splitlines() if v.strip()]
    if len(rows)!=5:raise Problem('Cần một câu hỏi rồi bốn câu bám theo bốn ghi chú.')
    texts=[]
    for i,(line,groups,links) in enumerate(zip(rows,REQUIRE[sheet.tag],sheet.links)):
        match=re.fullmatch(r'([1-5])\s*\|\s*([^|]+)',line)
        if not match or int(match[1])!=i+1:raise Problem('Thứ tự lời đọc chưa khớp với ghi chú.')
        text=match[2].strip()
        if not 4<=len(text.split())<=24 or not safe_text(text) or fix_voice(text)!=text or '...' in text or '…' in text:
            raise Problem('Có câu dở dang, thiếu dấu hoặc lẫn chỉ dẫn.')
        if i==0 and (not text.endswith('?') or len(text.split())>20) or i>0 and (not text.endswith(('.','!')) or '?' in text):
            raise Problem('Chỉ hỏi ở câu mở rồi trả lời bằng bốn câu ngắn.')
        t=text.casefold()
        if any(not any(re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)',t) for word in group.split('|')) for group in groups.split('&')):
            raise Problem('Câu '+str(i+1)+' chưa giữ đủ chi tiết của ghi chú tương ứng.')
        if re.search(r'\b(?:chiếc vỏ|vỏ sò|36 phút|tua nhanh|câu hỏi|mở bằng|hãy viết|chúng ta|bắt được một con|mình gặp|đang chờ đợi|vui vẻ|cố gắng|sẵn sàng|cảm thấy|vô vàn|cơ quan lọc|đặc điểm sinh tồn|giúp nó|sở dĩ|cho thấy rằng|dẫn tới|bởi vậy|thám hiểm này nhằm)\b',t):
            raise Problem('Có chi tiết từ ví dụ, chỉ dẫn hoặc suy diễn ngoài ghi chú.')
        if any(k>len(facts) or k<1 for k in links):raise Problem('Không còn đoạn tham khảo tương ứng.')
        support=' '.join(facts[k-1] for k in links)
        if missing(text,support):raise Problem('Không khớp số đo với câu nguồn.')
        texts.append(text)
    if sheet.subject not in ' '.join(texts).casefold():raise Problem('Cần gọi đúng tên chủ thể.')
    if all(fold(a)==fold(b) for a,b in zip(texts,(sheet.question,*sheet.facts))):
        raise Problem('Chỉ lặp lại toàn bộ ghi chú, chưa có lời dẫn riêng.')
    return texts

def assemble(raw,sheet,facts,b,rows,shots,model):
    if for_source(b['references'][0]['url'],facts)!=sheet or facts!=sources(b):
        raise Problem('Trang gốc đã thay đổi, không thể dùng ghi chú cũ.')
    lines=checked_lines(raw,sheet,facts)
    tagged='\n'.join([sheet.title]+[f'{ids[0]} | {s}' for ids,s in zip(sheet.links,lines)])
    proposal=parse(tagged,facts,rows,b,shots,final_script)
    same=0
    for beat,source_ids,note,line in zip(proposal['beats'],sheet.links,(sheet.question,*sheet.facts),lines):
        if beat['text']!=line:raise Problem('Phần đọc thay đổi khi tách câu.')
        ids=list(dict.fromkeys([*source_ids,*beat['passages']]))
        beat.update(passage=ids[0],passages=ids,supportText=' '.join(facts[k-1] for k in ids),
                    readingNote=note[0].upper()+note[1:]+('?' if beat['kind']=='open' else '.'))
        same+=int(fold(line)==fold(note))
    writing='Qwen đặt lời theo phiếu tư liệu đã đối chiếu. '+str(same)+'/5 câu trùng nguyên văn ghi chú, bỏ qua hoa thường và dấu câu.'
    proposal.update(model=model,noteBased=True,verbatimNotes=same,writing=writing)
    return proposal

def draft(brain,b,o,shots):
    if o.get('focus') or b.get('method')!='ocean' or len(b.get('assets',[]))!=1:return None
    facts=sources(b)
    if len(facts)<2:return None
    sheet=for_source(b['references'][0]['url'],facts)
    if not sheet:return None
    rows,noted=pool(b,shots)
    if noted or len(rows)<5:return None
    req=(sheet.subject,sheet.question,sheet.facts)
    log=dict(source=sheet.url,passages=facts,sourceDigest=sheet.digest,origin='editorial-notes',
             readingNotes=sheet.facts,topic=sheet.question,heading=sheet.title,attempts=[],
             reviewer='Đối chiếu chi tiết, số đo và mã đoạn của phiếu đã kiểm tra. Không có lượt AI đọc lại độc lập.',accepted=False)
    old=read(brain.job/'passages.json',{})
    if old and old.get('reviewer','').startswith('Qwen3.6-35B'):write(brain.job/'passages-35b.json',old)
    for number,(fn,count,instruction,temp) in enumerate([(polished,2,system2,.23),(concise,1,system2,.12),(form,0,system,.08)],1):
        step(55+number*2,'Qwen viết lời theo nguồn đã đối chiếu' if number==1 else 'Kiểm tra lại cách diễn đạt và số đo')
        tag=f'ocean-{brain.name}-{number}'
        ex=[(fn(d),answer(c)) for d,c in list(zip(demoData,outs))[:count]]
        raw=brain.reply(tag,fn(req),245,temp=temp,system=instruction,examples=ex,seed=41)
        rec=dict(attempt=number,responseFile=tag+'.json',model=brain.name);log['attempts'].append(rec)
        try:
            s=assemble(raw,sheet,facts,b,rows,shots,brain.name)
        except Problem as e:
            rec['reason']=plain(e,220);write(brain.job/'passages.json',log);continue
        rec.update(accepted=True,assignments=[x['passages'] for x in s['beats']])
        log.update(accepted=True,verbatimNotes=s['verbatimNotes'])
        write(brain.job/'passages.json',log)
        write(brain.job/'reading.json',dict(notes=sheet.facts,subject=sheet.subject,origin='editorial-notes',reference=sheet.url,language='vi'))
        write(brain.job/'editorial-check.json',dict(passed=True,origin='validated-notes',model=brain.name,prior=log['attempts'][:-1]))
        return s
    # An ordinary draft may still be useful in the editor. The export gate in
    # work.run keeps it for review if its passage links have not been validated.
    return None
