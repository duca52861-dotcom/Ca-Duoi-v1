from test_engine import Case,Path,read,write,core,main,work,comparison,framing,decision,inspect_media,np,cv,Problem,cut,os,sys,mock,shutil,hashlib,json
import time,unittest
import typography
from caption_groups import groups
class Edits(Case):
    def test_no_overlap(self):
        arr=[dict(kind='video',asset=0,available=32,anchor=float(t),seconds=4.,id=i) for i,t in enumerate((1,2,4,17,31))]
        r=framing.allocate(arr,{'method':'local'},{i:{'lo':0,'hi':32} for i in range(5)},[])
        self.assertTrue(all(a['end']<=b['start']+.001 for a,b in zip(r,r[1:])))
        self.assertGreaterEqual(r[0]['start'],0);self.assertLessEqual(r[-1]['end'],32)
        self.assertTrue(all(.4<=v['speed']<=1 for v in r))
    def test_reject_too_little_footage(self):
        item=dict(kind='video',asset=0,anchor=2.,available=3,seconds=20.,id=1)
        self.assertRaises(Problem,framing.allocate,[item],{'method':'local'},{1:{'lo':0,'hi':3}},[])
    def test_stays_on_subject_and_avoids_black_leader(self):
        arr=[dict(id=1,anchor=3.,seconds=3.4),dict(id=2,anchor=8.,seconds=2.9)]
        trace={'period':.25,'focus':[0]*8+[1]*28+[0]*4,'valid':[False]*8+[True]*32}
        self.assertTrue(framing.focused_run(arr,{i:dict(lo=0.,hi=10.) for i in (1,2)},0,10,trace))
        self.assertGreaterEqual(arr[0]['start'],1.86)
        for item in arr:self.assertTrue(item['start']<=item['anchor']<=item['end'])
        self.assertLessEqual(arr[0]['end'],arr[1]['start'])
    def test_high_detail(self):
        a=np.zeros((180,320,3),np.uint8);a[:,120:200:5,:]=255
        blurred=cv.GaussianBlur(a,(17,17),3)
        self.assertGreater(inspect_media.focal_detail(a),inspect_media.focal_detail(blurred))
    def test_track_open_water(self):
        a=np.zeros((180,320,3),np.uint8);a[:,:,0]=92
        cv.ellipse(a,(195,90),(14,63),7,0,360,(183,157,212),-1)
        m=framing.water_center(a);self.assertIsNotNone(m);self.assertAlmostEqual(m[0],195/320,delta=.03)
        self.assertIsNone(framing.water_center(np.zeros_like(a)))
    def test_caption_fidelity(self):
        words='Bạn thử nhìn thật kỹ màu cam ngay bên cạnh tảng đá có thấy bạch tuộc dưới đáy biển không?'.split()
        plan=[dict(id=1,frame_in=0,frame_out=150,words=[[t,j*.21,j*.21+.204] for j,t in enumerate(words)])]
        for style in ('yellow','clean','cinema','comic','capcut'):
            parts=typography.captions(plan,style)
            self.assertEqual(' '.join(v['text'] for v in parts),' '.join(words))
            self.assertTrue(all(x['end']>x['start'] for x in parts))
            self.assertTrue(all(x['end']<=y['start']+.0001 for x,y in zip(parts,parts[1:])))
    def test_render_shape(self):
        a=np.zeros((180,320,3),np.uint8);a[:,:,1]=155
        for framed in (True,False):
            out=cut.frame_art(a,.4,dict(kind='video',framed=framed,ar=16/9),1,dict(comic=False,n=0))
            self.assertEqual(out.shape,(1920,1080,3));self.assertEqual(out.dtype,np.uint8)
    def test_post_audit_recovery(self):
        job=self.make_job()
        b=dict(kind='threads',method='headline',topic={'title':'Ví dụ','source':'Bản thử','kind':'threads'},assets=[],warnings=[],context='Bình ở văn phòng và chiếc cốc lẫn vào nhau.')
        script={'decision':'opinion','title':'Tìm lại chiếc cốc','beats':[dict(id=1,text='Một câu được đọc.',kind='open',group=0),dict(id=2,text='Dòng thứ hai ngắn.',kind='main',group=1),dict(id=3,text='Ai sẽ làm gì?',kind='take',group=0)]}
        write(job/'sources.json',b);write(job/'options.json',core.safe_options({}))
        with mock.patch.object(work,'ai',return_value=script),mock.patch.object(work,'voice') as render,mock.patch.object(core,'emit'),mock.patch.object(work,'emit'):
            work.run(job);render.assert_not_called()
        self.assertTrue(read(job/'story.json')['needsReview']);self.assertTrue((job/'review-needed.json').exists())
        self.assertIsNone(read(job/'handoff.json')['video'])
    def test_integrity_coach(self):
        result=read(core.HERE/'coach/result.json')
        self.assertEqual(result['adapterHash'],core.file_sha(core.HERE/'coach/edits.safetensors'))
        self.assertGreater(result['after']['test']['correct'],result['before']['test']['correct'])
        for k,expected in result['dataHash'].items():
            self.assertEqual(core.file_sha(core.HERE.parent/'learning/data'/(k+'.tsv')),expected)
    def test_field_evaluation(self):
        d=read(core.HERE/'coach/field-test.json')
        for family in ('base','lora'):
            vals=d[family]['items']
            self.assertEqual(d[family]['total'],len(vals));self.assertEqual(d[family]['correct'],sum(x['label']==x['target'] for x in vals))
        self.assertEqual([(x['id'],x['target']) for x in d['base']['items']],[(x['id'],x['target']) for x in d['lora']['items']])
