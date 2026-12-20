"""Opt-in edition-bound commentary. No file is matched by name.

This shelf is editorial copy for specific releases of openly licensed works.
It is not model output. A first pass and the chosen anchor IDs are preserved.
"""
from __future__ import annotations
from core import *
from fieldnotes import candidates,edition
from editorial import story_audit

# Entries refer to the numbered observations in fieldnotes, not assumed shot IDs.
# 0 marks an essential beat, then 1–4 in order of editorial priority.
SHELF={
'Gói hoành thánh':('Một tay bận cầm que',[
(1,0,'Một tay còn cầm que thế này thì tay nào gói hoành thánh?'),
(3,0,'Mình cứ chờ người ta đặt que xuống sau khi lấy nhân.'),
(5,0,'Nhưng thử nhìn bàn tay đỡ lá vỏ xem.'),
(6,0,'Chỉ cần khép mấy ngón ấy lại là bọc gọn cả phần nhân.'),
(7,0,'Đặt bánh vào khay rồi, cái que vẫn chưa rời tay bên kia.')]),
'Mì kéo tay':('Đếm thử được mấy sợi mì?',[
(1,0,'Bạn thử đếm xem, từ chỗ bột này kéo ra được mấy sợi mì?'),
(3,0,'Thoạt đầu mình chỉ thấy một dải dài.'),
(4,0,'Nhưng để ý lúc hai tay chạm nhau nhé.'),
(6,2,'Hai đầu về một tay, ở giữa thành một vòng.'),
(7,0,'Gập đôi rồi kéo ra, giờ đã có mấy sợi song song.'),
(8,1,'Lại gập, rồi lại kéo.'),
(9,0,'Đến đây thì mình chịu. Sợi mảnh thế này, ai đếm nổi nữa!')]),
'Bánh trứng đường phố':('Nhìn ra phía sau vỉ nướng',[
(1,0,'Trên xe này, bạn thấy mấy món đang được làm cùng lúc?'),
(2,2,'Mắt mình cứ dán vào cái bánh tráng tròn xoe ngay phía trước.'),
(3,1,'Người bán lấy thìa dàn nhân ra tận mép bánh.'),
(4,0,'Nhưng bánh vẫn ở trên vỉ, mà tay chị ấy vừa chuyển đi đâu rồi?'),
(6,3,'Mải chờ chị nhấc bánh lên, suýt nữa mình bỏ qua chỗ này.'),
(7,3,'Bạn thử nhìn xa hơn cái vỉ một chút xem.'),
(8,0,'Đây, cái bánh tráng thì được gấp đôi ngay trên vỉ.'),
(9,0,'Còn phía sau là cả một khuôn bánh trứng, mỗi ô một chiếc.'),
(10,2,'Lần này chị chia nhân vào từng ô nhỏ.'),
(12,4,'Rồi đậy một chiếc nắp lên cả khuôn.'),
(13,1,'Nhìn chiếc hộp vừa lót rau này, bạn đoán món nào sắp vào hộp?'),
(14,0,'Bánh trứng đấy. Chị lấy ra từng chiếc, chẳng phải gấp cái nào cả.')]),
'Sintel':('Bạn nhận ra con rồng nào?',[
(2,0,'Nhớ vết rách trên cánh này nhé. Lát nữa mình sẽ đố bạn nhận ra nó.'),
(4,0,'Sintel nhặt được một chú rồng con, băng cánh cho nó rồi đặt tên là Scales.'),
(5,3,'Bây giờ chỉ cần cô đưa tay ra, nó đã ghé sát lại.'),
(6,1,'Chỗ rách liền lại, để lại đúng một vệt sẹo.'),
(7,3,'Đến ngày nó bay trở lại, nhìn cô cười kìa.'),
(8,0,'Đúng lúc ấy, một con rồng lớn ngoạm lấy Scales rồi bay mất.'),
(10,2,'Sintel lên đường tìm bạn.'),
(11,0,'Sintel đi tìm nó qua bao nhiêu nơi. Mình chỉ thắc mắc, sao trông cô vẫn trẻ như hôm ấy?'),
(12,0,'Giờ trong hang có hai con rồng. Bạn nghĩ con nào là Scales?'),
(13,2,'Mình cũng nhìn ngay vào con nhỏ.'),
(15,0,'Nhưng để ý con lớn kìa. Vừa ngửi thấy mùi của Sintel, nó khựng lại.'),
(16,0,'Còn Sintel thì đã đâm nó mất rồi.'),
(17,0,'Nhìn sang cánh nó đi. Đúng vết sẹo mà cô từng băng bó.'),
(18,0,'Con rồng lớn mới là Scales. Nó nhận ra cô trước.'),
(19,0,'Mãi tới lúc cô soi bóng, phim mới cho mình thấy mái tóc đã điểm bạc.'),
(21,0,'Mình cứ tin là cô chưa già đi. Thế nên mình cũng quên mất, rồng con thì phải lớn.'),
(23,2,'Và bây giờ lại có một chú rồng con đi theo cô.')]),
'Caminandes 3':('Một quả đỏ đổi được gì?',[
(1,0,'Nhớ kỹ quả đỏ này nhé. Đến cuối phim, thử đếm lại xem còn mấy quả.'),
(2,0,'Cả một bãi tuyết, Koro với chú chim cánh cụt này lại nhắm trúng cùng một quả.'),
(3,4,'Cãi nhau chưa xong thì nghe thấy tiếng tàu.'),
(4,2,'Mà Oti thì đứng đúng giữa đường ray, ngay trước đầu tàu.'),
(5,2,'Nhìn xem ai vừa lao ngang qua kéo Oti ra. Lại là Koro.'),
(6,4,'Vừa thoát được một phen, cả hai đã ở chung một phía.'),
(8,1,'Lúc cả hai ngồi chung xe, ở giữa đã có nguyên một chùm. Tưởng hết chuyện rồi nhỉ?'),
(9,0,'Đến cú văng này mới khó. Oti một bên, chùm quả một bên.'),
(10,0,'Koro chỉ kịp chộp lấy một thứ. Nhìn đầu lưỡi nó kìa, là Oti.'),
(11,4,'Cả hai rơi bịch xuống tuyết. Còn chùm quả thì tuột mất.'),
(12,2,'Oti chạy về với cả đàn.'),
(13,1,'Đến tối, chỉ còn mỗi Koro ngồi đây.'),
(14,0,'Giờ thì đếm thử đi. Cả đàn chim cánh cụt đang mang quả tới.'),
(15,3,'Từng chùm một được chuyển đến tận chỗ Koro.'),
(16,0,'Mình thích cái kết này ở chỗ, đầu phim giành nhau một quả, cuối phim lại ngồi ăn cùng nhau.')]),
'Penguin Bank':('Bạch tuộc vùi xuống cát lúc nào?',[
(1,0,'Đố bạn chỉ đúng lúc con bạch tuộc này vùi mình xuống cát.'),
(2,3,'Cứ để mắt đến chấm màu cam vừa tách khỏi tảng đá nhé.'),
(3,1,'Nó đang tiến về phía máy quay của tàu lặn.'),
(4,1,'Ngay dưới mấy cái xúc tu, cát bắt đầu bốc lên.'),
(5,4,'Vẫn thấy một đoạn xúc tu ở sát mép đám bụi.'),
(6,0,'Đến đây mình đã định bấm dừng rồi. Gần như chẳng thấy gì nữa.'),
(7,2,'Khoan đã, ở mép dưới vẫn còn một vệt cam.'),
(8,0,'Cát vừa lắng, bạn lại nhìn rõ từng cái xúc tu trên mặt cát.'),
(9,2,'Nhìn từ trên xuống còn thấy cả phần thân, màu cam rất rõ.'),
(10,0,'Giờ mới là lúc nó vùi xuống. Cát lại đục lên một lần nữa.'),
(11,0,'Lần đầu bụi che mất con vật. Lần này nó đã nằm dưới cát, mà màu cam vẫn lộ ra.')]),
'Morevna 4':('Ai vừa cảm ơn Ivan?',[
(3,0,'Bạn nghe tiếng động cơ sau một cánh cửa khóa kín. Việc đầu tiên bạn làm là gì?'),
(4,2,'Ivan còn đùa, chắc là có ai tới đây thuê trọ.'),
(5,0,'Riêng anh này lại thắc mắc, sao cái máy mãi chẳng chịu nổ?'),
(6,1,'Đứng trước cửa, anh giơ cả hai tay lên, đọc luôn câu thần chú mở cửa.'),
(7,0,'Thế mà câu đầu tiên của Ivan khi vào được bên trong lại là, động cơ đâu rồi?'),
(8,0,'Và ở trong đó có tiếng cảm ơn Ivan đã giúp. Nhìn mặt anh ấy kìa.'),
(9,0,'Chưa kịp biết vừa giúp ai, cả tòa nhà đã lóe sáng rồi nổ tung.'),
(10,0,'Mình thích cách phim giấu thứ ở sau cửa. Lúc đầu mình cũng mải nghe xem máy có nổ được không.'),
(11,3,'Đến lúc Ivan lên xe, mình chỉ còn muốn biết giọng nói lúc nãy là của ai.')]),
'Thuốc lơ lửng':('Ai mới là người cần chổi bay?',[
(1,0,'Ở đây có một phù thủy, một con mèo, mà lại chỉ có một cây chổi.'),
(2,2,'Pepper thấy vẫn chưa đủ, thế là cô pha thêm.'),
(3,1,'Nhớ con số mười tám trên cây chổi này nhé.'),
(4,0,'Thuốc vừa sáng lên, cái muỗng với cây chổi đã lơ lửng. Chạm vào là bay.'),
(5,0,'Pepper quay sang dặn Carrot đúng một việc. Đừng có đụng vào.'),
(6,0,'Và đây là những gì con mèo làm ngay khi cô quay lưng.'),
(7,0,'Đến vạch đích, Pepper vẫn phải cưỡi chổi. Còn con mèo thì phải buộc dây cho khỏi bay mất!')]),
'Spring':('Vệt cam giữa rừng lạnh',[
(1,0,'Nếu chỉ nhìn cảnh mở đầu, bạn sẽ nghĩ màu nắng này chẳng có gì đặc biệt.'),
(2,0,'Nhưng thử đi cùng cô bé áo đỏ và chú chó vào rừng xem.'),
(3,1,'Nhìn sát vào từng cành cây, chỗ nào cũng phủ một lớp trắng.'),
(4,4,'Ngay cả khối đá trước mặt cũng gần như lẫn vào màn sương.'),
(5,2,'Giữa màu xanh xám ấy, mắt mình cứ tìm về chiếc áo đỏ.'),
(6,3,'Cô bé ngẩng lên, tay vẫn giữ chặt cây gậy.'),
(7,0,'Máy quay lùi xa một chút, hai nhân vật bé đến mức suýt nữa mình nhìn không ra.'),
(8,3,'Còn những đường cong kia thì lớn đến mức tràn ra ngoài khung hình.'),
(9,1,'Giờ nhìn vào đầu gậy nhé. Nó gần như đen hẳn.'),
(10,0,'Thế rồi chỉ một đốm sáng màu cam đã đủ làm sáng cả mặt cô bé.'),
(12,2,'Cô bé cúi xuống. Màu ấm lúc này vẫn nằm gọn trong hai bàn tay.'),
(13,1,'Nhìn kỹ quanh đầu gậy, bao nhiêu chi tiết nhỏ vừa hiện lên.'),
(14,4,'Máy quay lại đưa mình lên trên những dải mây.'),
(15,0,'Đến đây, cái màu ấm vừa rồi đã phủ kín cả khu rừng.'),
(16,0,'Vẫn hai bóng dáng bé tí ấy. Chỉ khác là giờ, đâu đâu cũng có nắng.'),
(17,4,'Thế nên cùng một cảnh núi, cuối phim lại khiến mình thấy ấm hơn hẳn.')]),
'Big Buck Bunny':('Lúc nào chú thỏ hết hiền?',[
(1,0,'Khó tin thật. Chú thỏ ngồi ngắm hoa này lát nữa sẽ tự tay giương cung.'),
(2,2,'Giờ thì mắt nhắm tịt, mũi gần như chạm vào cánh hoa.'),
(3,2,'Còn bên kia là bộ ba thích gây chuyện.'),
(4,0,'Nhìn con bướm tím trên tai thỏ, rồi nhìn sang gốc cây phía sau xem.'),
(6,3,'Một đứa trong nhóm đã tới sát con bướm.'),
(7,0,'Chỉ một lát sau, con bướm ấy đã nằm trong tay nó.'),
(8,0,'Mình nghĩ phim đổi hẳn từ đây. Để ý bàn tay thỏ vừa siết lại.'),
(9,3,'Vẫn khu rừng ấy, thỏ bây giờ đi tìm cành cây.'),
(10,1,'Để ý sợi dây trên tay thỏ nhé. Bạn đoán nó dùng để làm gì?'),
(11,0,'Cũng đôi mắt vừa nhắm nghiền để ngửi hoa, giờ đang nheo lại ngắm bắn.'),
(12,0,'Thấy khúc gỗ treo sau lưng cả nhóm không? Đấy, cái bẫy đấy.'),
(14,4,'Máy quay hạ thấp xuống, chú thỏ bỗng to như một gã khổng lồ.'),
(16,1,'Thế mà ra tới bãi cỏ, trông lại hiền y như lúc đầu.')])
}

