"""Regression cases from real reviews. Offline and isolated from the video library."""
from test_engine import Case,Path,read,write,core,main,work,Problem,np,os,sys,mock,shutil,shorts
import alignment,attention,amounts,card_evidence,film_voice,verify_claims,resources
from PIL import Image
class Matching(Case):
    def setUp(self):
        super().setUp()
        self.shots=[dict(id=i,asset=0 if i<4 else 1,kind='video',at=5.*i) for i in range(1,7)]
    def test_monotonic_across_sources(self):
        scores=np.zeros((3,6));scores[0,1]=4;scores[1,0]=4;scores[1,2]=3;scores[2,2]=9;scores[2,4]=4
        self.assertEqual(alignment.solve(scores,self.shots,[1,3,6]),[2,3,5])
    def test_invalid_alignment_keeps_edit(self):
        self.assertEqual(alignment.solve([],self.shots,[3,1]),[3,1])
        self.assertEqual(alignment.solve([],self.shots,[1,19]),[1,19])
        self.assertEqual(alignment.solve([],self.shots,[2,5]),[2,5])
    def test_no_semantic_recut_of_reviewed_edit(self):
        for flag in ('edited','guided','needsReview'):
            src={'beats':[dict(id=1),dict(id=2)],flag:True}
            self.assertIs(src,alignment.match(self.p,dict(method='ocean',assets=[]),src))
    def obs(self,i):
        a=[0]*48;a[i]=10000
        return dict(object={'x':a,'mass':.3},attention={'x':a,'peak':.8})
    def test_tracks_within_bounds(self):
        t=attention.schedule([self.obs(i) for i in range(10,27)],.31,'film')
        self.assertLessEqual(np.max(np.abs(np.diff(t['track']))),.0521)
        self.assertLess(t['track'][0],t['track'][-1])
        self.assertTrue(all(.155<=v<=.845 for v in t['track']))
    def test_no_whip_pan(self):
        self.assertIsNone(attention.schedule([self.obs(i) for i in (7,7,7,43,43,43)],.31))
        self.assertIsNone(attention.schedule([{},self.obs(1),{}],.31))
    def test_low_memory(self):
        with mock.patch.object(resources,'sample',return_value=dict(available=4.,pressure=1)):
            self.assertFalse(resources.room('ssd'))
            self.assertFalse(resources.room('vlm4'))
            self.assertEqual(resources.choices('auto'),['vlm4'])
        with mock.patch.object(resources,'sample',return_value=dict(available=13.,pressure=2)):
            self.assertFalse(resources.room('vlm4'));self.assertFalse(resources.room('speech'))
class Money(Case):
    def test_same_prices(self):
        for s in ('4.000.000 đồng','4,000,000₫','4tr đồng','4 triệu đồng','4.000.000đ','bốn triệu đồng'):
            self.assertEqual(amounts.missing(s,'Giá bốn triệu đồng.'),set(),s)
    def test_point_prices(self):
        for s in ('một phẩy năm triệu đồng','Giá 1,5 triệu đồng','Giá 1.5 triệu đồng','1.500.000đ'):
            self.assertFalse(amounts.missing(s,'1.500.000 đồng'),s)
        self.assertFalse(amounts.missing('Giá 1.500.000 đồng','Giá 1,5 triệu đồng'))
        self.assertTrue(amounts.missing('1,6 triệu đồng','Giá 1,5 triệu đồng'))
    def test_units_cannot_be_invented(self):
        for line,source in [('4 triệu đồng','Có 4 triệu người'),('4 đô la','4 đồng'),('bốn triệu đồng','bốn nghìn đồng'),('99%','9%'),('bốn mét','bốn tỷ')]:
            self.assertTrue(amounts.missing(line,source),(line,source))
    def test_nonmonetary(self):
        for t in ('Một đồng nghiệp đang đi làm','một đồng minh','một đồng cỏ xanh','một đồng đội','trăm năm','một người bạn'):
            self.assertEqual(amounts.missing(t,'khung cảnh'),set(),t)
    def test_spoken(self):
        self.assertIn('bốn triệu đồng',shorts.speech('Tô cơm 4.000.000đ'))
        self.assertIn('chín mươi chín phần trăm',shorts.speech('Tăng 99%'))
        self.assertNotIn('k',amounts.normalize('200k'))
