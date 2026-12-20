"""Independent source filtering and blind-comparison boundaries, all offline."""
from test_engine import Case,core,scout,acquire,comparison,main,mock,Problem,write
import parks,footage,cap_plan,net
from contextlib import redirect_stdout
import io

class Parks(Case):
    ident='16A1C44D-155D-451F-67F024E7A70CD056'
    detail='https://www.nps.gov/media/video/view.htm?id='+ident
    video='https://www.nps.gov/nps-audiovideo/legacy/yell/'+ident+'/yell-Bison004_1280x720.mp4'
    page=parks.pages('bison')[0]
    source=f'''<meta property="og:title" content="Bison Calf" />
<meta property="og:description" content="Location&#x3a; Lamar Valley&#xa;Copyright Info&#x3a; Public domain&#xa;Frame&#x3a; 1920" />
<meta property="og:video" content="{video}" />
<h2 class="Multimedia__Subheading">Duration</h2>
<p>1 minute 43 seconds</p>
<p class="Multimedia__Credit">NPS/Neal Herbert</p>'''
    def parse(self,s):return parks.parse(s,'Bò rừng Mỹ',self.page,self.detail)
    def test_specific_credit_and_page(self):
        v=self.parse(self.source)
        self.assertIn('Neal Herbert',v['author'])
        self.assertEqual((v['duration'],v['url'],v['lurl']),(103,self.video,parks.RIGHTS))
        self.assertIn('Lamar Valley',v['description'])
        for old,new in [('Public domain','Copyrighted'),('NPS/','Someone/'),('NPS/','NPS/©'),('Herbert','Herbert, licensed to NPS'),('Bison Calf','Bear'),('nps.gov','nps.gov.example.com'),('720.mp4','720.mp4.exe'),('720.mp4','720.mp4?token=123'),('1 minute 43','4')]:
            self.assertFalse(self.parse(self.source.replace(old,new)),new)
        self.assertFalse(parks.parse(self.source,'Wolf',self.page,self.detail))
        self.assertFalse(parks.parse(self.source,'Bison',self.page,self.detail.replace('nps.gov','example.com')))
        self.assertFalse(parks.pages('Bison steak'))
    def test_cache_only_from_approved_page(self):
        with mock.patch.object(parks,'DATA',self.p),mock.patch.object(parks,'get',side_effect=['<meta itemprop="embedURL" content="'+self.detail+'">',self.source]) as get:
            self.assertFalse(parks.lookup('wolf',self.page));get.assert_not_called()
            self.assertTrue(parks.lookup('bison',self.page));self.assertTrue(parks.lookup('bison',self.page))
            self.assertEqual(get.call_count,2)
    def test_no_fabricated_growth(self):
        with mock.patch.object(scout,'interest',return_value=[]),mock.patch.object(footage,'catalog',return_value=[]):
            rows=scout.collected('wild')
        self.assertTrue(any(t.get('park') for t in rows))
        self.assertTrue(any(t.get('actionStudy') for t in rows))
        self.assertTrue(all((t.get('park') or t.get('actionStudy')) and t['topicType']=='stock' and 'week' not in t and 'growth' not in t for t in rows))
        live=scout.topic('wild','Thật','Wikipedia EN','Có số liệu','https://en.wikipedia.org/wiki/Example',week=18000,growth=50,topicType='views')
        with mock.patch.object(main,'library',return_value=[]):
            self.assertEqual(main.choose({'items':rows+[live]},'wild')[0],live)
    def test_named_footage(self):
        for vietnamese,english,title in [('Nòng nọc','Tadpole','Tadpoles Eating'),('Bọ que','Phasmatodea','Stick insect'),('Thỏ','Rabbit','Newborn Bunnies'),('Bọ rùa','Coccinellidae','Ladybugs/Ladybirds'),('Kiến lửa','Fire ant','Fire Ants'),('Mòng biển','Gull','Seagulls')]:
            valid=dict(title=title,licenseurl='https://creativecommons.org/licenses/by/4.0/')
            for query in [vietnamese,english]:
                self.assertEqual(footage.listings(query,[valid,dict(valid,title='Toy '+title)]),[valid],query)
    def test_independent_video_only(self):
        p=write(self.p/'test.mp4','a'*12000)
        v=self.parse(self.source)
        with redirect_stdout(io.StringIO()),mock.patch.object(acquire,'commons',side_effect=AssertionError) as commons,mock.patch.object(footage,'candidates',side_effect=Problem('429')),mock.patch.object(parks,'candidates',return_value=[v]),mock.patch.object(acquire,'cached',return_value=(p,False)),mock.patch('context.collect',return_value=[]):
            b=acquire.stock(dict(title='Bison',query='Bison',kind='wild'),30,True,False,True)
        self.assertEqual(b['assets'][0]['detailURL'],self.detail);commons.assert_not_called()
    def test_reject_preview_in_auto(self):
        with redirect_stdout(io.StringIO()),mock.patch.object(acquire,'commons',return_value=[]),mock.patch.object(footage,'candidates',return_value=[dict(height=300)]),mock.patch.object(acquire,'cached') as c:
            self.assertRaisesRegex(Problem,'720p',acquire.stock,dict(title='Thỏ',query='Rabbit',kind='wild'),30,True,False,True)
            c.assert_not_called()