def guide(job,b,o,raw):
    label=edition(b)
    if not o.get('guides',True) or not label or label[0] not in SHELF or o.get('focus') or raw.get('edited') or raw.get('partialAI'):return raw
    from decision import screened
    shots=screened(job,read(job/'observations.json',[]))
    available=candidates(b,shots)
    index={fact:i for i,(_,fact,_) in enumerate(label[1],1)}
    anchors={index[z['fact']]:z for z in available}
    title,lines=SHELF[label[0]]
    if any(not priority and i not in anchors for i,priority,_ in lines):return raw
    valid=[e for e in lines if e[0] in anchors]
    target=max(sum(not e[1] for e in lines),round(o.get('seconds',40)/3.95))
    proposed={z['id'] for z in raw['beats']}
    selected=sorted(sorted(valid,key=lambda z:(z[1],anchors[z[0]]['id'] not in proposed,z[0]))[:target])
    if label[0]=='Morevna 4' and selected[-1][0]==10:
        selected[-1]=(10,0,'Mình vừa nhận ra, suốt từ đầu mình cũng chỉ lo cái máy có nổ được không. Giờ mới thắc mắc, ai vừa cảm ơn Ivan?')
    beats=[]
    for j,(i,priority,phrase) in enumerate(selected):
        shot=anchors[i];beats.append(dict(id=shot['id'],text=phrase,kind='open' if j==0 else ('take' if j==len(selected)-1 else 'main'),origin='editor',noteIndex=i))
    s={**raw,'title':title,'beats':beats,'guided':True,'writing':'Bản biên tập theo đúng phiên bản tác phẩm','edition':label[0],'evidence':'fieldnotes','decision':'editorial','angle':beats[0]['text']}
    # This is a replacement script. The model's unapproved copy stays in ai-original.json.
    for stale in ('needsReview','composed','clipsRevisited','edited','variant'):s.pop(stale,None)
    if b.get('kitchen') or b.get('actionStudy'):
        s['writing']='Lời biên tập theo mốc hình trên đúng video gốc'
        for beat in beats:
            row=anchors[beat['noteIndex']]
            beat.update(sourceEvent='action' if b.get('actionStudy') else 'kitchen',supportText=f"Mốc {row['at']:.1f} giây · "+row['fact'])
    errors,notes=story_audit(s,b,shots)
    if errors:
        write(job/'guide-skip.json',dict(errors=errors));return raw
    note=('Qwen đã xem hình. Hai lượt viết chưa tạo thành kịch bản. Xem câu trả lời thô trong decisions.' if s.get('noAIDraft')
          else 'Qwen phân tích và gợi ý cảnh. Bản lời Qwen trước biên tập ở ai-original.json.')
    write(job/'editor-notes.json',dict(edition=label[0],source=[v['sha256'] for v in b['assets']],writing='Câu soạn sẵn gắn với hình đã đối chiếu. '+note,rawIDs=sorted(proposed),selected=[dict(frame=z['id'],note=z['noteIndex'],alsoInDraft=z['id'] in proposed) for z in beats]))
    return s

