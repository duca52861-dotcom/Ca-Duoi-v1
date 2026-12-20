"""Motion studies use verified media, optional hand geometry and reversible framing."""
from test_engine import (Case,Path,core,read,write,framing,writer,opinion,scout,acquire,
                         comparison,main,Problem,mock)
from test_kitchen import material_sample
from fieldnotes import edition
from editorial import pool,story_audit,target_count
import hand_guard as hg
import open_actions as moves
import open_kitchen as commons
import lessons,source_preview,copy

def bundle(key):
    d=moves.SOURCES[key]
    return dict(assets=[dict(sha256=d['sha256'],name=d['file'],duration=d['duration'],path='hand.webm')],
        topic=dict(kind='search',query=d['aliases'][0],title=d['label']),method='commons',kind='story',
        actionStudy=d['category'],context=d['source'],warnings=[])
def action_sample(d):
    sample,info=material_sample(d)
    meta=info['extmetadata']
    for k,v in {'LicenseShortName':d['licence'],'LicenseUrl':'http://creativecommons.org/publicdomain/zero/1.0/deed.en'
          if d['licence']=='CC0 1.0' else 'https://creativecommons.org/licenses/by/4.0/',
          'Credit':'Own work','Categories':'A|Self-published work|Cooking'}.items():meta[k]={'value':v}
    info['duration']=d['duration']
    return sample,info

