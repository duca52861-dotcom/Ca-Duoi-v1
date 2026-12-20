"""Regression cases for open cooking footage, source review and blinded score grouping."""
from test_engine import Case,Path,read,write,core,work,framing,comparison,Problem,mock,shutil,json
import copy
import open_kitchen as kitchen
import angles,source_preview,screen_words,writer
from fieldnotes import edition

def bundle(kind):
    doc=kitchen.SOURCES[kind]
    return dict(assets=[dict(sha256=doc['sha256'],name=doc['file'])],kind='story',topic={'title':doc['label'],'kind':'food'},
        kitchen=True,context=doc['source'],warnings=[],method='commons')
def material_sample(d):
    fields={'Artist':d['author'],'LicenseShortName':'CC BY 3.0','LicenseUrl':'https://creativecommons.org/licenses/by/3.0/',
            'Categories':'License reviewed by YouTubeReviewBot|Cooking'}
    v={'sha1':d['sha1'],'size':d['size'],'mime':'video/webm','duration':21.72,
       'url':'https://upload.wikimedia.org/wikipedia/commons/7/7b/Clip.webm',
       'extmetadata':{k:{'value':q} for k,q in fields.items()}}
    a={'query':{'pages':{str(d['pageid']):{'title':'File:'+d['file'],'videoinfo':[v]}}}}
    return a,v
class Kitchen(Case):
    def test_only_known_editions(self):
        self.assertIs(kitchen.find('BÁNH TRÁNG NƯỚNG'),kitchen.SOURCES['egg'])
        self.assertIs(kitchen.find('mi keo tay'),kitchen.SOURCES['lamian'])
        self.assertFalse(kitchen.find('Mì kéo tay ở ngã tư'))
        for key in kitchen.SOURCES:
            b=bundle(key);self.assertEqual(edition(b)[0],kitchen.SOURCES[key]['label'])
            a=b['assets'][0]
            self.assertFalse(kitchen.note_for([a,a]))
            a['sha256']='b'*64;self.assertIsNone(edition(b))
    def test_commons(self):
        for d in kitchen.SOURCES.values():
            source,info=material_sample(d)
            url,lic,s=kitchen.material(d,source)
            self.assertEqual(lic[0],'CC BY 3.0')
            self.assertEqual(url,info['url'])
            for k,value in [('sha1','bad'),('mime','text/html'),('size',107),('duration',750),('url','https://another.example.org/clip.webm')]:
                with self.subTest(k=k),mock.patch.dict(info,{k:value}):self.assertRaises(Problem,kitchen.material,d,source)
            for k,value in [('Artist','Un autre'),('Categories',''),('Categories','License reviewed by YouTubeReviewBot|Deletion'),
                            ('LicenseShortName','CC BY-NC 3.0'),('LicenseUrl','https://creativecommons.org/licenses/by/3.0-copy/')]:
                with self.subTest(k=k),mock.patch.dict(info['extmetadata'],{k:{'value':value}}):self.assertRaises(Problem,kitchen.material,d,source)
    def test_sha256_failure_after_api(self):
        d=kitchen.SOURCES['lamian'];source,_=material_sample(d)
        with mock.patch.object(kitchen,'api',return_value=source),mock.patch.object(kitchen,'cached',return_value=(self.p/'bad.webm',True)),mock.patch.object(kitchen,'step'):
            (self.p/'bad.webm').write_bytes(b'not the original')
            self.assertRaises(Problem,kitchen.acquire,d,{})
    def test_guides_and_review(self):
        for key,doc in kitchen.SOURCES.items():
            b=bundle(key);job=self.make_job()
            write(job/'observations.json',[dict(usable=True,id=i,at=t) for i,(t,_,_) in enumerate(doc['observations'],1)])
            raw=dict(needsReview=True,model='Qwen',beats=[dict(id=1,text='Thử một lời chưa đạt.')])
            for sec in (15,30,48,120):
                s=angles.guide(job,b,{'seconds':sec},raw)
                self.assertTrue(s['guided']);self.assertNotIn('needsReview',s)
                self.assertTrue(all(x['sourceEvent']=='kitchen' and x.get('supportText') for x in s['beats']))
                self.assertFalse(kitchen.assess(s,b));self.assertTrue(raw.get('needsReview'))
                bad=copy.deepcopy(s);bad['beats'][2]['text']+=' Sợi bột dày hơn gấp đôi.' if key=='lamian' else ' Người bán đậy nắp để bánh chín đều.'
                self.assertTrue(kitchen.assess(bad,b))
            self.assertIs(angles.guide(job,b,{'guides':False},raw),raw)
            self.assertIs(angles.guide(job,b,{'focus':'Hãy nói về màu sắc.'},raw),raw)
            write(job/'camera.json',{'omit':[1]});self.assertIs(angles.guide(job,b,{},raw),raw)
    def test_hooks_are_never_invented(self):
        line='Mình cứ nhìn mỗi chiếc vỉ.'
        s=dict(title='Bánh trứng',beats=[dict(text=line)])
        kitchen.hook_line({},s);self.assertEqual(s['beats'][0]['text'],line)
        kitchen.hook_line({'lead':'Bánh nào được gấp đôi trên vỉ?'},s)
        self.assertTrue(s['beats'][0]['text'].endswith(line));self.assertEqual(s['beats'][0]['text'].count('?'),1)
        a=copy.deepcopy(s);kitchen.hook_line({'lead':'Bạn có nhìn thấy khuôn ở đằng sau?'},s)
        self.assertEqual(a,s)
    def test_framing_and_prompt(self):
        for key,doc in kitchen.SOURCES.items():
            rows=[dict(fact=f,id=i,at=t,weight=w) for i,(t,f,w) in enumerate(doc['observations'],1)]
            self.assertEqual(len(kitchen.phrase_prompts(doc,rows)),len(rows))
            b=bundle(key)
            for row in rows:
                c=dict(kind='video',ar=1.7778,anchor=row['at'],asset=0,framed=True)
                framing.prepare([c],b,{'framing':'auto'})
                self.assertEqual(c['guard'],'kitchen');self.assertFalse(c['framed'])
                self.assertTrue(780<=c['cropHeight']<1050)
                self.assertEqual(c['tracking'][0],c['tracking'][1])
        self.assertLess(kitchen.framing(kitchen.SOURCES['lamian'],4.9)['cropHeight'],kitchen.framing(kitchen.SOURCES['lamian'],1.1)['cropHeight'])
    def test_beat_evidence_is_not_reused_after_replacing(self):
        b=bundle('egg')
        s=dict(title='Thử',beats=[dict(id=1,kind='open',text='Bạn đoán được chưa?',noteIndex=1,sourceEvent='kitchen',supportText='Nội dung ban đầu')])
        result=work.validate_script(s,dict(beats=[dict(id=1,text='Bạn đoán được chưa?',replaceWith=8)]),b,{1,8})
        v=result['beats'][0]
        self.assertEqual(v['id'],8);self.assertNotIn('noteIndex',v)
        self.assertNotIn('sourceEvent',v);self.assertNotIn('supportText',v)
        self.assertEqual(s['beats'][0]['id'],1)

