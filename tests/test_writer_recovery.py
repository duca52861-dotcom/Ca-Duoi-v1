"""No automatic delivery of unfinished ML text. Clean handoff to known-edition copy."""
import copy,sys,json,types,contextlib,io
from test_engine import Case,core,Path,read,write,Problem,mock,mind,work,decision
import angles,open_actions as moves
from fieldnotes import EDITIONS,edition

class Recovery(Case):
    def setUp(self):
        super().setUp()
        sha=next(k for k,row in EDITIONS.items() if row[0]=='Big Buck Bunny')
        file=write(self.p/'clip.mp4','test media')
        self.b=dict(method='film',kind='story',warnings=[],topic=dict(title='Big Buck Bunny'),
            assets=[dict(sha256=sha,name='clip.mp4',path=str(file))])
        self.shots=[dict(id=i+1,asset=0,at=t,image=f'analysis/v00-{i:04d}.jpg') for i,(t,_,_) in enumerate(edition(self.b)[1])]
        self.obs=[dict(s,seen='A rabbit stands next to a tree.',usable=True,heard='') for s in self.shots]
        write(self.p/'shots.json',self.shots);write(self.p/'observations.json',self.obs)
        self.o=dict(seconds=45,guides=True,writer='fast',useLessons=True,focus='')
        self.raw='{"title":"Thỏ","beats":[{"id":2,"text":"Chú thỏ trắng đứng bên gốc cây."},{"id":3,"text":"Mới rồi cánh bướm vừa bay qua."},{"id":4,"text":"Sau đó'
        self.brain=mock.Mock();self.brain.name='vlm2';self.brain.job=self.p
        def log(tag,*args,**kwargs):
            write(self.p/'decisions'/(tag+'.json'),dict(model=self.brain.name,response=self.raw))
            return self.raw
        self.brain.reply.side_effect=log
    def test_edition_needs_exact_asset_and_completed_writer(self):
        self.assertFalse(angles.recover_edition(self.p,self.b,self.o,'vlm2'))
        for key in ('draft','draft-retry'):self.brain.reply(key)
        self.assertIsNone(angles.recover_edition(self.p,self.b,self.o,'vlm2'))
        with mock.patch.object(angles,'file_sha',return_value=self.b['assets'][0]['sha256']):
            self.assertIsNone(angles.recover_edition(self.p,self.b,self.o,'vlm4'))
            self.assertIsNone(angles.recover_edition(self.p,self.b,self.o,'vlm2',ordering=True))
            self.assertIsNone(angles.recover_edition(self.p,self.b,dict(self.o,focus='Nhìn hoa'),'vlm2'))
            self.assertIsNone(angles.recover_edition(self.p,self.b,dict(self.o,guides=False),'vlm2'))
            write(self.p/'camera.json',dict(omit=[1,2]))
            self.assertIsNone(angles.recover_edition(self.p,self.b,self.o,'vlm2'))
            (self.p/'camera.json').unlink()
            s=angles.recover_edition(self.p,self.b,self.o,'vlm2')
            self.assertTrue(s['noAIDraft'] and s['guided'])
            self.assertEqual(len(s['beats']),11)
            self.assertEqual(read(self.p/'editorial-check.json')['attempts'],['draft','draft-retry'])
            tags=[x['id'] for x in s['beats']]
            self.assertEqual(tags,sorted(set(tags)))
    def test_film_recovery_writes_no_fictitious_ai_original(self):
        write(self.p/'sources.json',self.b);write(self.p/'options.json',self.o)
        with (mock.patch.object(angles,'file_sha',return_value=self.b['assets'][0]['sha256']),
              mock.patch.object(mind,'Brain',return_value=self.brain),
              mock.patch.object(mind,'require_memory'),contextlib.redirect_stdout(io.StringIO())):
            mind.run(self.p,'vlm2')
        self.assertFalse((self.p/'ai-original.json').exists())
        self.assertEqual(self.brain.reply.call_count,2)
        for key in ['draft','draft-retry']:
            self.assertEqual(read(self.p/'decisions'/(key+'.json'))['response'],self.raw)
        with mock.patch.object(work,'local_brain',return_value='vlm2'):
            out=work.ai(self.p,self.b,self.o)
            self.assertTrue(out['guided'] and out['noAIDraft'])
            self.assertIn('chưa viết đủ',self.b['warnings'][-1])
            self.assertRaises(Problem,work.ai,self.p,self.b,dict(self.o,guides=False))
    def test_salvage_whole_ordered_rows_only(self):
        data={'title':'Chú thỏ trong rừng','beats':[
            {'id':True,'text':'Không lấy câu có mã sai.'},
            {'id':1,'text':'Đố bạn thỏ đang nhìn gì?'},
            {'id':2,'text':'Nhìn bông hoa trong tay nó.'},
            {'id':2,'text':'Bỏ cảnh vừa rồi lặp lại.'},
            {'id':1,'text':'Giờ lại chạy về phía trước.'},
            {'id':3,'text':'Câu này bị cắt ở ngang'},
            {'id':4,'text':'Xem thêm ở https://example.org.'},
            {'id':5,'text':'Chỉ có hình ở cảnh khác.'},
            {'id':6,'text':'Five words of an English sentence.'},
            {'id':7,'text':'Đoạn kết chưa viết...'}]}
        parser=mock.Mock(return_value=data)
        with mock.patch.dict(sys.modules,{'pydantic_core':types.SimpleNamespace(from_json=parser)}):
            self.assertIsNone(mind.partial_review('Đang xem',{1,2},5,'vlm2'))
            s=mind.partial_review('    '+self.raw,{1,2,3,4,6,7},5,'vlm2')
            parser.assert_called_once_with(self.raw,allow_partial=True)
            self.assertTrue(s['needsReview'] and s['partialAI'])
            self.assertEqual([v['id'] for v in s['beats']],[1,2])
            self.assertIs(angles.guide(self.p,self.b,self.o,s),s)
            self.assertIsNone(mind.partial_review(self.raw,{2},5,'vlm2'))
            parser.side_effect=ValueError('malformed')
            self.assertIsNone(mind.partial_review(self.raw,{1,2},5,'vlm2'))
    def test_no_partial_export_without_edits(self):
        s=dict(title='Cánh bướm',decision='fragment',model='vlm2',partialAI=True,needsReview=True,beats=[
            dict(id=2,text='Bên kia có một chú thỏ.',kind='open'),
            dict(id=4,text='Cánh bướm vừa bay qua đây.',kind='take')])
        write(self.p/'sources.json',self.b);write(self.p/'options.json',dict(self.o,planOnly=False))
        with (mock.patch.object(work,'ai',return_value=copy.deepcopy(s)),
              mock.patch.object(decision,'check_titles'),mock.patch('primers.bind',return_value=False),
              mock.patch('verify_claims.annotate'),mock.patch.object(work,'handoff'),
              mock.patch.object(work,'voice') as audio,contextlib.redirect_stdout(io.StringIO())):
            work.run(self.p);audio.assert_not_called()
        self.assertTrue(read(self.p/'review-needed.json')['partialAI'])
        self.assertFalse(read(self.p/'editorial-check.json')['passed'])
        self.assertFalse((self.p/'video.mp4').exists())
        changes=copy.deepcopy(s)
        self.assertRaises(Problem,work.validate_script,s,changes,self.b)
        changes['beats'][-1]['text']='Mình vẫn muốn nhìn lại cánh bướm ở phía sau.'
        corrected=work.validate_script(s,changes,self.b)
        self.assertTrue(corrected['edited']);self.assertFalse(corrected.get('partialAI'))
    def test_no_same_time_invention(self):
        d=moves.SOURCES['cast']
        b=dict(actionStudy='wild',assets=[dict(sha256=d['sha256'])])
        s=dict(title=d['label'],beats=[dict(id=i,text=v) for i,v in enumerate(['Hai mép lưới chạm nước cùng lúc không?',
           'Mình tưởng cả hai mép lưới chạm nước cùng lúc.', 'Một bên đã chạm nước, bên kia vẫn còn trên không.',
           'Giờ chỉ thấy một vòng gợn trên mặt nước.'],1)])
        self.assertFalse(moves.assess(s,b))
        s['beats'][-1]['text']='Cả hai mép cùng lúc chạm vào nước rồi.'
        self.assertTrue(moves.assess(s,b))
        s['beats'][-1]['text']='Mép bên kia đã bị nước cuốn xuống.'
        self.assertTrue(moves.assess(s,b))
