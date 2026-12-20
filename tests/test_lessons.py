"""Preferences, real headline failures and timed evidence, no downloads or model loads."""
from test_engine import Case,core,read,write,scout,main,opinion,mock,Problem,np
from datetime import datetime,timedelta,timezone
from email.utils import format_datetime
import unicodedata
import lessons,film_motif,movie_essay,alignment,framing,word_review,fieldnotes

class Notes(Case):
    def setUp(self):
        super().setUp()
        patch=mock.patch.object(lessons,'DATA',self.p);patch.start();self.addCleanup(patch.stop)
        self.save=dict(action='saveLesson',channel='Bếp cá',category='food',text='So sánh động tác ở đầu và cuối.',unless='Đoạn chỉ có một cảnh.')
    def test_scopes_and_normalization(self):
        r=lessons.options(self.save)['notes']['food']
        self.assertEqual(r['text'],self.save['text'])
        self.assertEqual(r['unless'],self.save['unless'])
        self.assertEqual(lessons.get(unicodedata.normalize('NFD','BẾP CÁ'),'food')['id'],r['id'])
        for channel,kind in [('Bep ca','food'),('Bếp cá','film'),('','food')]:
            self.assertEqual(lessons.get(channel,kind),{})
        p=lessons.where('../../Bếp cá','food')
        self.assertEqual(p.parent.parent,self.p/'Cach-ke')
        self.assertNotIn('Bếp',str(p))
        self.assertEqual(len(list((self.p/'Cach-ke').rglob('*.json'))),1)
    def test_cannot_overwrite_newer_note(self):
        r=lessons.options(self.save)['notes']['food']
        self.assertRaises(Problem,lessons.options,self.save)
        s=lessons.options(dict(self.save,text='Bắt đầu bằng câu hỏi.',version=r['id']))['notes']['food']
        self.assertNotEqual(r['id'],s['id'])
        self.assertRaises(Problem,lessons.options,dict(self.save,clear=True,version=r['id']))
        notes=lessons.options(dict(self.save,clear=True,version=s['id']))['notes']
        self.assertFalse(notes);self.assertFalse(lessons.where('Bếp cá','food').exists())
    def test_deliberate_application(self):
        lessons.options(self.save)
        b=dict(kind='story',method='commons',topic={'kind':'food'})
        o=core.safe_options({'channel':'Bếp cá'});job=self.make_job()
        with mock.patch.object(lessons,'step'):
            for mode,k in [('revise',o),('auto',dict(o,focus='Góc riêng')),('query',dict(o,useLessons=False)),('auto',dict(o,channel='Khác'))]:
                lessons.attach(job,b,k,mode)
                self.assertFalse((job/'lesson.json').exists())
            lessons.attach(job,dict(b,method='txt'),o,'local');self.assertFalse((job/'lesson.json').exists())
            lessons.attach(job,b,o,'retry')
        applied=lessons.effective(job,o)
        self.assertIn(self.save['text'],applied['focus']);self.assertIn(self.save['unless'],applied['focus'])
        self.assertFalse(applied['guides']);self.assertTrue(o['guides'])
        for override in [dict(o,focus='Đổi ý'),dict(o,useLessons=False),dict(o,channel='Kênh khác')]:
            self.assertEqual(override,lessons.effective(job,override))
        self.assertIsNone(lessons.effective(job,None))
        write(job/'edits.json',{});self.assertEqual(o,lessons.effective(job,o))
    def test_bad_data(self):
        for d in [dict(text=True),dict(text=['a']),dict(text='x'*123),dict(text=' '),dict(text='Gọi 123456789'),
                  dict(text='www.test.example'),dict(text='x <abc>'),dict(unless='b'*46),dict(unless={}),
                  dict(channel='v'*33),dict(category='../../local'),dict(category=None),dict(category=['food'])]:
            with self.subTest(d=d):self.assertRaises(Problem,lessons.options,dict(self.save,**d))
        parent=self.p/'Cach-ke';parent.symlink_to(self.p,target_is_directory=True)
        self.assertRaises(Problem,lessons.options,self.save)
    def test_other_kinds(self):
        self.assertEqual(lessons.category({'kind':'story','method':'ocean'}),'ocean')
        self.assertEqual(lessons.category({'kind':'threads','method':'photos'}),'threads')
        self.assertEqual(lessons.category({'kind':'story','method':'film','topic':{'kind':'anime'}}),'anime')
        self.assertEqual(lessons.category({'kind':'story','method':'local','topic':{'kind':'local'}}),'local')
        self.assertEqual(lessons.category({'kind':'story','method':'commons','kitchen':True}),'food')
    def test_corrupt_or_crossed_data(self):
        lessons.options(self.save)
        path=lessons.where('Bếp cá','food')
        item=read(path)
        for change in ({'channel':'Một kênh khác'},{'rule':{'when':'Phim','do':'Gợi mở một câu hay','because':'test'}},
                       {'category':'other'},{'rule':{'when':'Ẩm thực','do':'http://x.edu','because':'test'}},{'rule':None}):
            write(path,dict(item,**change));self.assertEqual({},lessons.get('Bếp cá','food'))

