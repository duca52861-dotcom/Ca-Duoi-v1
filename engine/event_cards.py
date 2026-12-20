"""Reconstruct a change from observed events, without guessing a person or species.

The detectors only nominate candidate shots. No pathname, specific video, total
length, absolute time or sample number is used. This is a second pass on the
selected footage, not an external fact source.
"""
from __future__ import annotations
import re
from core import fold,plain,Problem,write,step
from editorial import story_audit
from mind import compact

def has(row, *patterns):
    source=row.get('seen','').casefold()
    if re.search(r'\b(?:appears to|possibly|maybe|might be|perhaps|could be|unclear|probably)\b',source):return False
    return all(re.search(r'\b(?:'+part+r')\b',source) for part in patterns)
def choose(bank,preferred,*conditions,after=0,before=float('inf'),early=True):
    good=[x for x in bank if after<x['id']<before and has(x,*conditions)]
    if not good:return None
    return max(good,key=lambda x:(x['id'] in preferred, x.get('weight',0),-x['id'] if early else x['id']))
def cue(row,key,fact,variants):
    return dict(id=row['id'],at=row['at'],key=key,fact=fact,forms=list(variants))
def evidence(row):
    return 'Mốc %.1f giây · %s'%(row['at'],row['fact'])
def in_order(cards):
    return all(a['id']<b['id'] and a['at']+0.8<b['at'] for a,b in zip(cards,cards[1:]))