class SourcePreview(Case):
    def test_readback_only_registered_video(self):
        job=self.make_job();f=self.p/'test.mp4';f.write_bytes(b'test')
        b=dict(kind='story',assets=[dict(path=str(f),bytes=4,sha256=core.file_sha(f))])
        shot=dict(kind='video',at=1.,duration=10.,asset=0,id=9,width=360,height=640)
        write(job/'sources.json',b);write(job/'observations.json',[shot])
        for n in [0,-1,True,'9',1,None,10**5]:self.assertRaises(Problem,source_preview.plan,job,n)
        p,_,info=source_preview.plan(job,9)
        self.assertEqual(p,f);self.assertEqual(info['start'],0);self.assertTrue(info['portrait'])
        self.assertEqual(info['length'],6.2)
        write(job/'observations.json',[dict(shot,at=9.9)])
        info2=source_preview.plan(job,9)[2];self.assertNotEqual(info['key'],info2['key'])
        self.assertEqual(info2['start'],3.8)
        for t in (-1,10,11,'4',None):
            write(job/'observations.json',[dict(shot,at=t)])
            self.assertRaises(Problem,source_preview.plan,job,9)
        write(job/'observations.json',[shot])
        f.write_bytes(b'film')
        self.assertRaises(Problem,source_preview.make,job,9)
        f.unlink();real=self.p/'real.mp4';real.write_bytes(b'test');f.symlink_to(real)
        self.assertRaises(Problem,source_preview.plan,job,9)
    def test_nearby_captions_stay_in_scene(self):
        rows=[dict(t=t*.2,lo=1.56,hi=2.6,valid=True) for t in range(21)]
        chosen=[1,10,18,20]
        found=screen_words.neighbour_candidates(rows,chosen,[(0,1.95,'ba tiếng được đọc'),(2.1,2.9,'câu tiếp theo nào')])
        self.assertEqual(len(found[10]),2)
        self.assertTrue(all(1.56<=rows[x]['t']<2.6 and x!=10 for x in found[10]))
        self.assertEqual(screen_words.neighbour_candidates(rows,chosen,[(1.,2.,'dừng')]),{})
        self.assertEqual(screen_words.neighbour_candidates(rows,chosen,[(0,1.5,'quay cảnh khác'),(2.6,3.0,'câu tiếp rồi')]).get(10),None)
class Counting(Case):
    def test_repeat_votes_count_one_source_and_separate_effects(self):
        from test_edit import Review
        jobs=[]
        for ix in range(3):
            job,pid=Review.pair(self,'capcut');jobs.append(job)
            write(job/'sources.json',dict(assets=[dict(sha256='2'*64)]))
            p,d=comparison.validate_pair(job,pid);d['scope']='Chữ' if ix<2 else 'Chữ và hình'
            d['vote']=dict(choice=('A','B','tie')[ix],ratings={'open':'tie'})
            write(p/'review.json',d)
        results=comparison.library();json.dumps(results)
        scores=results['totals']['capcut']
        self.assertEqual((scores['count'],scores['projects'],scores['sources']),(3,3,1))
        self.assertEqual(scores['ties'],1)
        self.assertEqual(scores['byScope']['Chữ']['count'],2)
        self.assertEqual(scores['byScope']['Chữ và hình']['criteria']['open']['Ngang'],1)
        self.assertEqual(scores['byScope']['Chữ và hình']['ties'],1)
        self.assertEqual(scores['byScope']['Chữ và hình']['wins'],{})