class Direction(Case):
    def rows(self):
        return [dict(start=3000*i,end=3000*i+3000,words=[3000*i+1260],wide=i==1,camera='detail',speech='Nhớ lúc ban đầu không?' if i>=3 else 'Chi tiết nằm trong tay.') for i in range(7)]
    def test_plan_keeps_timing(self):
        r=self.rows()
        e=cap_plan.parse('1 | CẬN | 4 | Chi tiết trong tay\n1 | CAN | 1 | Không lặp lại.\n2 | CAN | 2 | Không phóng hình rộng.\n4 | NHẮC | 1 | Bàn tay ban đầu.\n6 | NHAC | 3 | Chỉ nhắc lại một lần.',r)
        self.assertEqual(len(e),2);self.assertEqual((e[0]['startMs'],e[0]['sourceMs'],e[0]['fromShot']),(1260,1260,1))
        self.assertEqual((e[1]['kind'],e[1]['fromShot'],e[1]['shot']),('NHAC',1,4))
        for a in e:
            self.assertGreaterEqual(a['sourceMs'],r[a['fromShot']-1]['start'])
            self.assertLessEqual(a['sourceMs']+a['durationMs'],r[a['fromShot']-1]['end'])
            self.assertLessEqual(a['startMs']+a['durationMs'],r[a['shot']-1]['end'])
    def test_reject_bad_cues(self):
        r=self.rows();r[5]['end']=r[5]['start']+1400;r[6]['camera']='skip'
        lines=['3 | NHAC | 1 | Không có dấu nhắc','0 | CAN | 1 | Số không','11 | CAN | 1 | Ngoài khung','6 | CAN | 6 | Cảnh quá ngắn','7 | CAN | 7 | Không dùng','4 | NHAC | 5 | Nguồn tương lai','1 | CAN | 1 | https://example.org','5 | NHAC | 2 | Khung nguồn rộng','4 | NHAC | 3 | Hình vừa chiếu']
        self.assertFalse(cap_plan.parse('\n'.join(lines),r))
        self.assertEqual(len(cap_plan.parse('4 | NHAC | 1 | www.example.org\n5 | NHAC | 1 | Nhắc lại câu mở',r)),1)
    def test_blind_output(self):
        m={k:1 for k in ('duration','durationDeltaMs','maxDelayMs','aligned','sameShots','audioMatches','audioSamples','imageSamples')}
        d=dict(job='j',id='p',at='d',title='video',group='wild',type='capcut',variants={'A':{'engine':'local','path':'private'},'B':{'engine':'capcut','sha':'private'}},scope='B = CapCut',audit='private',metrics={**m,'log':'private'})
        a=comparison.public(d)
        self.assertNotIn('private',str(a));self.assertFalse(a['scope']);self.assertFalse(a['voted']);self.assertNotIn('labels',a)
        d['scope']='Chữ và hình';self.assertEqual(comparison.public(d)['scope'],'Chữ và hình')
        d['vote']={'choice':'A'};self.assertEqual(comparison.public(d)['labels']['A'],'AI local')


