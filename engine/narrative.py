"""A source-led, duration-aware Vietnamese narrator for story and comic projects.

The model is given one window of the shot list at a time. A window's index is
resolved against its own evidence, never a frame inferred from a title or filename.
"""
from __future__ import annotations
from core import *
from mind import compact, titlefix, safe_text
from editorial import pool,default_pick,constraints,context,story_audit,violations,fix_voice,parsed_lines,edition
from runtime_length import count,word_target
from context import visible_facts

# Short samples written for this experiment. No footage from the target appears in them.
DEMO=[
('mở chuyện',
 ['Một mâm cơm có hai bát.','Bà đặt một bát sát mép bàn.','Bà ngồi bên kia bàn, ăn một mình.','Cánh cửa dưới chân cầu thang mở ra.','Một con mèo bước qua cửa.'],
 ['Bà ăn cơm một mình, vậy chiếc bát thứ hai dành cho ai?',
 'Mình cứ nghĩ người kia sắp về. Nhưng để ý xem, bà lại để chiếc bát sát hẳn ra mép bàn.',
 'Bà ngồi xuống ăn luôn. Xem đến đây mình mới thắc mắc sao bên kia chẳng thấy ai ngồi cả.',
 'Vừa đúng lúc ấy cánh cửa dưới chân cầu thang mở ra. Mình đã chờ thấy một đôi chân người.',
 'Thế mà vị khách bước vào lại có tới bốn chân. Con mèo này liệu có liên quan gì đến cái bát nhỉ?']),
('diễn biến',
 ['Hai chị em tranh chỗ gần cửa sổ trên tàu.','Chị ngồi bên cửa, nhìn ra ngoài.','Em trai đổi chỗ với chị.','Cậu vừa ngồi xuống đã kéo kín rèm.','Chị đưa cho em một chiếc điện thoại.'],
 ['Chỗ ngồi thì có hai, còn cửa sổ chỉ có một. Bảo sao cả hai chị em đều muốn ngồi bên ấy.',
 'Đến lượt cô chị, mình cũng tò mò nhìn theo. Chẳng biết ngoài kia có gì mà đáng giành nhau thế.',
 'Giờ mới tới lượt cậu em. Mình cứ ngỡ cậu sẽ áp mặt vào cửa kính ngay khi vừa đổi được chỗ.',
 'Ấy vậy mà cậu lại kéo rèm. Khó hiểu thật, mất công đổi chỗ để rồi che kín cả cửa sổ.',
 'Bạn nhìn vào tay cô chị xem. Cái mà hai đứa đang nhìn lúc này lại là một chiếc điện thoại.']),
('kết chuyện',
 ['Cụ ông đứng một bên vũng nước.','Trước đó cô chị đặt một tấm ván qua vũng nước.','Cô em đã đi qua và ngoái lại.','Ông cụ bước lên tấm ván.','Cả ba người đã ở cùng một bên.'],
 ['Còn một người vẫn ở bên kia vũng nước. Đến lúc thấy ông cụ, mình mới nhớ ra tấm ván lúc đầu.',
 'Cô chị đã đặt nó ngang qua vũng nước. Khi ấy, mình chỉ nghĩ làm thế thì em gái đỡ ướt chân.',
 'Em đã qua được rồi. Nếu câu chuyện dừng ở đây thì mình đã chẳng để ý đến cái ngoái đầu ấy.',
 'Cô bé nhìn lại đúng lúc ông cụ đặt chân lên đầu ván. Giờ thì ông cũng có đường để bước qua.',
 'Mình thích nhất cái ngoái đầu vừa rồi. Chỉ cần nhìn theo cô em là biết tấm ván còn giúp thêm được ai.'])]
def example(phase):
    role,rows,lines=DEMO[phase]
    return (compact({'đoạn':role,'mốc':{str(i):r for i,r in enumerate(rows,1)}}),
        '\n'.join(str(j)+' | '+line for j,line in enumerate(lines,1)))
GUIDE=('Hãy viết một đoạn lời kể tiếng Việt sao cho tự nhiên khi đọc lên, theo đúng mẫu. Chỉ kể chuyện qua những chi tiết ở cột mốc. '
       'Một mốc ứng với đúng một dòng lời nói riêng, không trộn hai mốc vào một dòng. Diễn đạt lại bằng lời của mình. '
       'Đặt mình vào vị trí khán giả, xưng mình, gọi bạn. Xen câu ngắn với câu dài. Dùng thắc mắc hoặc nhận xét cụ thể của người xem để nối các ý, '
       'không tưởng tượng động cơ, nguyên nhân, người khác, thoại, giá, cảm giác hay hành động ngoài mốc. Không tự nhận là nhân vật. '
       'Tránh khen chung chung, đạo lý, nhắc đến số mốc, màu nền, người quay và không chép các chi tiết của ví dụ. '
       'Chỉ trả những dòng số | lời đọc. Không ghi tựa, lời chào hay giải thích.')
