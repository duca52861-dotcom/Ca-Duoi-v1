"""Optional editor's shot notes for exact identified editions of open works.

These are factual notes taken while viewing the source, never finished voiceovers.
Use no note, even for a matching title, if the edition or the page set differs.
The general director also works in the absence of these notes.
"""
from core import *
# (time in seconds, observation, importance 1..5)
_LLAMA=[
(15.4,'Giữa trời tuyết, Koro, chú lạc đà không bướu, cúi xuống chỗ một quả mọng đỏ.',5),
(21.7,'Oti là chim cánh cụt con. Hai con vật cùng giành một quả đỏ.',5),
(33.1,'Một đoàn tàu lao tới.',2),
(38.1,'Oti đang đứng ngay trên đường ray, trước đầu tàu.',4),
(43.8,'Koro lao ngang qua ngay trước đầu tàu, chỗ Oti đứng.',3),
(53.9,'Hai con vật đã qua được đường ray.',2),
(61.4,'Trong bóng tối xuất hiện một chùm quả mọng.',3),
(72.8,'Lúc cả hai ngồi trong xe goòng, giữa chúng là cả chùm quả đỏ.',4),
(82.2,'Giữa không trung, chùm quả và chim cánh cụt văng ra hai phía.',5),
(87.3,'Koro thè lưỡi chộp lấy Oti và để tuột mất chùm quả.',5),
(96.7,'Oti và Koro cùng rơi xuống nền tuyết.',2),
(102.4,'Oti chạy về phía đàn chim cánh cụt.',3),
(115.0,'Trời tối, Koro ngồi một mình.',4),
(121.9,'Cả đàn chim cánh cụt đi tới với rất nhiều quả mọng đỏ.',5),
(126.3,'Những chùm quả được mang tới tận chỗ Koro.',3),
(130.1,'Cảnh cuối là Koro bên Oti và đàn chim. Lúc đầu chúng tranh nhau đúng một quả.',5)]
_OCT=[
(10.6,'Bên cạnh tảng đá, con bạch tuộc màu cam nhỏ xíu so với nền đáy biển.',5),
(14.2,'Con bạch tuộc cách hòn đá mỗi lúc một xa.',2),
(18.1,'Bạch tuộc tiến gần máy quay của tàu lặn. Màu cam hiện rõ hơn.',4),
(24.8,'Khi nó di chuyển, cát dưới đáy biển bốc lên.',4),
(28.1,'Vẫn nhìn thấy những xúc tu ngay sát lớp bụi cát.',2),
(33.9,'Bụi cát che mờ bạch tuộc, chỉ còn thấy lờ mờ mảng màu cam.',5),
(38.8,'Màu cam lại hiện ra ở sát mép dưới màn hình.',2),
(43.9,'Bụi lắng bớt, các xúc tu hiện ra trên nền cát.',5),
(49.9,'Từ trên cao có thể nhìn rõ phần thân màu cam và xúc tu cuộn lại.',3),
(57.8,'Bạch tuộc bắt đầu vùi mình vào lớp trầm tích dưới đáy. Xung quanh lại đục lên.',5),
(64.5,'Sau khi nó vùi xuống, vẫn nhìn thấy một mảng màu cam ở giữa nền cát.',5)]
_SPRING=[
(22.8,'Toàn cảnh những sườn núi, nắng chiếu xuống thung lũng.',3),
(55.0,'Cô bé mặc áo đỏ, bên cạnh là chú chó.',5),
(91.0,'Cành cây phủ trắng. Rừng tối và lạnh.',3),
(120.5,'Giữa rừng xanh xám mờ sương là khối đá lớn.',2),
(131.4,'Chiếc áo đỏ của cô bé nổi bật trên nền rừng tối.',4),
(150.9,'Cô bé ngước nhìn, tay giữ cây gậy.',3),
(178.6,'Góc máy rất rộng làm cô bé và chú chó trông nhỏ xíu.',4),
(186.8,'Những hình cong khổng lồ vắt qua màn sương.',3),
(215.8,'Đầu gậy tối đen trên nền xanh lạnh.',3),
(232.2,'Ánh sáng màu cam hắt từ đầu gậy lên mặt cô bé.',5),
(281.3,'Cô bé ngước nhìn giữa khu rừng tối, gương mặt ánh lên màu xanh lạnh.',2),
(300.8,'Cô bé cúi đầu nắm cây gậy đang phát sáng.',3),
(313.4,'Quanh đầu gậy xuất hiện những chi tiết nhỏ trong quầng sáng màu cam.',4),
(360,'Góc nhìn từ trên cao, mây bay qua các sườn núi.',3),
(380.2,'Nắng vàng rọi xuống rừng cây xanh.',5),
(387.8,'Cô bé và chú chó nhìn ra dãy núi đầy ánh nắng.',5),
(415.5,'Toàn cảnh dãy núi trong nắng, gợi lại cảnh mở màn.',3)]
_MORE=[
(23,'Khói trên vùng đất đổ nát.',2),
(77.8,'Một cô gái lơ lửng giữa luồng sáng trong phòng máy.',2),
(107.4,'Ivan tóc đỏ đứng trước cửa tầng hầm. Anh nghe thấy tiếng khởi động máy.',5),
(133.2,'Trong lời nói đùa về một người đến thuê phòng, có một cảnh minh họa hoạt họa rất đơn giản.',2),
(139.5,'Ivan đứng suy nghĩ trước cánh cửa. Anh thắc mắc vì sao động cơ không nổ.',4),
(161.0,'Ivan giơ hai tay, nói câu thần chú mở cửa.',3),
(183.0,'Ivan hỏi động cơ đâu rồi.',3),
(198.1,'Cận cảnh Ivan mắt tròn, miệng há ra. Giọng nói trong phòng vừa cảm ơn Ivan đã giúp.',5),
(213.9,'Một luồng sáng và vụ nổ bùng lên giữa tòa nhà dưới ánh trăng.',5),
(232.8,'Ivan ôm đầu giữa đống đổ nát.',4),
(261.1,'Ivan tóc đỏ lái xe.',2),
(283.2,'Ivan tìm thấy một người bị thương tóc vàng, cạnh đống đổ nát.',3),
(304,'Người bị thương kể Marya đã bị bắt đi và nhờ Ivan nhắn lời tới gia đình.',4),
(325.4,'Đội cứu thương chen vào giữa hai người, có người cầm hộp chữ thập đỏ.',4),
(358.2,'Người tóc vàng nằm trên cáng, nhân viên cứu thương ngồi bên.',3),
(373,'Ivan lên đường trên chiếc xe có hai ống lớn phía sau.',4),
(387.8,'Xe chạy trên đường lúc hoàng hôn.',2),
(424.9,'Cận cảnh mắt Ivan đang nhìn nghiêng.',2),
(449,'Ivan cúi đầu sau tay lái giữa màn đêm.',4),
(480.4,'Ivan một mình trong buồng lái. Tay anh đặt ở vô lăng.',3)]
_RABBIT=[
(66.5,'Chú thỏ lớn cúi xuống ngắm những bông hoa trắng.',5),
(74.7,'Mắt thỏ nhắm lại, mũi chạm vào hoa.',2),
(119.4,'Ba con vật nhỏ đứng cùng nhau, một con cầm quả trong tay.',3),
(136.4,'Con bướm tím ngay phía trên tai thỏ, ba con vật nhỏ nấp sau gốc cây.',5),
(163.5,'Ba con vật nhỏ cùng nhìn về một phía.',2),
(187.4,'Con vật nhỏ màu nâu ghé sát con bướm tím.',3),
(201.9,'Con vật nhỏ cầm con bướm tím lên trước mặt.',4),
(227.7,'Thỏ siết chặt tay, nét mặt và dáng đứng thay đổi.',5),
(246.6,'Thỏ bước qua rừng, trên tay cầm một cành cây.',2),
(273.1,'Thỏ cầm dây đi giữa những thân cây.',3),
(293.9,'Chú thỏ giờ đang giương cung ngắm bắn.',5),
(331.7,'Mẩu gỗ treo bằng dây đập trúng con vật lông đỏ.',5),
(365.7,'Thỏ bước tới ngay phía sau con vật lông xám.',3),
(407.3,'Góc máy từ dưới lên khiến chú thỏ trông to lớn.',3),
(445.7,'Những cọc gỗ nhọn dựng lên.',2),
(469.9,'Dưới tán cây, chú thỏ ngồi một mình ngoài nắng.',4),
(589.4,'Đoạn sau danh đề có cảnh con vật màu nâu đang bị căng ra như một con diều.',4)]
_COMIC=[
(1,'Pepper là phù thủy đang thêm nguyên liệu vào vạc, mèo Carrot nằm cạnh.',4),
(2,'Pepper cho rằng vẫn chưa đủ và tiếp tục pha.',2),
(3,'Bên cạnh vạc có một cây chổi mang số mười tám.',2),
(4,'Thuốc bỗng sáng rực. Chổi, muỗng và những vật chạm vào thuốc bắt đầu bay.',4),
(5,'Pepper chỉ tay, dặn con mèo đừng đụng vào. Phần đuôi chổi có số mười tám.',5),
(6,'Pepper vừa quay lưng, Carrot liền chồm tới, chạm vào nồi thuốc làm chất lỏng bắn lên.',5),
(7,'Dưới vạch đích, chổi số mười tám chở Pepper. Con mèo phát sáng, đeo kính, bay phía trên và được buộc bằng một sợi dây.',5)]
_DRAGON=[
(168.5,'Sintel tìm đồ ăn bên một con hẻm trong thành phố.',2),
(187.6,'Cô phát hiện rồng con bị thương ở cánh, vết rách trên màng cánh rất rõ.',5),
(200.2,'Sintel đưa bàn tay lại gần rồng con.',3),
(212.4,'Sintel băng bó chỗ bị thương trên cánh cho rồng con. Cô đặt tên nó là Scales.',5),
(216.8,'Sintel và Scales ở cạnh nhau. Rồng con chạm vào tay cô.',4),
(246.7,'Cánh đã liền và còn lại một vệt sẹo.',5),
(310.7,'Scales đã bay trở lại, giữa những cánh chim.',4),
(329.5,'Một con rồng lớn ngoạm lấy Scales, mang chú rồng con đi ngay trước mắt Sintel.',5),
(345.2,'Sintel ở lại một mình trên mái nhà.',3),
(383.3,'Cô đi tìm Scales, băng qua rừng tre.',3),
(425.2,'Cuộc tìm kiếm kéo dài nhiều năm. Sintel đi qua vùng núi phủ tuyết. Khán giả vẫn thấy cô với gương mặt trẻ.',5),
(503.8,'Bên trong hang có cả rồng lớn và một chú rồng con giống Scales ngày xưa.',5),
(535.4,'Sintel tới gần chú rồng con trong hang.',3),
(555.3,'Sintel giao đấu với con rồng lớn trong hang.',3),
(596.6,'Con rồng lớn ghé mũi lại gần Sintel, khựng lại khi nhận ra mùi quen.',5),
(602.3,'Trong lúc con rồng dừng lại, Sintel đâm con rồng lớn.',5),
(615.8,'Sintel nhìn thấy vết sẹo quen thuộc trên cánh con rồng lớn. Đó chính là Scales đã trưởng thành.',5),
(624.3,'Con rồng lớn nằm gục. Sintel vừa giết nhầm người bạn mình đi tìm.',4),
(633.5,'Nhìn vào bóng mình, Sintel nhận ra tóc đã bạc và gương mặt đã già đi.',5),
(657.5,'Hang bắt đầu sụp. Sintel đứng cạnh con rồng nằm bất động.',2),
(703.9,'Ra khỏi hang, mái tóc của Sintel đã điểm bạc.',4),
(719.7,'Sintel đi khỏi hang một mình.',3),
(732.4,'Chú rồng con trong hang đi theo Sintel khi cô rời đi.',4)]
# Original observations checked against the Blender 720p cut, its soundtrack,
# and the timings in Silvia Pfeiffer's CC BY 4.0 audio descriptions (Video.js).
# These notes are evidence. The writer generates the narration on each run.
_DREAM=[
(319.,'Proog và Emo đứng trong thang máy của cỗ máy.',2),
(342.,'Proog bảo Emo nhắm mắt lại.',5),
(360.,'Xung quanh hai người là bóng tối. Proog hỏi Emo thấy gì ở bên trái.',4),
(364.7,'Mắt vẫn nhắm, Emo trả lời không thấy gì ở bên trái.',5),
(371.,'Proog hỏi tiếp về phía bên phải.',3),
(377.6,'Emo cũng chẳng thấy gì bên phải. Proog khen câu trả lời ấy.',5),
(402.,'Có tiếng nhạc phía sau cánh cửa giữa hai người.',2),
(411.,'Proog ngăn Emo đi qua cánh cửa, bảo bên ấy không an toàn.',2),
(436.6,'Proog hỏi tại sao Emo không thấy vẻ đẹp của nơi này.',5),
(442.,'Theo Proog, mọi thứ ở đây thật hoàn hảo.',4),
(448.7,'Emo bảo không thấy vì ở đó chẳng có gì cả. Lần này Emo phủ nhận nơi họ đang đứng.',5),
(454.4,'Emo hỏi vì sao phải giao mạng sống cho thứ mà cậu cho là không tồn tại.',4),
(460.3,'Proog tát Emo. Phản ứng này trái ngược với lời khen lúc Emo nhắm mắt.',5),
(467.,'Emo bỏ đi. Proog ở lại phía sau.',3),
(530.9,'Proog vẫn khẳng định nơi ấy có thật.',4),
(536.,'Proog quỳ trên sàn bên cạnh Emo.',2)]
# Identify a cut by its full SHA-256, never by a substring of a user filename.
EDITIONS={
'4ca95823389a25740ae1f96c8af366a091db12a52da0940be0a17028d0734d80':('Elephants Dream',_DREAM,[(312,539)]),
'3e0640bc6fe3389ca27df8a8370a37cd68b6b05b11433c1d5be04699875ab31a':('Sintel',_DRAGON,[(157.4,741.0)]),
'826513349ecf02d83b22f414514704e3bba10ff28fb45408a6cdf6cc57bacc06':('Caminandes 3',_LLAMA,[(10.3,136.5)]),
'16e757a80ffec51a8423f0c7a267adbaf78b533656ddd488eccc2caaf947d99c':('Caminandes 3',_LLAMA,[(10.3,136.5)]),
'27eea5e10838e5b05cd87ac5e9ab4ff80aba6aa7311f8c1ab19eb2d4f5e61e5b':('Penguin Bank',_OCT,[(8.75,68.1)]),
'c358910dfa2a8ce7fffb7dea3128c6690201c0691f854e0be42c5f95c45a1f31':('Penguin Bank',_OCT,[(8.75,68.1)]),
'87e08d83be23569a9ce789f26235a2287db6c5577db8355b28fa33d3e36fc8a0':('Morevna 4',_MORE,[(14.5,488.1)]),
'916523651f3d6a38ec98a9f35e48daf7591e21baba473e1d1cf9a7c5dac42031':('Spring',_SPRING,[(8,419)]),
'46f62396c755e1ed0ab856a1521378d54196e125ef1a1643a199af087a15046b':('Big Buck Bunny',_RABBIT,[(39,486),(585.4,592)]),
}
def edition(b):
    a=b.get('assets',[])
    if b.get('method')=='commons' and b.get('actionStudy'):
        from open_actions import note_for
        d=note_for(a)
        if d:return d['label'],d['observations'],[(0.,d['duration'])]
    if b.get('method')=='commons' and b.get('kitchen'):
        from open_kitchen import note_for
        doc=note_for(a)
        if doc:return (doc['label'],doc['observations'],[(0.,max(q[0] for q in doc['observations'])+1.6)])
    if len(a)==1 and b.get('method') in ('film','ocean'):return EDITIONS.get(a[0].get('sha256',''))
    if (b.get('method')=='comic' and [x.get('sha256','') for x in a]==['d01dd5e21524981d7b5ce53ed84fabbaf885d3e791bb5923e3fe85638b8fce57','4fb488bf8296593142968b334a41634a2ff46a694d3aed1c26312ad02eb931bf','163c1f48f06b21dbc29da068a20f23ca487f94da3af1fd2e2d75e04d8b091383']):return ('Thuốc lơ lửng',_COMIC,[])
    return None
def window(b,at):
    v=edition(b)
    if v and v[2]:return next(((a,z) for a,z in v[2] if a<=at<=z),None)
    return (0,1e8)
def candidates(b,shots):
    v=edition(b)
    if not v or (v[1] is _COMIC and len(shots)!=7):return []
    picked=[]
    # A field note is useful only with the actual matching, readable frame in hand.
    for t,fact,weight in v[1]:
        if v[1] is _COMIC:near=[s for s in shots if s.get('usable') and s['id']==t]
        else:
            near=[s for s in shots if s.get('usable') and abs(s['at']-t)<1.65 and window(b,s['at'])]
        if not near:continue
        hit=min(near,key=lambda s:abs(s['at']-t))
        if any(k['id']==hit['id'] for k in picked):continue
        picked.append(dict(id=hit['id'],at=hit.get('at',0),weight=weight,fact=fact))
    return picked