class Study(Case):
    def test_action_assets(self):
        for key,d in moves.SOURCES.items():
            self.assertIs(moves.find(d['label']),d)
            self.assertEqual(len(d['sha256']),64)
            self.assertEqual(len(d['sha1']),40)
            b=bundle(key)
            self.assertIs(moves.note_for(b['assets']),d)
            self.assertEqual(edition(b)[0],d['label'])
            self.assertEqual(lessons.category(b),d['category'])
            self.assertFalse(commons.note_for(b['assets']))
            self.assertTrue(all(t<d['duration'] for t,_,_ in d['observations']))
            self.assertFalse(moves.note_for(b['assets']*2))
            b['assets'][0]['sha256']='a'*64
            self.assertIsNone(edition(b))
            self.assertTrue(moves.assess({},b))
        self.assertIsNone(moves.find('Thả lưới bắt cá sáng nay ở đảo'))
        self.assertIs(moves.find('Quang CHAI'),moves.SOURCES['cast'])
        self.assertIs(moves.find('Vằn thắn'),moves.SOURCES['wonton'])
    def test_commons_excludes_incompatible_material(self):
        for d in moves.SOURCES.values():
            source,info=action_sample(d);meta=info['extmetadata']
            self.assertEqual(commons.material(d,source)[1][0],d['licence'])
            for field,value in [('Artist','Khác'),('Credit','Internet'),('LicenseShortName','CC BY-NC 4.0'),
                ('LicenseUrl','https://creativecommons.org/licenses/by/4.0x/'),('Categories','Self-published work|License review needed'),
                ('Categories','Self-published work|Possible copyright violations'),('Categories','work')]:
                with self.subTest(field=field),mock.patch.dict(meta,{field:{'value':value}}):self.assertRaises(Problem,commons.material,d,source)
            for k,v in [('duration',13.5),('sha1','a'),('size',13),('mime','video/mp4'),('url','https://unverified.invalid/x.webm')]:
                with mock.patch.dict(info,{k:v}):self.assertRaises(Problem,commons.material,d,source)
    def test_search_does_not_use_generic_ocean_footage(self):
        for k,d in moves.SOURCES.items():
            b=bundle(k)
            with mock.patch.object(commons,'acquire',return_value=b) as q:
                self.assertEqual(acquire.acquire(b['topic'],{'seconds':30}),b)
                q.assert_called_once_with(d,b['topic'])
    def test_timed_rows(self):
        for k,d in moves.SOURCES.items():
            b=bundle(k)
            shots=[dict(id=i+1,at=t,usable=True,asset=0,kind='video') for i,(t,_,_) in enumerate(d['observations'])]
            rows,noted=pool(b,shots)
            self.assertTrue(noted);self.assertEqual(len(rows),len(d['observations']))
            self.assertTrue(4<=target_count(b,dict(seconds=60),rows)<=8)
            for t,_,_ in d['observations']:
                c=dict(kind='video',asset=0,anchor=t,start=max(0,t-1),end=t+1,ar=1.778,framed=True)
                with mock.patch.object(hg,'sample',return_value=[]):framing.prepare([c],b,{'framing':'auto'},[])
                self.assertEqual(c['guard'],'kitchen' if k=='wonton' else 'motion')
                self.assertTrue(600<=c['cropHeight']<=1920)
    def test_no_invented_catch(self):
        b=bundle('cast')
        def script(*lines):return dict(title='Mép lưới',beats=[dict(id=i+1,text=s) for i,s in enumerate(lines)])
        s=script('Hai mép lưới chạm nước cùng lúc không?','Mình cứ tưởng là như thế.',
            'Mép này đã chạm nước mà mép kia vẫn ở trên cao.','Giờ chỉ còn một vòng gợn nước.')
        self.assertFalse(moves.assess(s,b));s['beats'][-1]['text']='Anh ấy kéo lên một con cá.'
        self.assertTrue(moves.assess(s,b))
        h=script('Con diệc dang cánh để bay lên à?','Nó còn lao xuống đấy.',
            'Cánh lại mở rộng dưới mặt nước.','Giờ nó bay lên khỏi mặt nước.')
        self.assertTrue(moves.assess(h,bundle('heron')))
        h['beats'][2]['text']='Cánh lại mở rộng phía trên mặt nước.'
        self.assertFalse(moves.assess(h,bundle('heron')))
        h['beats'][-1]['text']='Nó bay lên khỏi mặt.'
        self.assertTrue(moves.assess(h,bundle('heron')))
    def test_no_hand_as_a_person(self):
        b=bundle('wonton')
        s=dict(title='Một tay gói hoành thánh',beats=[dict(id=i,text=x) for i,x in enumerate([
          'Cầm que thì tay nào gói hoành thánh?', 'Một tay vẫn cầm que.', 'Chính tay giữ vỏ khép các ngón lại.',
          'Gói xong thì đặt ngay vào khay.'],1)])
        self.assertFalse(moves.assess(s,b))
        s['beats'][2]['text']='Chính tay giữ vỏ mới là người khép các ngón lại.'
        self.assertTrue(moves.assess(s,b))
        s['beats'][2]['text']='Tay giữ vỏ khép lại.'
        s['beats'][0]['text']='Bạn thấy tay cầm que kia vẫn giữ que không?'
        self.assertTrue(moves.assess(s,b))
    def test_whole_sentence_ending_trong(self):
        b=bundle('wonton')
        raw='Hoành thánh\n1 | Tay nào đang khép mép vỏ vậy?\n2 | Một tay đưa nhân lên vỏ.\n3 | Ngón tay co lại, giữ phần nhân bên trong.\n4 | Mình thấy chiếc bánh đã vào khay.'
        out={'selected':[{'id':x} for x in range(1,5)]}
        z=writer.from_script(raw,b,out,'narration')
        self.assertEqual(len(z['beats']),4)
        self.assertTrue(z['beats'][2]['text'].endswith('bên trong.'))
        self.assertRaises(Problem,writer.from_script,raw.replace('đã vào khay.','lại ở trong.'),b,out,'narration')
    def test_repeated_beginnings(self):
        from story_quality import repeated_start,issue_list
        lines=['Tay cầm que đang làm gì?','Tay giữ lá vỏ.','Tay phải khép lại.','Tay hướng về phía khay.']
        self.assertEqual(repeated_start(lines),'tay')
        self.assertFalse(repeated_start(lines[:2]))
        self.assertEqual(repeated_start(['Con diệc đến.','Con diệc lặn.','Con diệc bay đi.']),'con diệc')
        self.assertFalse(issue_list({'beats':[dict(text=x) for x in lines]},dict(kind='threads',method='conversation')))
    def test_order_flavor_is_not_an_order_change(self):
        b=dict(context='Mình pha sẵn trà tắc mà khách lại gọi trà lê.')
        self.assertEqual(opinion.contrast(b),('trà tắc','trà lê'))
        self.assertFalse(opinion.order_errors(b,b['context']+' Nếu khách đổi gu thì sao?'))
        self.assertTrue(opinion.order_errors(b,b['context']+' Khách đổi món rồi.'))
    def test_preview_excludes_boolean(self):
        for k in (True,False,'1',[],None,0,1.2):self.assertRaises(Problem,source_preview.plan,self.p,k)
    def test_transfer_summary_matches_evidence(self):
        first=read(core.HERE.parent/'learning/field4/transfer.json')
        current=read(core.HERE.parent/'learning/field4plus/transfer.json')
        self.assertEqual(first['targets'],current['targets'])
        self.assertEqual(first['scores']['base'],current['scores']['base'])
        self.assertEqual(core.file_sha(core.HERE/'coach/edits.safetensors'),current['adapterHash'])
        short=read(core.HERE/'coach/transfer.json')
        self.assertEqual(len(short['bySource']),6)
        expected=[('base',current,'base'),('first',first,'field4'),('current',current,'field4')]
        for j,(k,raw,model) in enumerate(expected):
            self.assertEqual(short['scores'][k],raw['scores'][model]['correct'])
            self.assertEqual(short['count'],raw['scores'][model]['count'])
            self.assertEqual(sum(x['scores'][j] for x in short['bySource']),short['scores'][k])
        self.assertEqual(sum(x['n'] for x in short['bySource']),short['count'])
        self.assertNotIn('predictions',str(short))