ROLES=[
'Đây là đầu bài. Dòng 1 là một câu hỏi ngắn về chi tiết cụ thể đang thấy, dưới 18 tiếng. Chưa trả lời. Không tiết lộ đoạn kết. Những dòng tiếp kể rõ ai đang làm gì.',
'Đây là phần giữa, kể tiếp ngay, không hỏi lại câu mở đầu, không tổng kết. Bám chặt thay đổi ở từng mốc.',
'Đây là phần cuối. Bám sự việc đến hết, rồi trả lời thắc mắc đầu bài ngay ở dòng cuối. Nêu một nhận xét riêng cụ thể về vật hoặc hành động trước đó. Không chốt bằng một câu hỏi.']
def source_rows(b,o,shots):
    rows,noted=pool(b,shots)
    if b.get('method')=='local' and b.get('kind')=='story' and not noted:
        from chronology import table,visual_bank,corroborate
        bank=table(rows,shots)
        if len(bank)>=6:
            style=o.get('rhythm')
            safe=visual_bank(bank,style);proof=corroborate(safe)
            if len(safe)<12 and len(bank)>=12:safe=[{**c,'action':c['seen']} for c in bank]
            rows=[dict(id=x['id'],at=x['at'],weight=x['weight'],fact=x['action']+(' · '+x['caption'] if x['caption'] else '')) for x in safe]
            if b.get('subtitle'):
                byid={z['id']:z for z in bank}
                for x in rows:
                    d=byid[x['id']]
                    if d.get('heard') and not d['caption']:x['fact']+=' · '+d['heard']
    return rows,noted
def choose_rows(b,o,shots):
    rows,noted=source_rows(b,o,shots)
    # The story can be shorter than the original film. Preserve the ending and
    # key turns, and avoid packing near-identical anchors into the same second.
    spec=__import__('rhythm').chosen(o) if b.get('kind')!='comic' else None
    pace=min(5.0,max(3.2,spec['pace'])) if spec and spec.get('layout')!='cards' else 4.1
    desired=min(32,max(17,round(o['seconds']/pace)))
    if noted and len(rows)<=desired+3:desired=len(rows)
    return default_pick(rows,min(len(rows),desired)),noted

def split_rows(rows,size=5):
    n=len(rows)
    total=max(1,math.ceil(n/size))
    return [rows[round(i*n/total):round((i+1)*n/total)] for i in range(total)]
def scope(b,o,rows,noted):
    fields={'chuyện':context(b)[:410] or plain(o.get('topic',''),95)}
    if b.get('method')=='film' and noted:
        from movie_essay import request
        how=request(None,b,o,len(rows)).get('điều cần nói rõ')
        if how:fields['cách hiểu đoạn kết, chỉ nói ở cuối']=how
    if b.get('kitchen'):
        from open_kitchen import note_for
        doc=note_for(b.get('assets',[]))
        if doc:fields['mạch kể']=doc['angle']
    if b.get('kind')=='comic':fields['cách kể']='Kể như đang cùng đọc truyện tranh, đừng đọc bóng thoại, giữ miếng hài cho tranh cuối.'
    if b.get('method')=='local':
        fields['giới hạn']='Chỉ dùng hình và chữ được cho. Không đoán tên loài, người thân, nơi chốn, giá tiền, mùi vị và đừng sáng tác lời hội thoại.'
    if b.get('method') in ('commons','ocean') and not noted:
        facts=visible_facts(b,6)
        if facts:fields['tư liệu kiểm chứng']=facts
    if o.get('focus'):fields['góc kể mong muốn']=o['focus']
    if len(rows)>=2:fields['mạch chính, gợi ý để hiểu cả chuyện']=[r['fact'][:154] for r in default_pick(rows,min(5,len(rows)))]
    return {k:v for k,v in fields.items() if v}

def passage(job,b,o,rows,whole,part,parts,previous,ask,model,attempt=0,repair=''):
    phase=0 if part==0 else 2 if part==parts-1 else 1
    n=len(rows);role=DEMO[phase][0]
    goal=max(16,min(39,round((word_target(o)-12)/(whole['n']-1))))
    data={**whole['summary'],'đoạn':role,'mốc':{str(i):r['fact'] for i,r in enumerate(rows,1)}}
    if previous:
        data['câu mở của cả bài']=previous[0]['text']
        data['câu vừa đọc, không lặp lại']=previous[-1]['text']
    if repair:data['lỗi lần trước cần sửa']=plain(repair,270)
    data['khuôn dạng']=f'Viết đúng {n} dòng, đánh số từ 1 đến {n}. Mỗi dòng khoảng {goal} tiếng Việt, một hoặc hai câu trọn ý. Dừng ở dòng {n}.'
    inst=GUIDE+' '+constraints(b,o,n)+' '+ROLES[phase]
    tag='part-'+str(part+1)+'-'+str(attempt+1)
    return ask(tag,inst,data,min(1800,180+n*(goal*3+19)),.28 if not attempt else .18,examples=[example(phase)])