def meal(bank,pref,cues):
    # A change of venue can be an inserted close-up. Require an order in the
    # words AND the kitchen, after someone is already eating.
    extra=next((x for x in bank if 'thêm một phần' in cues.get(str(x['id']),()) and
        has(x,r'kitchen|stove|apron|counter',r'food|tray|pot|bowl') and
        re.search(r'\bthem (?:mot|1|2|hai) (?:phan|cai|suat|to|bat)\b',fold(x.get('caption','')))),None)
    if not extra:return
    first=choose(bank,pref,r'prepar\w+|cook\w+',r'food|meat|rice',before=extra['id'])
    if not first:return
    eating=choose(bank,pref,r'eat\w*|bite|mouth|lift\w*|pick\w*',r'chopsticks?',after=first['id'],before=extra['id'])
    if not eating:return
    kitchen=choose(bank,pref,r'tongs?',r'place\w*|put\w*|lift\w*|pick\w*',r'food|meat|pork|rice',after=extra['id'])
    if not kitchen:return
    back=choose(bank,pref,r'one in each hand|both hands',r'food|meat|pork|pieces?|eating',after=kitchen['id'])
    if not back:return
    cards=[cue(first,'prep','Người trong bếp đang chuẩn bị đồ ăn.',(
        'Bạn đoán sau khi dọn món, mình còn thấy người làm bếp lần nữa không?',
        'Nhớ cảnh trong bếp này nhé. Lát nữa bạn sẽ thấy có gì đó quen quen.',
        'Bạn thử đoán xem, đã ăn rồi thì còn quay lại bếp làm gì?'))]
    cards.append(cue(eating,'table','Người ăn đang dùng đũa gắp thức ăn.',(
        'Đến lúc thấy đôi đũa gắp thức ăn, mình cứ tưởng phần của bếp đến đây là xong.',
        'Đũa đã gắp lên rồi. Từ đây mình cứ tưởng chỉ việc ngồi xem ăn thôi.',
        'Bây giờ thì món đã lên bàn, người ăn cũng đã cầm đũa.')))
    hands=choose(bank,pref,'both hands',r'food|meat|eating',after=eating['id'],before=extra['id'])
    if hands and hands['at']-eating['at']>3 and extra['at']-hands['at']>3:
        cards.append(cue(hands,'grip','Đồ ăn được giữ bằng cả hai tay.',(
          'Từ chỗ dùng đũa, đến miếng này phải cầm bằng cả hai tay.',
          'Mình bắt đầu để ý đến đôi tay. Vừa cầm đũa, giờ đã cầm thẳng miếng ăn.',
          'Khoan, đôi đũa đâu rồi? Đến đây là cầm bằng cả hai tay.')))
    named='giò heo' in cues[str(extra['id'])] and 'gio heo' in fold(extra.get('caption',''))
    what='giò heo' if named else 'đồ ăn'
    cards.append(cue(extra,'request','Máy quay trở lại chỗ làm bếp. Cả lời gốc và chữ trong hình đều nhắc gọi thêm '+what+'.',(
          'Thế mà máy quay lại về bếp. Hóa ra còn gọi thêm '+what+' nữa.',
          'Đây rồi, lại là gian bếp. Lần này có tiếng gọi thêm '+what+'.',
          'Đang ăn mà sao lại quay về bếp? Nghe kỹ mới thấy có lời gọi thêm '+what+'.')))
    cards.append(cue(kitchen,'tongs','Ở chỗ chuẩn bị món, người làm dùng kẹp gắp thức ăn.',(
          'Chỉ khác một chi tiết, từ đôi đũa của người ăn, giờ lại đến cái kẹp của người làm.',
          'Để ý cái kẹp trong tay người làm kìa. Lại bắt đầu gắp từng miếng.',
          'Đôi đũa vừa khuất khỏi hình, cái kẹp gắp thức ăn lại xuất hiện.')))
    split=has(back,'one in each hand')
    pay=choose(bank,pref,'payment screen|screen (?:with|showing|displaying) (?:a )?payment',after=back['id'])
    if split:
        cards.append(cue(back,'again','Trở lại chỗ ăn, người ăn đang cầm mỗi tay một miếng.',(
            'Quay ra bàn thì mình mới thấy, mỗi tay đã cầm hẳn một miếng.',
            'Còn ở bàn, bạn nhìn hai tay kìa. Mỗi bên một miếng luôn.',
            'Giờ thì chẳng cần đoán xem gắp miếng nào trước. Mỗi tay một miếng rồi.')))
    else:
        cards.append(cue(back,'again','Trở lại chỗ ăn, người ăn dùng cả hai tay cầm đồ ăn.',(
            'Còn khi trở lại bàn, đồ ăn được cầm bằng cả hai tay.',
            'Quay lại bàn ăn, nhìn kìa, lần này là cầm bằng hai tay.',
            'Giờ thì bạn nhìn đôi tay ở bàn ăn xem. Cả hai đều đang bận.')))
    if pay and pay['at']-back['at']>2:
        cards.append(cue(pay,'end','Màn hình thanh toán xuất hiện. Không biết giá hay kết quả giao dịch.',(
            'Đến lúc thấy màn hình thanh toán, mình mới dám đoán bữa này sắp xong.',
            'Lần này mình đợi thấy màn hình thanh toán mới tin là sắp hết bữa.',
            'Nếu chưa thấy màn hình thanh toán, mình còn tưởng sắp được xem nhà bếp thêm lần nữa.')))
    if in_order(cards):
        return dict(theme='meal',subject=what,titles=['Sao lại quay về bếp?', 'Tưởng đã lên đủ món', 'Bữa này sắp hết chưa?'],
                    angle='Cảnh bếp xuất hiện trở lại khi đã ăn. Dẫn tới lời gọi thêm. So sánh tay cầm đũa, kẹp gắp và tay người ăn.',cards=cards)