def body(a=.16,z=.78,mid=.47,width=.27):
    return {'l':[a,.68,.83],'r':[z,.62,.68],'ls':[mid-width/2,.38,.8],'rs':[mid+width/2,.45,.77]}
def hands(a,z):
    return {'hands':[[[x,.52,.82],[x+.05,.48,.47],[x+.02,.61,.57]] for x in (a,z)]}
def cut():
    return dict(kind='video',asset=0,ar=1.78,start=1,end=3,framed=False,cropHeight=1850,
                tracking=[.50,.52],guard='test')
class Hands(Case):
    def test_unusable_samples(self):
        for a in [None,{},0,[],{'hands':[None,[False,{},['a',2,3]]],'arms':[[0],{},None]},
                  {'arms':[dict(body(),l=[float('nan'),.3,.8])]}, {'hands':'x','arms':'xy'}]:
            self.assertIsNone(hg.span_of(a));c=cut();hg.protect(c,[a]*10);self.assertEqual(c,cut())
    def test_background_person_not_targeted(self):
        self.assertEqual(hg.span_of({'arms':[body(.8,.92,.84,.08),body(.15,.62)]}),(.15,.62))
        self.assertAlmostEqual(hg.span_of(hands(.12,.54))[1],.59)
    def test_reliable_tracking_with_padding(self):
        c=cut();frames=[{'arms':[body(.10,.62)]},{'arms':[body(.13,.76)]}]*4
        hg.protect(c,frames);check=c['handCoverage']
        self.assertEqual((check['before'],check['after'],check['adjusted']),(0,8,True))
        self.assertEqual(c['tracking'][0],c['tracking'][1])
        for i in range(8):
            a,z=hg.window(c,i/7);self.assertLessEqual(a,.10);self.assertGreaterEqual(z,.76)
        self.assertEqual(c['handBase']['tracking'],[.5,.52])
    def test_sparse_and_contaminated(self):
        for frames in [[hands(.3,.5)]*2,[hands(.25,.46)]*3+[{}]*5]:
            c=cut();hg.protect(c,frames);self.assertEqual(c,cut())
        c=cut();hg.protect(c,[hands(.18,.37)]*7+[hands(.76,.87)])
        self.assertEqual(c['handCoverage']['paired'],7)
        self.assertLess(c['handCoverage']['right'],.51)
    def test_full_width_if_outstretched(self):
        c=cut();hg.protect(c,[{'arms':[body(.01,.99)]}]*6)
        self.assertTrue(c['framed']);self.assertNotIn('tracking',c)
        self.assertEqual(c['handCoverage']['after'],6)
    def test_existing_safe_frame_unchanged(self):
        c=dict(cut(),framed=True,cinemaCrop=1.04)
        hg.protect(c,[hands(.26,.48)]*10);self.assertFalse(c['handCoverage']['adjusted'])
        self.assertEqual(c['cinemaCrop'],1.04)
    def test_respect_editing_choices(self):
        b=bundle('wonton')
        with mock.patch.object(hg,'sample') as q:
            for mode in ['fit','fill']:hg.apply([cut()],b,{'framing':mode},[])
            hg.apply([dict(cut(),ar=.57)],b,{'framing':'auto'},[])
            b['assets'][0]['embeddedText']=True;hg.apply([cut()],b,{'framing':'auto'},[])
            self.assertFalse(q.called)
        self.assertTrue(hg.eligible(dict(kind='story',topic={'title':'Gấp giấy'},method='local'),[]))
        self.assertFalse(hg.eligible(dict(kind='story',topic={'title':'Diệc'},method='local'),['Nó sải cánh.']))
    def test_alternate_only_changes_framing(self):
        x=cut();b=bundle('wonton');o={'framing':'auto'}
        with mock.patch.object(hg,'sample',return_value=[hands(.10,.62)]*6):
            used,after=hg.pair([x],b,o,[])
            self.assertFalse(used);self.assertEqual(x,cut());self.assertTrue(after[0]['handCoverage']['adjusted'])
            used,before=hg.pair(after,b,o,[]);self.assertTrue(used);self.assertEqual(before,[x])
        with mock.patch.object(hg,'sample',return_value=[]):self.assertRaises(Problem,hg.pair,[cut()],b,o,[])

