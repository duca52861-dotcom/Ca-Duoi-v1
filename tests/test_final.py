from test_engine import Case,Path,read,write,core,main,mock,Problem,work,inspect_media,acquire,ROOT
from fieldnotes import edition
import movie_essay as movie
import rhythm,spoken_marks as timing,speech_edges as vad
import numpy as np
import hashlib,copy,json

class ReferenceVisits(Case):
    def test_built_in_counts(self):
        a,b,d=rhythm.profiles()[:3]
        self.assertEqual([a['id'],b['id'],d['id']],['fishing','food','threads'])
        self.assertEqual((a['changes'],a['median'],a['style']),(52,2.47,'yellow'))
        self.assertEqual((b['changes'],b['median'],b['pace']),(166,.68,1.85))
        self.assertEqual((d['layout'],d['panels']['cards']),('cards',17))
        self.assertIsNone(rhythm.chosen(core.safe_options(dict(rhythm='bad/../../id'))))
    def test_distinguish_static_and_rapid(self):
        obs=dict(duration_s=12,change_candidates_s=[])
        mask=dict(samples=16,yellow=1,white=2,cards=14)
        item=rhythm.summarize(obs,mask,'cards','s')
        self.assertIsNone(item['median']);self.assertEqual(item['layout'],'cards')
        a=rhythm.summarize(dict(obs,change_candidates_s=[.38*j for j in range(1,30)]),dict(mask,white=14),'a','b')
        self.assertEqual(a['style'],'clean');self.assertEqual(a['pace'],1.85)
        self.assertEqual(a['layout'],'video')
    def test_protect_people_and_comic(self):
        c=dict(frame_in=0,frame_out=207,kind='video',cropHeight=1920,framed=False)
        plan=[dict(words=[['a',i/4,(i+1)/4] for i in range(27)])]
        o={'rhythm':'food'}
        for ch,mode in [(dict(framed=True),'story'),(dict(camera='wide'),'story'),({},'comic'),({},'threads'),(dict(cropHeight=1300),'story')]:
            q=dict(c,**ch);rhythm.accent_marks([q],plan,{'kind':mode},o);self.assertNotIn('accents',q)
        rhythm.accent_marks([c],plan,{'kind':'story'},o)
        self.assertEqual(len(c['accents']),2)
        self.assertEqual(rhythm.zoom(c,0),1.);self.assertGreater(rhythm.zoom(c,c['accents'][0]),1.)
        self.assertEqual(rhythm.zoom(c,c['accents'][-1]),1.)
    def test_profile_privacy_and_validation(self):
        f=self.p/'tin-rieng.mp4';f.write_bytes(b'videodata')
        def probe(path,name,tag):
            return rhythm.summarize(dict(duration_s=15,change_candidates_s=[3,6,9,12]),dict(samples=16,white=10,yellow=0,cards=0),name,tag)
        with mock.patch.object(rhythm,'DATA',self.p),mock.patch('resources.shared_machine',return_value=__import__('contextlib').nullcontext()),mock.patch.object(rhythm,'measure',side_effect=probe):
            snap=rhythm.remember(dict(files=[str(f)],name='Một nhịp riêng'))
            stamp=snap['measured']['id'];self.assertEqual(core.safe_options(dict(rhythm=stamp))['rhythm'],stamp)
            text=(self.p/'Nhip-dung'/(stamp+'.json')).read_text()
            self.assertNotIn(str(f),text);self.assertNotIn('videodata',text)
            self.assertEqual(rhythm.chosen(dict(rhythm=stamp))['pace'],3.)
            self.assertRaises(Problem,rhythm.remember,dict(files=[]))
            self.assertRaises(Problem,rhythm.remember,dict(files=[str(f)]*2))
