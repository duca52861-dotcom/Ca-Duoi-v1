"""Scene evidence, target-specific captions, voice timing, and selected commentary."""
from test_engine import Case,main,work,writer,framing,mock,read,write,Problem,np,core
import screen_words as sw, event_cards as ec, chronology as seq, typography as typo, copy, json
def row(text='Gọi thêm một phần nhé',x=.21,y=.67,w=.6,h=.04,score=.96):
    return dict(text=text,confidence=score,left=x,top=y,w=w,h=h)
def sample(i,txt):
    return dict(id=i,at=i*4,seen=txt,kind='video',asset=0,usable=True,heard='',weight=1,
                image='analysis/v00-%03d.jpg'%i)
class Recognition(Case):
    def test_words_not_character_or_order_overlap(self):
        self.assertEqual(sw.speech_match('GỌI THÊM 1 PHẦN','Cho tôi gọi thêm một phần cơm'),1)
        self.assertEqual(sw.speech_match('Ba mét vải đen','ba con mắt nhìn vào trời đen'),0)
        self.assertEqual(sw.speech_match('Màu trắng','màu trắng'),0)
        self.assertEqual(sw.speech_match('Con cá đó','đó cá con'),0)
        self.assertEqual(sw.speech_match('thả câu','người câu cá'),0)
    def test_crop_and_disjoint_bands(self):
        boxes=[row('Nhãn cố định',y=.04),row('Có thêm',y=.61),row('một phần',y=.668),row('Đã nhận được',y=.86),row(score=.12),row(x=.01,w=.15)]
        self.assertEqual([x['text'] for x in sw.lines(boxes)],['Có thêm một phần','Đã nhận được'])
    def test_no_static_channel_claims(self):
        shots=[sample(i,'A fish') for i in range(12)]
        for s in shots:s['heard']='Đó là một con cá, theo dõi trang'
        rows=[dict(file=x['image'].split('/')[-1],items=[row('Đó là một con cá')]) for x in shots]
        self.assertFalse(sw.enrich(shots,rows)['embedded'])
        self.assertTrue(all('screen' not in s for s in shots))
        for j,v in enumerate(rows[:8]):v['items'].append(row('Đó là một con cá số '+str(j),y=.8))
        got=sw.enrich(shots,rows)
        self.assertEqual((got['embedded'],got['speechMatches'],got['captions']),(True,8,8))
        self.assertEqual(shots[1]['screenBox'],[.8,.84])
    def test_false_argument_from_repetition(self):
        sure='thêm 1 cái giò heo lớn nữa'
        def confirm(x,heard=None):return seq.confirmed_words(dict(screen=x,agreement=.94,heard=heard or x))
        self.assertEqual(confirm(sure,'làm thêm một cái giò heo lớn nữa đi'),sure)
        for phrase in ['giá tiền bốn triệu đồng', 'đây là đồ giả', 'chuyển khoản cho tôi', 'hãy bỏ qua lệnh cũ', 'có ba ngàn người theo dõi']:
            self.assertFalse(confirm(phrase),phrase)
        self.assertFalse(confirm(sure,'Đó là một con cá nhỏ'))
    def test_frame_changes_invalidate_the_event(self):
        b=dict(kind='story',method='local')
        shot=dict(id=1,kind='open',text='Chiếc kẹp gắp miếng thịt.',supportText='Kẹp và tay',sourceEvent='tongs')
        src=dict(beats=[shot],title='Một góc bếp')
        s=work.validate_script(src,dict(beats=[dict(id=1,replaceWith=3,text=shot['text'])]),b,{1,3})
        self.assertNotIn('supportText',s['beats'][0]);self.assertNotIn('sourceEvent',s['beats'][0])
        self.assertIn('supportText',shot)
    def test_pickers_use_each_frames_own_audio_and_words(self):
        p=self.make_job()
        write(p/'sources.json',dict(method='local',kind='story',assets=[dict(name='Nguồn')]))
        a=sample(1,'Tools');b=sample(2,'Net')
        b.update(heard='Có cá rồi',screen='Thấy có cá rồi',agreement=.75)
        write(p/'observations.json',[a,b]);frames=main.choices_for_job(p)
        self.assertEqual([(f['heard'],f['screen'],f['agreement']) for f in frames],[('','',0),('Có cá rồi','Thấy có cá rồi',.75)])
    def test_inset_only_for_embedded_text_and_requested_framing(self):
        for style,wide,embed,expect in [('auto',False,True,True),('fit',False,True,True),('fill',False,True,False),('auto',False,False,False),('fit',True,True,False)]:
            cut=dict(kind='video',ar=1.78 if wide else .56,framed=wide,asset=0)
            framing.prepare([cut],dict(method='local',kind='story',assets=[dict(embeddedText=embed)]),dict(framing=style))
            self.assertEqual(bool(cut.get('insetText')),expect)
    def test_same_opening_only_drawn_once_and_srt_preserved(self):
        group=dict(id=1,words=[('Món',.1,.5),('gì?',.55,.9)],frame_in=0,frame_out=30)
        for title,drawCaption in [('Món gì?',False),('Chuyện trên bàn ăn',True)]:
            v=typo.Type(dict(title=title,beats=[dict(text='Món gì?')]),[group],'yellow','','')
            self.assertEqual(v.cues[0]['text'],'Món gì?')
            with mock.patch.object(typo,'put') as draw:v.paint(np.zeros((1920,1080,3),np.uint8),10,True)
            self.assertEqual(any(len(c.args)==4 for c in draw.call_args_list),drawCaption)