class Review(Case):
    def pair(self,kind='variant'):
        job=self.make_job();pair='63000127bbcc123a';f=job/'So-sanh'/pair
        obj=dict(job=job.name,id=pair,title='Bản thử',at=core.now(),type=kind,group='food',
                 variants={'A':dict(engine='local',style='yellow'),'B':dict(engine='variant' if kind=='variant' else 'capcut',style='clean')},
                 metrics=dict(duration=20.,durationDeltaMs=0.,maxDelayMs=0.,aligned=True,sameShots=True,audioMatches=5,audioSamples=5,imageSamples=10))
        write(f/'review.json',obj)
        for k in 'AB':(f/(k+'.mp4')).write_bytes(k.encode())
        return job,pair
    def test_blind_vote_undo(self):
        job,pid=self.pair()
        d=comparison.library()['pairs'][0];self.assertFalse(d['voted'])
        self.assertNotIn('labels',d);self.assertNotIn('variants',d);self.assertNotIn('audit',d)
        args=dict(job=job.name,pair=pid)
        main.dispatch(dict(action='vote',choice='A',ratings=dict(text='B',picture='tie'),learn=True,**args))
        results=comparison.library();self.assertEqual(results['totals']['variant']['count'],1)
        self.assertEqual(comparison.taste('food'),'clean');self.assertEqual(comparison.taste('wild'),'')
        self.assertRaises(Problem,main.dispatch,dict(action='vote',choice='B',**args))
        main.dispatch(dict(action='unvote',**args))
        self.assertEqual(comparison.taste('food'),'');self.assertNotIn('labels',comparison.library()['pairs'][0])
    def test_opt_in_only(self):
        job,pid=self.pair()
        main.dispatch(dict(action='vote',choice='B',ratings=dict(text='A'),learn=False,job=job.name,pair=pid))
        self.assertEqual(comparison.taste('food'),'')
    def test_no_prefs_from_capcut(self):
        job,pid=self.pair('capcut')
        r=main.dispatch(dict(action='vote',choice='B',ratings=dict(text='A'),learn=True,job=job.name,pair=pid))
        self.assertIn('labels',r);self.assertEqual(comparison.taste('food'),'')
    def test_invalid_rubric(self):
        job,pid=self.pair()
        for bad in [dict(text='nonexistent'),dict(other='A')]:
            self.assertRaises(Problem,main.dispatch,dict(action='vote',choice='A',ratings=bad,job=job.name,pair=pid))
    def test_audio_timing(self):
        x=np.random.default_rng(102).normal(size=24000)
        q=comparison.sync(x,np.concatenate([np.zeros(288),x[:-288]]));self.assertAlmostEqual(abs(q['ms']),24.,delta=.2)
        self.assertGreater(q['similarity'],.95)
        self.assertIsNone(comparison.sync(np.zeros(7000),np.zeros(7000)))
    def test_return_only_explicit_name(self):
        job=self.make_job();folder=job/'CapCut';folder.mkdir();write(folder/'dung.json',dict(originalHash='invalid'))
        (job/'video.mp4').write_bytes(b'.')
        old=folder/'another.mp4';old.write_bytes(b'a'*40275);os.utime(old,(100,100))
        self.assertIsNone(comparison.returned_video(job));p=folder/'ban-doi-chieu.mp4';old.rename(p)
        self.assertEqual(comparison.returned_video(job),p);self.assertRaises(Problem,comparison.returned_video,job,True)
    def test_verify_original_before_revision(self):
        job=self.make_job();s=write(self.p/'source.txt','Hình A')
        write(job/'sources.json',{'assets':[dict(path=str(s),name='Ảnh',bytes=s.stat().st_size,sha256=core.file_sha(s))]})
        s.write_text('Hình B')
        self.assertRaises(Problem,main.copies,job,self.make_job(),{'action':'retry'},{})
if __name__=='__main__':unittest.main()