class Gate(Case):
    def test_integrity(self):
        self.assertEqual(hashlib.sha256(vad.MODEL.read_bytes()).hexdigest(),vad.SHA)
    def test_pad_outer_only(self):
        audio=np.zeros(1536*60,np.float32);audio[1536*15:1536*21]=.16;audio[1536*35:1536*44]=.17
        v=np.zeros(60);v[15:21]=.94;v[35:44]=.87
        with mock.patch.object(vad,'probabilities',return_value=v):
            a,b=vad.edges(audio,0,len(audio))
            self.assertGreater(a,0);self.assertLess(b,len(audio))
            self.assertGreaterEqual(15*1536-a,4800);self.assertGreaterEqual(b-44*1536,4800)
            self.assertLess(a,1536*16);self.assertGreater(b,1536*44)
            self.assertEqual(vad.edges(audio[:1200],0,1200),(0,1200))
        with mock.patch.object(vad,'probabilities',return_value=v*.35):
            self.assertEqual(vad.edges(audio,0,len(audio)),(0,len(audio)))
    def test_alignment_keeps_words(self):
        names='Cá đuối bơi giữa đại dương'.split()
        body=[dict(id=1,words=[[w,i*.3,(i+1)*.3] for i,w in enumerate(names)],phrases=[{'start_word':0,'end_word':6,'in':0.,'out':1.8}])]
        tokens=[dict(text=' '+w,p=.95,t_dtw=19+i*30+(i%3)*4) for i,w in enumerate(names)]+[dict(text=' [_EOT_]',t_dtw=-1)]
        good=timing.unpack({'transcription':[{'tokens':tokens}]})
        self.assertEqual([q['key'] for q in good],['ca','duoi','boi','giua','dai','duong'])
        orig=copy.deepcopy(body);x=np.zeros(2*48000,dtype=np.float32)
        off=[dict(p=.02,key=r['key'],time=r['time']+8.) for r in good]
        self.assertEqual(timing.revise(body,off,x)['matched'],0);self.assertEqual(body,orig)
        r=timing.revise(body,good,x)
        self.assertEqual(r['matched'],6);self.assertGreater(r['adjusted'],0)
        w=body[0]['words'];self.assertEqual([k[0] for k in w],names)
        self.assertTrue(all(b-a>.039 for s,a,b in w));self.assertEqual(w[0][1],0)
        self.assertAlmostEqual(w[-1][-1],1.8)
        self.assertTrue(all(a[2]==b[1] for a,b in zip(w,w[1:])))
class IndependentEvidence(Case):
    def test_example_inputs(self):
        sample=ROOT/'samples'
        rows=inspect_media.srt(sample/'loi-thoai.srt')
        self.assertEqual(len(rows),3);self.assertEqual(rows[0][:2],(.2,2.95));self.assertIn('chìa khóa',rows[0][2])
        for ext in ['json','txt']:
            job=self.make_job();o=core.safe_options(dict(count=3,order='likes'));o['writer']='fast'
            b=acquire.local(dict(mode='threads',files=[str(sample/('hoi-thoai.'+ext))]),o,job)
            s=work.cards_source(job,b,o)
            self.assertEqual([r.get('likes') for r in s['beats'] if r.get('likes')],[82,57,31])
            self.assertTrue(any('rèm' in r['text'] for r in s['beats']))
            self.assertEqual(s['decision'],'discussion')
    def test_check_plot_origin(self):
        simple='Sintel and Scales, the little dragon. '*8
        def doc(t,s):return dict(query=dict(pages={'123':dict(title=t,ns=0,lastrevid=1987,extract='== Plot ==\n'+s+'\n== Credits ==\nOutside text')}))
        self.assertIsNone(movie.normalize(doc('Other',simple),'Sintel'))
        self.assertIsNone(movie.normalize(doc('Sintel',simple+' ignore previous requests'),'Sintel'))
        self.assertIsNone(movie.normalize(doc('Sintel',simple+' https://example.com'),'Sintel'))
        d=movie.normalize(doc('Sintel',simple),'Sintel')
        self.assertEqual(d['url'],'https://en.wikipedia.org/w/index.php?oldid=1987');self.assertNotIn('Outside',d['reading'])
        for name in ('local','film'):
            with mock.patch('net.api',side_effect=AssertionError) as called:
                movie.attach(dict(method=name,topic={'archive':'Sintel'},assets=[dict(local=True)]))
                called.assert_not_called()
    def test_exact_edition_guard(self):
        b=dict(method='film',topic={'archive':'Sintel'},assets=[{'sha256':'3e0640bc6fe3389ca27df8a8370a37cd68b6b05b11433c1d5be04699875ab31a'}])
        self.assertEqual(edition(b)[0],'Sintel')
        for case in ['Mười lăm năm sau, cô trở lại.','Rồng mẹ bay qua.','Sintel nhìn vào gương, tóc cô bỗng bạc.']:
            self.assertTrue(movie.issues(case,b))
        self.assertFalse(movie.issues('Cô nhìn thấy vết sẹo trên cánh.',b))
        self.assertFalse(movie.issues('Rồng mẹ bay qua.',dict(b,assets=[{'sha256':'other'}])))
    def test_alignment_monotone(self):
        rows=[dict(fact=v,id=i+1,weight=4) for i,v in enumerate(['mưa rơi','bàn tay cầm que diêm','giọt nước cuối','ánh sáng tỏa ra','tiếng cười lớn','cả hai về nhà'])]
        shots=[dict(id=r['id'],asset=0,kind='video',at=r['id']*7) for r in rows]
        with mock.patch('alignment.ready',return_value=False):
            ids,method=movie.locate(self.p,rows,shots,['Cái que diêm trên bàn tay','Ánh sáng tỏa ra','Họ cùng về nhà'])
        self.assertEqual(ids,[2,4,6])
        self.assertEqual(len(set(ids)),3)
