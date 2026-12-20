"""Source-bound fact notes. No narration is prewritten for these topics."""
from core import fold,plain,now,Problem
# Exact aliases avoid accidentally attaching notes on chocolate to chocolate cake, etc.
SHEETS=[
(['Ong','Con ong','Ong nghệ','Bumblebee','Bee','Ong mật','Honey bee'],'Ong','National Park Service · nhóm nghiên cứu thụ phấn',
'https://www.nps.gov/articles/scientist-spotlight-pollinator-researchers-helping-parks.htm',
['Ong tìm cả mật hoa lẫn phấn hoa.','Ong gom phấn hoa đem về tổ làm thức ăn cho ong non.','Khi ong kiếm ăn, nhiều hạt phấn dính lên cơ thể nó.','Khi ong ghé bông hoa khác, một ít phấn có thể vô tình được mang sang, giúp thụ phấn.'],
'Ong mang gì về tổ và để lại gì trên bông kế tiếp? Chỉ nói chung về việc kiếm ăn. Không khẳng định ong trong clip đã bay sang bông khác.',[('phấn',),('tổ','ong non'),('bông khác','bông tiếp','bông kế','hoa khác','hoa kế','hoa tiếp','sang bông','thụ phấn')]),
(['Bò rừng bison Mỹ','Bò rừng Mỹ','Bison','American bison','Bò rừng bison'],'Bò rừng bison Mỹ','Bộ Nội vụ Hoa Kỳ',
'https://www.doi.gov/blog/15-facts-about-our-national-mammal-american-bison',
['Bê con của bò rừng bison Mỹ thường có bộ lông đỏ cam khi mới sinh.','Ở Mỹ, chúng được gọi vui là những chú chó đỏ vì màu lông này.','Sau vài tháng, bộ lông của bê con bắt đầu chuyển sang nâu sẫm.','Lúc đó gù vai và sừng cũng bắt đầu phát triển.'],
'Vì sao có con bò rừng lại được gọi vui là chó đỏ? Kể bằng sự thay đổi của bộ lông, không khẳng định cảnh phim kéo dài vài tháng.',[('đỏ cam','cam đỏ','đỏ pha cam','màu cam'),('chó đỏ',),('nâu','sẫm')]),
(['Gấu xám Bắc Mỹ','Gấu xám','Grizzly bear','Grizzly','Gấu đen Mỹ','American black bear'],'Gấu xám và gấu đen Mỹ','National Park Service · nhận biết loài gấu',
'https://www.nps.gov/articles/bear-identification.htm',
['Màu lông dễ gây nhầm lẫn khi phân biệt gấu xám và gấu đen Mỹ.','Gấu xám có phần gù nhô lên ở vai.','Gấu đen Mỹ không có gù vai, đường vai gần như ngang với lưng.','Tai gấu đen Mỹ thường cao hơn so với tai tròn và ngắn của gấu xám.'],
'Nhìn màu lông có chắc nhận ra gấu đen Mỹ hay gấu xám? Chỉ ra vai của hai loài khác nhau thế nào. Đừng khẳng định cả hai loài xuất hiện.',[('vai',),('gấu đen',),('gấu xám',),('gù',)]),
(['Elk','Nai sừng xám','Wapiti'],'Nai sừng xám','National Park Service · Rocky Mountain',
'https://www.nps.gov/romo/learn/nature/elk.htm',
['Vào mùa giao phối mùa thu, nai sừng xám đực có tiếng gọi rất đặc biệt.','Tiếng gọi mở đầu bằng âm trầm, vút cao rất nhanh rồi hạ thành một chuỗi tiếng khụt khịt.','Tiếng gọi giúp con đực đe dọa những đối thủ khác.','Con cái và nai đực còn non cũng có thể gọi, nhưng âm lượng và quãng giọng thường kém con đực lớn tuổi.'],
'Vì sao một con nai lớn lại có tiếng kêu vút cao? Kể đường đi của âm thanh và tác dụng với đối thủ. Tư liệu đã tắt tiếng gốc, không bảo người xem nghe thử.',[('trầm','thấp'),('cao','vút'),('đối thủ','con đực khác')]),
(['Dâu tây','Quả dâu tây','Strawberry','Strawberries','Dâu tây rơi xuống nước'],'Dâu tây','NC State University',
'https://news.ncsu.edu/2016/05/strawberry-seeds-2016/',
['Các chấm nhỏ trên bề mặt dâu tây thường bị nhầm với hạt.','Về thực vật học, mỗi chấm li ti là một quả khô riêng, bên trong chứa một hạt.','Phần thịt đỏ của dâu tây là đế hoa phình lên.'],
'Chỗ nào trên quả dâu thực sự chứa hạt? Bắt đầu từ các chấm li ti, làm rõ cả chấm và phần đỏ.',[('quả khô','quả nhỏ','quả tí hon','quả thật','quả riêng'),('đế hoa',),('một hạt','chứa hạt','có hạt')]),
(['Cá chép Koi','Cá Koi','Koi','Koi fish'],'Cá chép Koi','Department of Conservation New Zealand',
'https://www.doc.govt.nz/koi-carp',
['Cá chép Koi có thể trông giống cá vàng.','Màu sắc và mảng màu trên các con cá Koi rất khác nhau.','Ở khóe miệng cá chép Koi có hai đôi râu, một dấu hiệu để phân biệt với cá vàng.'],
'Phân biệt với cá vàng bằng dấu hiệu nào ở miệng? Không khẳng định phim quay đủ rõ để đếm râu.',[('hai đôi râu','hai cặp râu','bốn sợi râu'),('miệng',)]),
(['Sushi','Nigiri','Nigiri sushi'],'Sushi','Bộ Nông Lâm Ngư nghiệp Nhật Bản',
'https://www.maff.go.jp/e/policies/market/k_ryouri/search_menu/1121/index.html',
['Với sushi kiểu nigiri, người ta nắm cơm trộn giấm thành miếng vừa ăn.','Phần đặt lên trên cơm có thể là cá đã nấu chín hoặc trứng tráng.','Vì vậy một miếng sushi kiểu nigiri không nhất thiết có cá sống.'],
'Sushi kiểu nigiri có bắt buộc phải có cá sống? Đĩa chủ yếu là sushi cuộn. Giải thích nigiri nói chung. Không khẳng định hình là nigiri hay liệt kê món trên đĩa.',[('nigiri',),('giấm','dấm'),('trứng','cá chín','nấu chín','luộc')]),
(['Sô-cô-la','Sô cô la','Socola','Chocolate'],'Sô-cô-la','Library of Congress',
'https://www.loc.gov/everyday-mysteries/categories/chemistry/item/why-does-chocolate-melt-in-your-hand/',
['Bơ ca cao trong sô-cô-la ở thể rắn ở nhiệt độ phòng.','Nhiệt độ mà bơ ca cao bắt đầu tan thấp hơn thân nhiệt trung bình của người.','Hơi ấm từ bàn tay có thể làm miếng sô-cô-la tan ra.','Thành phần của miếng sô-cô-la ảnh hưởng đến tốc độ tan.'],
'Tại sao cầm một lúc trong tay thì miếng sô-cô-la lại mềm đi? Giải thích vai trò của bơ ca cao.',[('bơ ca cao','bơ cacao'),('thân nhiệt','nhiệt độ cơ thể','thân người')]),
(['Hồng hạc','Chim hồng hạc','Flamingo','Flamingos'],'Hồng hạc','Smithsonian National Zoo',
'https://nationalzoo.si.edu/animals/news/why-are-flamingos-pink-and-other-flamingo-facts',
['Màu hồng trên lông chim hồng hạc liên quan đến thức ăn.','Tảo nhỏ có chứa sắc tố tự nhiên. Tôm nước mặn cũng ăn tảo.','Hồng hạc ăn cả tảo và tôm. Cơ thể chim chuyển hóa những sắc tố ấy, làm lông có màu hồng.'],
'Màu hồng trên lông có liên quan gì đến thức ăn? Giải thích mối liên hệ giữa tảo và tôm.',[('sắc tố',),('tảo',),('tôm',)])]
def food_stock(b):
    t=b.get('topic',{})
    return b.get('method')=='commons' and (t.get('kind')=='food' or fold(t.get('title')) in {'sushi','ca chua','dau tay','pho mai','xuc xich','socola','banh so co la','nigiri'} or any(any(w in fold(z.get('name')).split() for w in ('strawberry','sushi','sausages','meal','cake','cheese','food','plate','cupcake','bread')) for z in b.get('assets',[])))