class SavedHeadlines(Case):
    def setUp(self):
        super().setUp()
        patch=mock.patch.object(scout,'DATA',self.p);patch.start();self.addCleanup(patch.stop)
        with mock.patch.object(scout,'recent_threads',return_value=[]),mock.patch.object(scout,'fetch',return_value=b'<rss/>') as net:
            scout.thread_news();self.url=net.call_args.args[0]
        self.cut=datetime.now(timezone.utc)
        link='https://news.google.com/rss/articles/unit-test'
        self.item=dict(kind='threads',topicType='headline',id=core.key('threads'+link),metricUrl=self.url,link=link,
            moment=format_datetime(self.cut-timedelta(hours=2)),observed=self.cut.isoformat(),metric='#5 trong kết quả  ·  1 giờ trước',
            postText='Mình vừa đi đến cửa mới nhớ ra là quên chìa khóa ở nhà.')
        self.f=self.p/'topics'/(self.item['id']+'.json')
    def test_fresh_cache_is_labelled(self):
        write(self.f,self.item)
        with mock.patch.object(scout,'fetch',side_effect=AssertionError('network')):
            rows=scout.thread_news()
        self.assertEqual(len(rows),1);self.assertTrue(rows[0]['cachedHeadline'])
        self.assertEqual(rows[0]['metric'].count('đã lưu'),1)
        self.assertEqual(rows[0]['observed'],self.item['observed'])
        self.assertFalse(scout.recent_threads(self.url+'X',3))
    def test_429(self):
        older=dict(self.item,observed=(self.cut-timedelta(minutes=27)).isoformat())
        write(self.f,older)
        with mock.patch.object(scout,'fetch',side_effect=Problem('HTTP 429')) as fetch:
            self.assertEqual(scout.thread_news()[0]['id'],older['id']);self.assertEqual(fetch.call_count,1)
            write(self.f,dict(older,observed=(self.cut-timedelta(hours=25)).isoformat()))
            self.assertRaises(Problem,scout.thread_news)
    def test_invalid_caches(self):
        for edit in [dict(id='incorrect'),dict(moment=format_datetime(self.cut-timedelta(days=5))),
                     dict(observed=(self.cut+timedelta(days=1)).isoformat()),dict(kind='film'),dict(topicType='meta'),
                     dict(link='file:///tmp'),dict(when='bad',metric='recent'),dict(moment=''),dict(postText=None)]:
            write(self.f,dict(self.item,**edit));self.assertFalse(scout.recent_threads(self.url,3))