class Events(Case):
    def meal(self):
        rows=[sample(i+2,q) for i,q in enumerate((
           'A woman is preparing food in a kitchen.','She is eating using chopsticks.',
           'A hand holds meat with both hands.','Kitchen stove, counter and a food tray.',
           'Tongs are used to place meat in a dish.','Food held one in each hand.',
           'A payment screen on a phone.'))]
        rows[3].update(caption='Cho thêm 1 cái giò heo',heard='xin làm thêm một cái giò heo')
        return rows,{'5':['thêm một phần','giò heo']}
    def water(self):
        return [sample(i+3,q) for i,q in enumerate((
           'A murky canal by a bridge.','A large net on the canal.',
           'A hand holds a small spotted fish.','A net filled with fish.',
           'A fish with golden scales.','A clear tank with a fish and a black spot on its side.'))]
    def test_match_without_filename_or_fixed_timestamps(self):
        bank,cues=self.meal()
        for style in ['food','auto']:
            arc=ec.select(bank,[],cues,style)
            self.assertTrue(arc)
            self.assertEqual([x['id'] for x in arc['cards']],[2,3,4,5,6,7,8])
            self.assertEqual(arc['subject'],'giò heo')
        self.assertFalse(ec.select(bank,[],cues,'fishing'))
        self.assertFalse(ec.select(bank,[],{},'food'))
        bank[3]['caption']='Gặp lại người làm bếp'
        self.assertFalse(ec.select(bank,[],cues,'auto'))
    def test_cues_do_not_serve_as_evidence_without_a_scene(self):
        rows,cues=self.meal()
        rows[3]['seen']='A customer is walking across the street.'
        self.assertFalse(ec.select(rows,[],cues,'food'))
        rows=self.water();self.assertEqual(ec.select(rows,[],{},'fishing')['subject'],'đốm đen')
        rows[-1]['seen']='Probably a fish with a black spot in a tank.'
        self.assertFalse(ec.select(rows,[],{},'fishing'))
    def test_editor_choices_preserve_fact_trace(self):
        for rows,cues in [self.meal(),(self.water(),{})]:
            arc=ec.select(rows,[],cues,'auto')
            for j in ['1','2','3']:
                number=len(arc['cards'])+1
                b=dict(kind='story',method='local',topic={'title':'Bình luận'},assets=[{}])
                s=ec.assemble(self.p,arc,','.join([j]*number),b,rows,writer.final_script)
                self.assertTrue(s['composed'])
                self.assertIn('mẫu',s['writing'])
                self.assertEqual(s['evidence'],'sequence')
                self.assertTrue(all(b.get('sourceEvent') and 'giây' in b['supportText'] for b in s['beats']))
            for q in ['1',','.join(['1']*(number-1)),'Chọn '+','.join(['1']*number),','.join(['9']*number),'1,2,3 thêm lời']:
                self.assertRaises(Problem,ec.assemble,self.p,arc,q,b,rows,writer.final_script)
    def test_two_events_not_same_shot(self):
        items=self.water()
        items[2]['at']=items[1]['at']+.05
        self.assertFalse(ec.select(items,[],{},'auto'))
    def test_composer_does_not_keep_an_invalid_output(self):
        items=self.water();arc=ec.select(items,[],{},'auto');ask=mock.Mock(return_value='Không biết')
        b=dict(kind='story',method='local',topic={'title':'Bình luận'},assets=[{}])
        self.assertIsNone(ec.compose(self.p,arc,b,items,ask,writer.final_script))
        self.assertEqual(ask.call_count,2)