def recover_edition(job,b,o,model,*,ordering=False):
    """Use approved copy only after two recorded writing failures on a fully
    observed, edition-verified release. Never run after an interrupted model.
    A failed draft is not represented as AI-authored copy.
    """
    if (b.get('method') not in ('commons','film','ocean','comic') or o.get('guides') is not True
        or o.get('focus') or (job/'lesson.json').exists() or (job/'edits.json').exists()):return None
    label=edition(b)
    if not label or label[0] not in SHELF:return None
    tags=('motion-small-1','motion-small-2') if b.get('actionStudy') else ('draft','review' if ordering else 'draft-retry')
    for tag in tags:
        record=read(job/'decisions'/(tag+'.json'),{})
        if record.get('model')!=model or not isinstance(record.get('response'),str):return None
    shots=read(job/'shots.json',[]);seen=read(job/'observations.json',[])
    if not shots or len(shots)!=len(seen):return None
    for a,z in zip(shots,seen):
        if not (z.get('image') and z.get('seen') and type(z.get('usable')) is bool and
                all(k in a and a[k]==z.get(k) for k in ('id','asset','at','image'))):return None
    for item in b['assets']:
        path=Path(item.get('path') or '')
        if not path.is_file() or file_sha(path)!=item.get('sha256'):return None
    out=guide(job,b,o,dict(model=model,beats=[],noAIDraft=True))
    if not out.get('guided'):return None
    check=read(job/'editorial-check.json',{})
    why='Chưa xếp đúng thứ tự hình.' if ordering else 'Hai lượt viết chưa có đủ câu khớp với hình.'
    write(job/'editorial-check.json',{**check,'writingFailed':True,'recovery':'verified-edition','attempts':list(tags),'rejected':check.get('rejected') or [why]})
    return out