class CompactEvidence(Case):
    def setUp(self):
        super().setUp()
        self.b=bundle('wonton')
        self.obs=[dict(usable=True,id=i,at=t,asset=0,seen='A hand is folding the wrapper.',heard='') for i,(t,_,_) in enumerate(moves.SOURCES['wonton']['observations'],1)]
        self.brain=mock.Mock();self.brain.job=self.p;self.brain.name='vlm4'
        self.lines=['Bạn đoán tay nào gói chiếc hoành thánh này?', 'Mình cứ chờ người ta đặt que xuống.', 'Thử nhìn bàn tay đỡ lá vỏ xem.', 'Mấy ngón tay vừa khép lại quanh phần nhân.', 'Đặt bánh vào khay rồi mà vẫn chưa buông que.']
    def test_compact_preserves_first_question(self):
        self.brain.reply.return_value='\n'.join(self.lines)
        result=moves.compact_story(self.brain,self.b,dict(seconds=18),self.obs)
        self.assertEqual(result['model'],'vlm4')
        self.assertEqual([v['id'] for v in result['beats']],[1,3,5,6,7])
        self.assertTrue(all(v['sourceEvent']=='action' and 'Mốc' in v['supportText'] for v in result['beats']))
        self.assertEqual(result['beats'][0]['text'],self.lines[0])
        self.assertFalse(result.get('needsReview'))
        self.assertFalse(result.get('guided'))
        self.assertEqual(self.brain.reply.call_count,1)
    def test_rejects_invented_cutlery(self):
        self.lines[1]='Mình chờ người ta đặt đũa xuống.'
        self.brain.reply.return_value='\n'.join(self.lines)
        result=moves.compact_story(self.brain,self.b,dict(seconds=18),self.obs)
        self.assertTrue(result['needsReview'])
        self.assertEqual(self.brain.reply.call_count,2)
        self.assertTrue(read(self.p/'editorial-check.json')['rejected'])
    def test_matches_source_and_minimum_frames(self):
        self.assertIsNone(moves.compact_story(self.brain,self.b,dict(seconds=18),self.obs[:2]))
        self.b['assets'][0]['sha256']='b'*64
        self.assertIsNone(moves.compact_story(self.brain,self.b,dict(seconds=18),self.obs))
        self.brain.reply.assert_not_called()
    def test_editorial_voice_is_explicit_and_optional(self):
        from angles import guide
        write(self.p/'observations.json',self.obs)
        before=dict(needsReview=True,model='vlm4',beats=[dict(id=1,text='Câu đang thử.')])
        self.assertIs(guide(self.p,self.b,dict(guides=False),before),before)
        self.assertIs(guide(self.p,self.b,dict(focus='Chỉ kể từ lúc đặt bánh'),before),before)
        v=guide(self.p,self.b,dict(guides=True),before)
        self.assertTrue(v['guided']);self.assertTrue(before.get('needsReview'))
        self.assertTrue(all(z['origin']=='editor' and z.get('supportText') and z['sourceEvent']=='action' for z in v['beats']))
        self.assertEqual([z['id'] for z in v['beats']],[1,3,5,6,7])
    def test_recover_exact_echo_then_valid_speech(self):
        from editorial import parsed_lines
        doc=moves.SOURCES['wonton']
        demo=moves.writing(doc,pool(self.b,self.obs)[0][:5],'')[2][0][1]
        title,items=parsed_lines(demo)
        for prefix in (demo,'\n'.join(v for _,v in items),title+'\n'+'\n'.join(f'{n}. {v}' for n,v in items)):
            for suffix in ('\n'.join(self.lines),'Bàn tay giữ vỏ\n'+'\n'.join(f'{i} | {v}' for i,v in enumerate(self.lines,1))):
                raw=prefix+'\n\n'+suffix
                self.brain.reply.return_value=raw
                v=moves.compact_story(self.brain,self.b,dict(seconds=18),self.obs)
                self.assertEqual([q['text'] for q in v['beats']],self.lines)
                self.assertEqual(read(self.p/'editorial-check.json')['examplePrefixes'],[1])
                self.assertFalse(v.get('needsReview'))
                self.assertNotIn('bóng',v['title'])
    def test_no_partial_or_repeated_example(self):
        doc=moves.SOURCES['wonton']
        demo=moves.writing(doc,pool(self.b,self.obs)[0][:5],'')[2][0][1]
        for raw in (demo+'\n'+'\n'.join(self.lines[2:]),demo+'\n'+demo, demo.splitlines()[3]+'\n'+'\n'.join(self.lines),
                    demo+'\n'+'\n'.join(self.lines)+'\nĐây là kết luận.\nThêm lời nhận xét.'):
            self.assertRaises(Problem,moves.motion_answer,raw,demo,5,doc['label'])
    def test_commentator_is_not_the_cook(self):
        from mind import stage
        self.lines[1]='Mình đang gói hoành thánh vào khay.'
        self.brain.reply.return_value='\n'.join(self.lines)
        self.brain.name='vlm2'
        v=stage(self.brain,self.b,dict(seconds=18,guides=False),self.obs)
        self.assertTrue(v['needsReview'])
        self.assertEqual(len(read(self.p/'editorial-check.json')['rejected']),2)
        self.assertNotIn('hai quả bóng',self.brain.reply.call_args_list[1].args[1])
        self.assertEqual(self.brain.reply.call_count,2)
    def completed(self):
        self.brain.name='vlm2'
        f=write(self.p/'source','Fake asset only for tests.')
        self.b['assets'][0]['path']=str(f)
        self.stubs=[]
        for i,x in enumerate(self.obs):
            x.update(image=f'analysis/v00-{i:04d}.jpg')
            self.stubs.append({key:x[key] for key in ('id','asset','at','image')})
        write(self.p/'observations.json',self.obs)
        write(self.p/'shots.json',self.stubs)
        def log(tag,*args,**kwargs):
            write(self.p/'decisions'/(tag+'.json'),dict(response='lời thiếu',model=self.brain.name))
            return 'lời thiếu'
        self.brain.reply.side_effect=log
    def test_complete_observation_without_a_valid_draft(self):
        from mind import stage
        import angles
        self.completed()
        with mock.patch.object(angles,'file_sha',return_value=self.b['assets'][0]['sha256']):
            v=stage(self.brain,self.b,dict(seconds=18,guides=True),self.obs)
        self.assertEqual(self.brain.reply.call_count,2)
        self.assertTrue(v['guided']);self.assertTrue(v['noAIDraft'])
        self.assertFalse((self.p/'ai-original.json').exists())
        self.assertFalse(read(self.p/'editor-notes.json')['rawIDs'])
        self.assertIn('decisions',read(self.p/'editor-notes.json')['writing'])
        self.assertTrue(all(row['origin']=='editor' and row['supportText'] for row in v['beats']))
    def test_never_replace_a_personal_request_or_unseen_frames(self):
        from mind import stage
        import angles
        self.completed()
        opts=dict(seconds=18,guides=True)
        self.assertRaises(Problem,stage,self.brain,self.b,opts,self.obs) # changed file
        with mock.patch.object(angles,'file_sha',return_value=self.b['assets'][0]['sha256']):
            def refuse(o=opts):self.assertIsNone(angles.recover_edition(self.p,self.b,o,'vlm2'))
            refuse(dict(opts,guides=False));refuse(dict(seconds=18));refuse(dict(opts,focus='Một cách gói khác'))
            write(self.p/'lesson.json',dict(text='Lời của kênh.'));refuse();(self.p/'lesson.json').unlink()
            write(self.p/'observations.json',self.obs[:-1]);refuse()
            for field,val in [('image','different.jpg'),('id',99),('at',1.33),('seen',''),('usable',None)]:
                write(self.p/'observations.json',[dict(self.obs[0],**{field:val}),*self.obs[1:]]);refuse()
            write(self.p/'observations.json',self.obs);write(self.p/'slates.json',dict(omit=[1,2,3]));refuse()
            (self.p/'slates.json').unlink();(self.p/'decisions/motion-small-2.json').unlink();refuse()
        self.assertFalse((self.p/'editor-notes.json').exists())