def water(bank,pref,cues):
    if len(bank)<5:return
    begin=bank[0]['at'];span=bank[-1]['at']-begin
    final=choose(bank,pref,r'fish|fishes',r'clear tank|glass tank|transparent container|aquarium|tank',r'black spot|red eye|stripes?|dots?|spots?',early=False)
    if not final:return
    # Prefer a localised mark over a generic colour when both can close the loop.
    mark=choose(bank,pref,'fish','tank|aquarium|transparent container','black spot',early=False)
    if mark and mark['at']>=begin+span*.60:final=mark
    if final['at']<begin+span*.58:return
    opener=choose(bank,pref,'murky|muddy',r'water|pond|canal|waterway|river',before=final['id'])
    if not opener:return
    # Mentions of a different animal are ambiguous. A water-only line remains valid.
    if opener['at']>begin+span*.3:
        other=[x for x in bank if x['at']<=begin+span*.3 and has(x,'murky|muddy',r'water|pond|canal|waterway|river')]
        if not other:return
        opener=other[0]
    limit=opener['at']+.33*(final['at']-opener['at'])
    tools=[x for x in bank if opener['id']<x['id']<final['id'] and
           has(x,r'net|fishing rod|fishing line',r'canal|pond|river|water|edge|fishing rod')]
    if not tools:return
    tool=min(tools,key=lambda x:(x['at']>limit,x['id'] not in pref,x['id']))
    if tool['at']>opener['at']+(final['at']-opener['at'])*.52:return
    # Pick reveal and detail jointly. Greedy selection of the last good close-up
    # as the first reveal can make the next required supporting shot disappear.
    pairs=[]
    for x in bank:
        if not tool['id']<x['id']<final['id'] or not has(x,'fish','hand|held'):continue
        for y in bank:
            if not x['id']<y['id']<final['id'] or y['at']-x['at']<=3 or final['at']-y['at']<=3:continue
            if not has(y,'fish','scales|fins?'):continue
            score=(has(x,r'pattern\w*|spots?|spotted'),has(y,'scales'),int(x['id'] in pref)+int(y['id'] in pref),y['at']-x['at'])
            pairs.append((score,x,y))
    if not pairs:return
    _,first,mid=max(pairs,key=lambda z:z[0])
    cards=[cue(opener,'search','Mặt nước đục, không xác nhận được loài hay số cá.',(
          'Nhìn qua làn nước đục này, bạn nhận ra cá bằng cách nào?',
          'Nước đục thế này, nếu chỉ được nhớ một chi tiết trên con cá, bạn sẽ nhìn vào đâu?',
          'Thử nhìn kỹ mặt nước xem. Bạn có thấy hoa văn trên mình cá không?'))]
    if has(tool,'net'):
        cards.append(cue(tool,'tool','Một chiếc vợt xuất hiện bên bờ.',(
            'Thứ mình nhìn ra trước tiên lại là cái vợt ở bên bờ.',
            'Mình đang cố tìm con cá, vậy mà mắt cứ dõi theo cái vợt.',
            'Chiếc vợt thì dễ thấy rồi. Còn tìm từng cái vảy cá mới khó.')))
    else:
        cards.append(cue(tool,'tool','Có cần hoặc dây câu bên mép nước.',(
            'Mình cứ nhìn theo dây câu, thử xem có thấy gì phía dưới không.',
            'Bên bờ thì còn có dây câu để nhìn theo.',
            'Ở xa thế này, mắt mình cứ dõi theo dây câu.')))
    if has(first,'spot|spotted|spots|patterned|pattern'):
        cards.append(cue(first,'reveal','Cá được cầm trên tay. Có hoa văn trên thân.',(
            'Đến khi cá nằm trên tay, những vệt trên thân mới hiện ra rõ thế này.',
            'Lại gần chút nhé. Lúc nằm trên tay, con cá này mới lộ rõ hoa văn.',
            'Đưa cá lên tay rồi thì dễ hơn hẳn. Nhìn những vệt trên thân kìa.')))
    else:
        cards.append(cue(first,'reveal','Cận cảnh cá trên tay. Không suy ra đó là con vừa thấy.',(
            'Còn đây là lúc mình có thể nhìn gần, con cá nằm gọn trên tay.',
            'Mãi đến khi thấy cá trên tay, mình mới biết mình muốn nhìn vào đâu.',
            'Nhìn gần khác hẳn nhỉ? Bây giờ thì con cá nằm ngay trên tay.')))
    more=choose(bank,pref,'fish','net',r'filled|inside|select\w*|scoop\w*',after=first['id'],before=mid['id'])
    if more and more['at']-first['at']>4 and mid['at']-more['at']>4:
        cards.append(cue(more,'net','Góc nhìn gần chiếc vợt và cá.',(
            'Đổi sang góc có chiếc vợt, bạn thử nhìn xem nhé.',
            'Vậy nếu bây giờ nhìn vào vợt thì sao?',
            'Đến cảnh có vợt này, mình lại phải căng mắt tìm.')))
    if has(mid,'scales'):
        cards.append(cue(mid,'detail','Thấy rõ vảy cá ở góc gần.',(
            'Với góc này, đến từng chiếc vảy mình còn nhìn ra được.',
            'Vậy mà chỉ đổi góc một chút, mình lại để ý đến từng cái vảy.',
            'Ở gần thế này, bạn thử nhìn vào hàng vảy trên mình cá nhé.')))
    elif has(mid,'fins?'):
        cards.append(cue(mid,'detail','Thấy rõ vây trên mình cá.',(
            'Ở góc này thì thứ hút mắt mình là cái vây.',
            'Thử chuyển mắt sang cái vây nhé. Nhìn rõ hơn rồi đấy.',
            'Đến góc này thì mình lại nghĩ ngay đến cái vây.')))
    else:return
    word,slot=('đốm đen','trên thân') if has(final,'black spot') else ('mắt đỏ','') if has(final,'red eye') else ('vệt sọc','trên thân') if has(final,'stripes?') else ('đốm','trên thân')
    if slot and re.search(r'on (?:its |the )?(?:tail|fin|head|eye)',final['seen'],re.I):slot=''
    feature=plain(word+' '+slot)
    cards.append(cue(final,'answer','Cá trong bể hoặc hộp trong suốt. Thấy '+feature+'.',(
            'Riêng con trong bể này, thứ mình nhớ nhất lại là '+feature+'. Bạn thấy chưa?',
            'Nhìn con cá trong bể đi. Nếu chỉ nhớ một chi tiết, mình chọn '+feature+'.',
            'Mình chọn '+feature+' của con trong bể. Nhìn ra rồi thì khó mà bỏ qua được.')))
    if in_order(cards):
        return dict(theme='water',subject=word,titles=['Bạn để ý gì trên mình cá?', 'Nhìn đâu để nhận ra cá?', 'Từ mặt nước đến cận cảnh'],
                    angle='Từ khó quan sát dưới nước đến chi tiết dễ nhớ ở cự ly gần. Kết bằng '+feature+' trong bể. Không coi những con cá là cùng một con.',cards=cards)