class Photos(Case):
    def test_filter_and_rerank(self):
        d=self.p/'the-nguon';d.mkdir()
        rows=[dict(kind='MO',text='Chọn máy nào?',file='00.png'),dict(kind='Y',text='Hi',file='01.png'),dict(kind='Y',text='Một chiếc máy ảnh nhẹ.',file='03.png',like_hint=87),dict(kind='DAP',text='Bạn có hay mang theo không?',file='03-1.png')]
        for z in rows:Image.new('RGB',(800,210),'#FFEADC').save(d/z['file'])
        write(self.p/'ocr-body.json',rows)
        beats=[dict(id=i,kind=tag,text=rows[k]['text']) for i,(tag,k) in enumerate([('open',0),('main',2),('reply',3)],1)]
        beats.append(dict(id=4,kind='take',text='Có thể mượn thử.'))
        raw=card_evidence.public(self.p,beats)
        self.assertEqual([x['file'] for x in raw.values()],['00.png','03.png','03-1.png'])
        self.assertEqual(raw[2]['like'],87);self.assertTrue(raw[2]['image'].startswith('data:image/jpeg;base64,'))
        other=self.p/'rev';other.mkdir()
        write(other/'ocr-body.json',rows);card_evidence.keep(other,beats,rows,old=self.p)
        beats[1]['text']='Tôi thích máy ảnh nhẹ hơn.'
        rev=card_evidence.public(other,beats)
        self.assertEqual(rev,raw)
        self.assertNotIn('ocrFile',beats[-1])
    def test_ambiguous_and_outside_files(self):
        z=dict(id=2,kind='main',text='Tập tành chụp ảnh.')
        r={'kind':'Y','text':z['text'],'file':'01.png'}
        card_evidence.attach([z],[r,dict(r,file='02.png')]);self.assertNotIn('ocrFile',z)
        self.assertEqual(card_evidence.proof_bytes(self.p,'../01.png'),b'')
        (self.p/'the-nguon').mkdir()
        f=self.p/'01.png';Image.new('RGB',(160,100)).save(f)
        (self.p/'the-nguon'/'01.png').symlink_to(f)
        self.assertEqual(card_evidence.proof_bytes(self.p,'01.png'),b'')
    def test_contact_filters(self):
        s='TIEU_DE | Thử máy\nMO | Mua máy nào bây giờ?\nY | 99 | Gửi ảnh về a@b.com được không?\nY | 3 | Máy gọn sẽ vừa túi hơn.\nDAP | Thử gọi 0912 345 678 nhé.\nKET | Mình sẽ đi mượn máy trước.\nHOI | Bạn chọn gì?'
        src=write(self.p/'story.txt',s)
        _,groups,flags=shorts.read_story(src)
        self.assertEqual(len(groups),1);self.assertEqual(len(flags),2);self.assertFalse(groups[0]['children'])
        src=write(src,s.replace('Mua máy nào bây giờ?','Gọi 0912345678'))
        self.assertRaises(ValueError,shorts.read_story,src)
class Review(Case):
    def test_needs_copy_change(self):
        s=dict(title='Tựa cũ',needsReview=True,beats=[dict(id=2,text='Chiếc xe ấy chạy rất xa.',kind='open',replaced=7),dict(id=5,text='Và rồi chuyện gì xảy ra?',kind='take')])
        edits=dict(title='Tựa mới',beats=[dict(v,replaceWith=5 if v['id']==2 else 2) for v in s['beats']])
        b=dict(kind='story',warnings=[])
        self.assertRaises(Problem,work.validate_script,s,edits,b,{2,5})
        edits['beats'][0]['text']='Thử nhìn chiếc xe đang đi qua.'
        got=work.validate_script(s,edits,b,{2,5})
        self.assertEqual([x['id'] for x in got['beats']],[5,2]);self.assertNotIn('needsReview',got)
    def test_contact_in_revisions(self):
        s=dict(title='Tựa',beats=[dict(id=2,text='Đang đọc bài.',kind='open')])
        for change in (dict(title='Gửi cho a@b.com',beats=s['beats']),dict(beats=[dict(id=2,text='Gửi vào a@b.com nhé.')])):
            self.assertRaises(Problem,work.validate_script,s,change,dict(kind='story'))
    def test_statement_review_is_advisory(self):
        self.assertTrue(verify_claims.matching_phrase('Cá voi trong vùng nước sâu','Con cá voi trong vùng nước sâu vừa xuất hiện.'))
        self.assertFalse(verify_claims.matching_phrase('Cá voi không sống ở trong vùng nước sâu','Con cá voi trong vùng nước sâu vừa xuất hiện.'))
        self.assertEqual(verify_claims.sentences('Đố bạn đây là gì? Mình thích cách kể chuyện này. Bầu trời trên cao có màu xanh.'),['Bầu trời trên cao có màu xanh.'])
    def test_rejects_unsupported_film_events(self):
        facts=['Ivan tóc đỏ đứng trước cửa tầng hầm.','Anh nghe tiếng máy.','Có một vụ nổ.','Ivan đứng cạnh đống gạch vụn.','Ivan lên đường trên chiếc xe có hai ống lớn.']
        b=dict(method='film',kind='story',assets=[])
        for line in ('Bạn đoán 20 năm sau Ivan sẽ làm gì?','Ivan không dám bước vào tầng hầm phải không?'):
            self.assertLess(film_voice.score(line,facts,'open',b),0)
        self.assertLess(film_voice.score('Mình thích nhất là lúc Ivan lên xe cứu thương, mang theo vết thương lòng.',facts,'take',b),0)
        self.assertGreater(film_voice.score('Bạn có thấy Ivan đang đứng trước cửa tầng hầm không?',facts,'open',b),0)
    def test_known_movie_callback_not_inserted_blindly(self):
        facts=['Nắng chiếu xuống thung lũng.','Cô bé mặc áo đỏ và chú chó.','Rừng tối và lạnh.','Đầu gậy có ánh sáng màu cam.','Ánh sáng cam hắt lên mặt cô bé.','Nắng trên sườn núi.']
        b=dict(kind='story',method='film',assets=[],topic={'title':'Bản thử'})
        fake=lambda *a,**kw:'Bạn đoán hai mươi năm sau cô bé này sẽ làm gì?\nMình thích màu cam hắt lên mặt cô bé. Nó gợi lại cái nắng chiếu xuống thung lũng ở đầu phim.'
        rows=[dict(id=i,fact=t) for i,t in enumerate(facts)]
        script={'title':'Ánh sáng','beats':[dict(id=i,text=t) for i,t in enumerate(facts)]}
        out=film_voice.apply(self.p,b,dict(guides=False),script,dict(selected=rows,source='fieldnotes'),[dict(id=i,usable=True) for i in range(6)],fake)
        self.assertEqual(out['beats'][0]['text'],facts[0])
        self.assertIn('mình thích',out['beats'][-1]['text'].lower())
        self.assertEqual(script['beats'][-1]['text'],facts[-1])