class EditorialCases(Case):
    def test_vi_sentence_boundaries(self):
        b={'kind':'threads','method':'opinion'}
        for x in ['Nói lại như trò chuyện cho mượt mà.','Bạn có bao giờ cảm thấy câu này nghe cứng không?']:
            self.assertFalse(opinion.bad(x,b),x)
        for x in ['Bạn ấy cảm thấy chuyện này rất đáng buồn.','Người ta giải thích chuyện này mà.',
                  'Một bạn nói đến mức nào là khi dịch tiếng Anh.','Mình cũng hay gõ nhầm từ này lắm.',
                  'Khách gọi trà lê khiến người bán bối rối.']:
            self.assertTrue(opinion.bad(x,b),x)
        self.assertFalse(opinion.first_person('Một bạn nhận ra mình viết tiếng Việt chưa trôi chảy.'))
        self.assertTrue(opinion.first_person('Một bạn và mình vừa xem phim.'))
        self.assertTrue(opinion.first_person('Tôi nhận ra mình không hiểu câu đó.'))
    def test_self_deprecating_metaphor(self):
        s='Khoảnh khắc t nhận ra t khuyết tật tiếng Việt đến mức nào là khi t dịch một đoạn văn tiếng Anh sang tiếng Việt.'
        b={'kind':'threads','method':'headline','context':s}
        self.assertFalse(opinion.quote(b))
        rendered=opinion.request(b,{})[1]['bài']
        self.assertIn('đoạn văn tiếng Anh',rendered);self.assertNotIn('khuyết tật',rendered);self.assertNotIn('đến mức nào là khi',rendered)
        b['context']='Một người khuyết tật đang tự học tiếng Anh qua radio.'
        self.assertIn('khuyết tật',opinion.request(b,{})[1]['bài'])
    def test_order_roles_no_inversion(self):
        for orig,ready,wanted in [('Làm trà tắc chuẩn bị mấy tiếng đồng hồ Khách chỉ gọi trà lê','trà tắc','trà lê'),
                ('Làm sẵn bánh mì cả buổi, khách lại gọi bánh cuốn.','bánh mì','bánh cuốn')]:
            b={'kind':'threads','method':'headline','context':orig}
            self.assertEqual(opinion.contrast(b),(ready,wanted))
            self.assertTrue(opinion.order_errors(b,f'Chuẩn bị {wanted} nhưng khách muốn {ready}.'))
            self.assertFalse(opinion.order_errors(b,f'Đã làm {ready}, khách lại chọn {wanted}.'))
            self.assertTrue(opinion.order_errors(b,f'Khách gọi {wanted} vì đã hết hàng {ready}.'))
        self.assertIsNone(opinion.contrast({'context':'Chưa làm trà tắc thì khách gọi trà lê.'}))
    def test_language_preflight_preserves_source(self):
        x='Tại sao ai cũng chửi nhau thế này, nói cái đéo gì cũng sai?'
        self.assertLess(scout.reply_value(dict(topicType='headline',title=x)),0)
        doc=dict(title='Tên',beats=[dict(text='Chào bạn'),dict(text=x)])
        self.assertIn('câu 2',word_review.check(doc));self.assertEqual(x,doc['beats'][1]['text'])
        for s in ['Các buổi tối, cả nhà mình ăn cơm chung.','Con cá lớn này đang ở đâu?','Rau má có màu xanh.','Chúng tôi đến phòng tập.']:
            self.assertFalse(word_review.flagged(s),s)
    def test_shot_and_word_cues(self):
        ident='42e77df6ebc4661a9ace9aa71f57823a9c0e4154dd216388d58b3f2e367daf34'
        a={'method':'ocean','assets':[{'sha256':ident}]}
        c={'anchor':31.8,'end':35.1}
        self.assertEqual(framing.feature_framing(c,a,'Bạn thấy vây lưng ở đâu?')['guard'],'dorsal')
        self.assertFalse(framing.feature_framing(c,a,'Hãy nhìn vào mắt nó.'))
        self.assertFalse(framing.feature_framing(dict(c,end=41),a,'Vây lưng nhô lên.'))
        self.assertEqual(alignment.cues(['Vây lưng ở đâu?','Đây là vây lưng.','Không có chi tiết.'])[0][-1],[0,1])
        shots=[{'at':31},{'at':49}]
        score=alignment.feature_bonus(a,shots,'dorsal',np.array([0.,.02]))
        self.assertGreater(score[0],score[1])
        a['assets'][0]['sha256']='0'*64
        self.assertFalse(framing.feature_framing(c,a,'Bạn thấy vây lưng ở đâu?'))
    def test_true_commentary_and_edition(self):
        self.assertFalse(movie_essay.commentary(['Emo không biết rằng đôi chân mình đang đứng trên sải chân.','Emo nói mình không thấy gì.']))
        self.assertTrue(movie_essay.commentary(['Mình cứ tưởng lần nào hai người cũng hiểu nhau.']))
        book=next((sha,v) for sha,v in fieldnotes.EDITIONS.items() if v[0]=='Elephants Dream')
        b=dict(kind='story',method='film',assets=[{'sha256':book[0]}],topic={'archive':'ElephantsDream'})
        self.assertTrue(movie_essay.issues('Ông và cậu bé đi qua sải chân.',b))
        movie_essay.attach(b);movie_essay.attach(b)
        self.assertEqual(len(b['references']),2);self.assertIn('Silvia Pfeiffer',b['references'][0]['source'])
        self.assertIn('4.0',b['references'][0]['licenseURL'])
        rows=[dict(id=i,at=t,fact=f) for i,(t,f,_) in enumerate(book[1][1],1)]
        for n in (6,10,14):
            bank=film_motif.plan(rows,book[1][0],n)
            self.assertGreaterEqual(len(bank),9)
            self.assertEqual([h[0]['id'] for h in bank],sorted(h[0]['id'] for h in bank))
            self.assertFalse(film_motif.plan(rows[2:],book[1][0],n))
        b['assets'][0]['sha256']='c'*64
        self.assertFalse(movie_essay.issues('Ông và cậu bé.',b))