class ThreadsAuto(Case):
    def test_seed_default_and_manual(self):
        import threads_read
        row=dict(id='12345',text='Có ai thích nuôi một con mèo ngay trong phòng khách nhà mình không?',permalink='https://www.threads.com/@phim/post/ABCDEF',timestamp='2026-11-29T13:45:00+00:00',has_replies=True)
        inputs=dict(data=[row,dict(row,id='9999',permalink='https://example.com/'),dict(row,id='abc')])
        with mock.patch.object(scout,'trend_vn',return_value=[{'title':'https://example.org'},{'title':'ăn đêm'}]),mock.patch.object(threads_read,'read_api',return_value=inputs) as api:
            rows=scout.collected('threads','','TEST-ONLY')
            self.assertEqual(len(rows),1);self.assertEqual(api.call_count,2)
            self.assertTrue(rows[0]['hasReplies']);self.assertNotIn('TEST-ONLY',str(rows))
            self.assertEqual(rows[0]['searchTerm'],'ăn đêm');self.assertNotIn('likes',str(rows))
            self.assertIn('since',api.call_args.args[1])
            api.reset_mock()
            scout.official_threads('chuyện hôm nay','TEST-ONLY')
            self.assertEqual(api.call_count,1)
            self.assertNotIn('since',api.call_args.args[1]);self.assertEqual(api.call_args.args[1]['q'],'chuyện hôm nay')
    def test_read_permission_only(self):
        import threads_read
        with mock.patch.object(scout,'trend_vn',side_effect=Problem('429')),mock.patch.object(threads_read,'read_api',side_effect=RuntimeError('HTTP 401')) as api:
            self.assertEqual(len(scout.discussion_seeds()),2)
            self.assertRaisesRegex(Problem,'401',scout.official_threads,'','TEST-ONLY')
            self.assertEqual(api.call_count,1)
    def test_only_observed_replies(self):
        req=dict(action='auto',kind='threads');o=core.safe_options(dict(requireReplies=True))
        x=dict(kind='threads',id='first',title='Một');y=dict(x,id='second',title='Hai')
        with redirect_stdout(io.StringIO()),mock.patch.object(scout,'scan',return_value=dict(items=[x,y])) as scan,mock.patch.object(main,'choose',return_value=[x,y]),mock.patch.object(main,'library',return_value=[]),mock.patch.object(acquire,'acquire',side_effect=[dict(kind='threads',method='opinion'),dict(kind='threads',method='conversation',discussion={'replies':[{'text':'Bình luận có thực trong kiểm thử'}]})]):
            self.assertRaisesRegex(Problem,'phản hồi thật',main.source,req,self.p,o,'')
            scan.assert_not_called()
            bundle=main.source(req,self.p,o,'TEST-ONLY')
        self.assertEqual(bundle['method'],'conversation')
        self.assertEqual(core.read(self.p/'acquisition.json')['selected']['id'],'second')
        self.assertNotIn('TEST-ONLY',(self.p/'acquisition.json').read_text())