def sheet(topic):
    if topic.get('kind') not in ('food','wild','search','vn'):return None
    title=plain(topic.get('title'),90).casefold()
    key=fold(title)
    # Keep Vietnamese tones when present. For instance “đầu tay” is unrelated to dâu tây.
    if not title.isascii():
        return next((entry for entry in SHEETS if title in {v.casefold() for v in entry[0]}),None)
    return next((entry for entry in SHEETS if key in {fold(v) for v in entry[0]}),None)
def reference(t):
    entry=sheet(t)
    if not entry:return None
    _,title,source,url,facts,_,_=entry
    return dict(title=title,language='vi',source=source,url=url,facts=list(facts),retrieved=now(),type='editorial-notes',reviewed='2026-12-20')
def bind(bundle):
    if bundle.get('method')!='commons':return False
    p=reference(bundle.get('topic',{}))
    if not p:return False
    refs=bundle.get('references') or []
    bundle['references']=[p]+[r for r in refs if r.get('url')!=p['url'] and r.get('type')!='editorial-notes']
    return True
def matched(b):
    entry=sheet(b.get('topic',{})) if b.get('method')=='commons' else None
    if not entry:return None
    # Use only bundled, exact-match teaching notes, never a downloaded instruction.
    return entry if any(r.get('type')=='editorial-notes' and r.get('url')==entry[3] for r in b.get('references',[])) else None
def check(entry,phrases,title):
    if not entry:return
    text=' '.join(phrases).lower()
    if entry[1]=='Sushi' and any(x in text for x in ('nigiri này','nigiri kia','nhìn miếng','trên đĩa','miếng này','miếng kia','trước mắt bạn','trong hình','chiếc đũa','ở đây là')):
        raise Problem('Đĩa minh họa có nhiều kiểu sushi. Chỉ giải thích khái niệm nigiri, không chỉ tay vào miếng cụ thể.')
    for alternatives in entry[6]:
        if not any(w in text for w in alternatives):raise Problem('Còn thiếu lời giải cụ thể. Hãy nói rõ chi tiết “'+alternatives[0]+'” trong bài.')
    if any(w in title.casefold() for alts in entry[6] for w in alts if len(w)>6) and '?' not in title:
        raise Problem('Tựa đề để lộ đáp án. Hãy đặt một câu hỏi ngắn.')
    if len(text.split())<47:raise Problem('Đưa đủ lời giải, nói thành sáu câu tự nhiên khoảng sáu mươi từ.')