def select(bank,chosen,cues,style):
    preferred={x['id'] for x in chosen}
    if style in ('food','auto',None):
        story=meal(bank,preferred,cues)
        if story:return story
    if style in ('fishing','auto',None):return water(bank,preferred,cues)

def review(story,arc):
    cards=arc['cards'];beats=story['beats']
    if [x['id'] for x in beats]!=[q['id'] for q in cards]:raise Problem('Dùng mỗi cảnh đúng một lần theo thứ tự.')
    v={q['key']:b['text'].lower() for b,q in zip(beats,cards)}
    spoken=' '.join(v.values())
    if re.search(r'\b(?:chẳng thấy|không hề thấy|không thấy (?:gì|con cá nào)|chẳng có gì|không có con cá nào|biến mất|chẳng nhìn thấy)\b',spoken):
        raise Problem('Không khẳng định không có cá hoặc không nhìn thấy gì. Chỉ nói khó nhìn chi tiết.')
    if not story.get('composed') and len(spoken.split())<len(cards)*10:
        raise Problem('Lời đang liệt kê nhiều cảnh. Giữ một nhận xét cá nhân có liên hệ với câu mở ở cuối.')
    if arc['theme']=='meal':
        if 'bếp' not in ' '.join((story['title'].lower(),beats[0]['text'].lower())):raise Problem('Mở bằng điều thắc mắc tại sao còn thấy nhà bếp.')
        if 'end' in v and 'thanh toán' not in v['end']:
            raise Problem('Cần kết bằng hình ảnh có thật ở mốc cuối. Gợi lại chuyện bếp.')
        if 'thêm' not in v['request'] or 'gọi' not in v['request'] or (arc['subject']=='giò heo' and 'giò heo' not in v['request']):raise Problem('Gắn lời gọi thêm món vào đúng cảnh trở về bếp.')
        if 'kẹp' not in v['tongs'] or 'đũa' not in v['table'] or 'tay' not in v['again']:
            raise Problem('Giữ chi tiết chủ đạo trong từng cảnh. Đũa, kẹp, tay người ăn.')
        if re.search(r'\b(?:rồi cô ấy gọi|quay người|chạy|sang bếp|bước vào|cô ấy quay lại|thanh toán xong|đã trả|đã thanh toán|trả xong|gật đầu|bào ngư|ngon|nuốt|ăn hết)\b',' '.join(v.values())):raise Problem('Không tự thêm hành động hay nguyên liệu.')
    else:
        if not re.search(r'\b(?:nhớ|chọn|để ý|thích|thu hút|nổi bật|khác hẳn|bắt mắt|khó quên|dễ nhận|nhìn ra)\b',v['answer']):
            raise Problem('Câu cuối nói chi tiết dễ nhớ nhất đối với bạn.')
        if 'nước' not in v['search'] or arc['subject'] not in v['answer']:raise Problem('Mở bằng mặt nước và giữ chi tiết cuối đến đúng cảnh trong bể.')
        if arc['subject'] in ' '.join(b['text'].lower() for b in beats[:-1]):raise Problem('Để dành đặc điểm con cá trong bể cho câu kết.')
        if re.search(r'\b(?:cùng một con|bắt được|nó lại|con cá ấy|con cá đó|con này lại|bơi vào|nó đã|cá mắc câu|cắn câu|vào lưới|tóm được|tay mình|vừa vớt|chạy mất|đếm được|nó bơi|tên loài)\b',' '.join(v.values())):raise Problem('Không suy ra quan hệ giữa các con cá hay kể kết quả bắt cá.')
    for b,q in zip(beats,cards):
        b['supportText']=evidence(q);b['sourceEvent']=q['key']
    return story