class Pace(Case):
    def test_packing_cannot_drop_the_payoff(self):
        from brief import pack_lines
        x=['Điều gì vừa xảy ra trên hoa?', 'Bạn thử nhìn kỹ một chút.', 'Một con ong đang gom phấn.', 'Phấn bám quanh thân con ong.', 'Một phần phấn được đem về tổ.', 'Phần khác lại theo ong sang bông tiếp theo.']
        for count in (3,4,5,6,10):
            y=pack_lines(x,count)
            self.assertEqual(' '.join(y),' '.join(x))
            self.assertEqual(x[0],y[0]);self.assertLessEqual(len(y),count)
        self.assertRaises(Problem,pack_lines,x,1)
        self.assertRaises(Problem,pack_lines,x+[x[1]*15],3)
    def test_whole_sentence_vs_cutoff(self):
        import writer
        b=dict(topic={'title':'Nội dung'},kind='story',method='commons')
        outline=dict(selected=[dict(id=i) for i in (1,2,3)])
        start='Ong mang gì sang bông tiếp theo?\n1 | Lúc ong đậu trên hoa bạn thấy gì?\n2 | Phấn hoa dính quanh cơ thể con ong.\n3 | '
        s=writer.from_script(start+'Hạt phấn có thể theo nó sang bông kế tiếp mà không ai hay.',b,outline,'narration')
        self.assertEqual(len(s['beats']),3)
        self.assertRaises(Problem,writer.from_script,start+'Con ong còn định đem theo thật nhiều phấn để.',b,outline,'narration')

class VisualReview(Case):
    def test_visual_change_after_reference(self):
        from broll import align_change
        lines=['Bê con chào đời.', 'Lông có màu đỏ cam.', 'Vì màu sắc này, nó có tên riêng.', 'Để ý bộ lông này nhé.', 'Sau vài tháng, lông chuyển sang nâu sẫm.', 'Sừng cũng mọc dài.']
        self.assertEqual(align_change('A A B B B B', lines, {'A': [],'B': []}),'A A A A B B')
        self.assertEqual(align_change('AACCCC', lines, {'A': [],'C': []}),'A A A A C C')
    def test_do_not_retime_unrelated_or_invalid_sequence(self):
        from broll import align_change
        lines=['Lúc đầu.', 'Góc quay đổi khác.', 'Sau đó nó chuyển dần sang màu xanh.']
        self.assertEqual(align_change('A B B', lines, 'AB'),'A B B')
        lines[1]='Hãy nhìn màu này.'
        for marks,reels in [('A B A','AB'),('A B C','ABC'),('A A B','AB'),('A B B corrupt','AB'),('A B','AB'),('A B B','AC')]:
            self.assertEqual(align_change(marks,lines,reels),marks)
    def test_assign_reels(self):
        import broll
        bank=[dict(id=k+1,kind='video',at=k*3,asset=k//5,seen='Observed item',usable=True,quality=19) for k in range(10)]
        x=broll.choose_reels('A A A B B',bank,5)
        self.assertEqual(len(x),5);self.assertEqual([bank[i-1]['asset'] for i in x],[0,0,0,1,1])
        self.assertEqual(x,sorted(set(x)))
        for raw in ('A A A B C','A B A B B','A A A A A','A A B','A A A A B. visit a link','1 2 3 4 5'):
            self.assertFalse(broll.choose_reels(raw,bank,5))
        for raw in ('1,2,3,3,11','1,2,3,4,5','5,4,3,2,1','1,2,3,7,11','1,2,3,6,10 prose'):
            self.assertFalse(broll.parse(raw,bank,5))
        self.assertEqual(broll.parse('1, 2, 3, 6, 10',bank,5),[1,2,3,6,10])
    def test_caption_position_from_salient_rows(self):
        from attention import caption_area
        def samples(i):
            a=[0]*32;a[i]=10000
            return [dict(object=dict(y=a),attention=dict(y=a))]*3
        self.assertEqual(caption_area(samples(22),1920)['captionEdge'],'top')
        self.assertEqual(caption_area(samples(4),1920)['captionEdge'],'bottom')
        self.assertEqual(caption_area(samples(14),1920)['captionEdge'],'bottom')
        self.assertEqual(caption_area([dict(object={'y':[11111]})],1920),{})
    def test_no_rerouting_approved_scripts(self):
        from broll import review
        s=dict(beats=[dict(id=i,text='Câu đã duyệt.')for i in range(5)],model='Qwen3.6-35B-A3B',edited=True)
        with mock.patch('writer.ask',side_effect=AssertionError):
            self.assertIs(review(self.p,dict(method='commons',assets=[{},{}]),s),s)