def assemble(job,arc,pick,b,shots,final_script):
    # A complete list of choices is required. Never promote a model's prose,
    # OCR fragments, extraneous numbers or invalid menu entries to the video.
    if not re.fullmatch(r'\s*[123](?:\s*[, ]\s*[123]){'+str(len(arc['cards']))+r'}\s*',pick):
        raise Problem('Chưa chọn đủ câu cho các mốc hình.')
    chosen=[int(x)-1 for x in re.findall(r'[123]',pick)]
    title=arc['titles'][chosen[0]]
    beats=[dict(id=z['id'],text=z['forms'][ix],origin='event-menu') for ix,z in zip(chosen[1:],arc['cards'])]
    story=final_script(beats,title,beats[0]['text'],b,'event-menu')
    story.update(writing='Qwen chọn mốc hình và phối lời từ các mẫu khớp diễn biến',evidence='sequence',composed=True)
    review(story,arc)
    errors,_=story_audit(story,b,shots)
    if errors:raise Problem('. '.join(errors))
    return story

def compose(job,arc,b,shots,ask,final_script):
    n=len(arc['cards'])
    # One decision per row. The hook and title form one coherent choice.
    labels=[{'mốc':k+1,'mô tả':x['fact'],'để chọn':{str(j+1):((arc['titles'][j]+' / ') if k==0 else '')+v for j,v in enumerate(x['forms'])}}
        for k,x in enumerate(arc['cards'])]
    data={'góc nhìn':arc['angle'],'từng mốc':labels,'đầu ra':str(n)+' chữ số cách nhau bằng dấu phẩy'}
    system=('Bạn là biên tập viên Shorts tiếng Việt. Hãy chọn một cách nói cho mỗi mốc sao cho câu trước dẫn sang câu sau. '
          'Mở bằng thắc mắc, giải đáp dần, giữ bất ngờ cho cuối. Đọc cả bài để tránh lặp ý hoặc lặp từ ở hai câu kề nhau. '
          'Trong từng bộ ba, chọn phương án thứ 1, 2 hoặc 3. Chỉ in đúng '+str(n)+' chữ số cách nhau bằng dấu phẩy, mỗi mốc một số. '
          'Không in lời bình.')
    for i in range(2):
        raw=ask(job,'sequence-edit-'+str(i+1),system,data,60,.32 if not i else .13)
        raw=raw.strip()
        if raw and raw[0] in '123':raw=raw[0]+','+raw
        try:return assemble(job,arc,raw,b,shots,final_script)
        except Problem as exc:data['làm lại']=plain(exc,124)
    return None
