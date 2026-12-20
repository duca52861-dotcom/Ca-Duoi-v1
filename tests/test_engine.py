"""Small deterministic regressions. No model loads, user files or network needed."""
import contextlib,io,json,os,sys,tempfile,unittest,math,hashlib,shutil,time
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'engine/src')]
testroot=tempfile.TemporaryDirectory(prefix='ca-duoi-unit-')
os.environ['CADUOI_DATA']=testroot.name+'/data'
os.environ['CADUOI_MOVIES']=testroot.name+'/movies'
import core,main,work,writer,mind,opinion,scout,acquire,comparison,framing,inspect_media,decision,ocean,editorial,cut
from core import Problem,write,read,fold,LIB,DATA
from read_cards import json_story
from threads_read import conversation,search
import shorts
import numpy as np
import cv2 as cv
class Case(unittest.TestCase):
    def setUp(self):
        core.dirs()
        self.area=tempfile.TemporaryDirectory(dir=testroot.name);self.addCleanup(self.area.cleanup)
        self.p=Path(self.area.name)
    def make_job(self):
        p=core.project();self.addCleanup(shutil.rmtree,p,True);return p
class Inputs(Case):
    def test_settings_clamp(self):
        x=core.safe_options(dict(speed=9,count=50,seconds=-5,style='broken'))
        self.assertEqual((x['speed'],x['count'],x['seconds'],x['style']),(1.3,8,60,'auto'))
        self.assertEqual(core.safe_options({'seconds':float('nan')})['seconds'],75)
        self.assertEqual(core.safe_options({'seconds':999})['seconds'],165)
        self.assertRaises(Problem,core.safe_options,{'voice':'fake'})
    def test_thread_permalink(self):
        self.assertEqual(scout.thread_link('https://threads.net/@story/post/ABCDE938?tracking=1'),'https://www.threads.com/@story/post/ABCDE938')
        for u in ('http://threads.net/@x/post/ABCDE','https://example.com/@x/post/ABCDE','https://www.threads.com/login','https://www.threads.com/@x/post/AAA/another'):
            self.assertRaises(Problem,scout.thread_link,u)
    def test_clean_hosts(self):
        from net import permit
        for url in ('https://archive.org/details/X','https://upload.wikimedia.org/abc','https://oceanexplorer.noaa.gov/multimedia/sample'):self.assertEqual(permit(url),url)
        for url in ('file:///tmp/demo','https://example.com/demo','https://fakearchive.org/list','https://user@archive.org/demo','http://archive.org/x'):self.assertRaises(Problem,permit,url)
    def test_safe_rights(self):
        from footage import legal
        self.assertTrue(legal('https://creativecommons.org/licenses/by/4.0/'))
        self.assertTrue(legal('http://creativecommons.org/publicdomain/zero/1.0'))
        for x in ('','https://creativecommons.org/licenses/by-nc/4.0/','https://creativecommons.org/licenses/by-nd/4.0/'):self.assertFalse(legal(x))
        self.assertFalse(acquire.wiki_lic({'LicenseShortName':{'value':'CC BY-NC 4.0'}}))
    def test_selected_job(self):
        valid=self.make_job();self.assertEqual(core.validated_job(valid.name),valid)
        for v in ['...',valid.name+'/sub','../movies/','',None]:self.assertRaises(Problem,core.validated_job,v)
    def test_window_is_bound_to_real_source(self):
        from fieldnotes import edition,window
        b=dict(method='film',assets=[dict(sha256='0'*64,name='Spring')]);self.assertIsNone(edition(b))
        b['assets'][0]['sha256']='916523651f3d6a38ec98a9f35e48daf7591e21baba473e1d1cf9a7c5dac42031'
        self.assertEqual(edition(b)[0],'Spring');self.assertFalse(window(b,4));self.assertTrue(window(b,22))
    def test_subtitles(self):
        s=write(self.p/'clock.srt','1\n00:00:01,040 --> 00:00:03,150\n[Music]\n\n2\n00:00:04.123 --> 00:00:05.450\n<b>Lần này thì sao?</b>\n')
        self.assertEqual(inspect_media.srt(s),[(4.123,5.45,'Lần này thì sao?')])
    def test_shot_replacement(self):
        b={'kind':'story','warnings':[]}
        s=dict(title='Một chuyện',beats=[dict(id=i,text='Một câu đầy đủ.',kind='main') for i in (2,4)])
        e=dict(beats=[dict(id=2,text='Dòng mở đầu đã thay.',replaceWith=3),dict(id=4,text='Câu cuối đây.')])
        r=work.validate_script(s,e,b,{2,3,4});self.assertTrue(r['edited'])
        self.assertEqual([v['id'] for v in r['beats']],[3,4]);self.assertEqual(s['beats'][0]['id'],2)
        self.assertRaises(Problem,work.validate_script,s,e,b,{2,4})
        e['beats'][0]['replaceWith']=4;self.assertRaises(Problem,work.validate_script,s,e,b,{2,4})
    def test_edited_post_label(self):
        s=dict(title='Góc nhìn',beats=[dict(id=1,text='Bản gốc trên mạng.',quoted=True,kind='open',group=0),dict(id=2,text='Thử thay cách xếp đồ.',kind='main',group=1),dict(id=3,text='Bạn thấy thế nào?',kind='take',group=0)])
        changes=dict(beats=[dict(id=x['id'],text=x['text']) for x in s['beats']]);changes['beats'][0]['text']='Tóm tắt lại một ý.'
        out=work.validate_script(s,changes,dict(kind='threads'));self.assertFalse(out['beats'][0]['quoted'])
    def test_no_contact_in_speech(self):
        self.assertFalse(mind.safe_text('Gọi 0912 345 678 nhé'))
        self.assertFalse(mind.safe_text('Xem https://example.org'))
        self.assertTrue(mind.safe_text('Con cá màu cam đang bơi.'))
    def test_clean_contacts_and_prompts(self):
        self.assertTrue(mind.ambiguous('A shape resembling a pastry'))
        self.assertFalse(mind.ambiguous('A small winged creature lying on the ground.'))
        self.assertEqual(mind.verify_beats({'beats':[{'id':8,'text':'Câu thiếu hình đã xem.'}]},{1,2}),[])
    def test_reentrant_job_lock(self):
        with core.runlock():
            with self.assertRaises(Problem):
                with core.runlock():pass
class Stories(Case):
    def test_parent_and_top_hearts(self):
        s={'post':{'id':'1','text':'Ăn món gì vào tối nay?'},'replies':[
            dict(id='2',text='Tối nào ăn cơm cũng ngon.',like_count=7),dict(id='3',text='Mình chọn một bát phở nóng.',likes=16),
            dict(id='4',text='Món ấy ở đâu vậy?',parent_id='3'),dict(id='5',text='Sao cũng được hết nha.',root_post='not_this')]}
        src=json_story(write(self.p/'input.json',s),self.p,True)
        m,blocks,flags=shorts.read_story(src)
        top=shorts.select(m,blocks,1,self.p,'likes')
        self.assertEqual(len(blocks),2);self.assertEqual(top[0]['likes'],16);self.assertEqual(top[0]['children'],['Món ấy ở đâu vậy?'])
        self.assertTrue(read(self.p/'source-map.json')['omissions'])
    def test_no_made_up_likes(self):
        self.assertRaises(ValueError,shorts.select,{},[{'id':1,'likes':None}],1,self.p,'likes')
    def test_official_responses(self):
        def api(s,p):
            if s=='123':return dict(id='123',text='Cuối tuần bạn làm gì?')
            if s=='123/conversation':return {'data':[dict(id='321',text='Mình ở nhà đọc sách.',replied_to={'id':'123'},like_count=123),dict(id='322',text='Bị thiếu mã cha nên bỏ.')]}
            return {'data':[dict(id='123',text='Câu gốc ở đây này.',username='unused')]}
        r=conversation('123',api);self.assertEqual(len(r['replies']),1);self.assertEqual(r['skipped'],1)
        self.assertNotIn('likes',r['replies'][0]);self.assertNotIn('username',search('cuối tuần','TOP',api)['data'][0])
    def test_unsafe_headline(self):
        for s in ('Xem thêm phần sau…','Chơi lẹ lên.tại c ngày nào cũng xách bình nước đi làm ấy nên c thấy nó rất hạp với.','Ai có biết link mua thì inbox mình để được tư vấn không?'):
            self.assertLess(scout.reply_value(dict(topicType='headline',title=s)),0)
    def test_no_invented_comments(self):
        self.assertTrue(editorial.violations('Cư dân mạng đều khẳng định điều này.',dict(kind='threads')))
        for x in ['Mình cũng từng uống nhầm ly trà của người khác.','Nếu như lần này mình sẽ.','Mình muốn kể lại một điều…']:
            self.assertTrue(opinion.bad(x,dict(kind='threads')))
    def test_quote_and_original(self):
        b=dict(method='opinion',kind='threads',context='Đặt bánh đúng tên nhưng tiệm lại ghi sai tuổi.')
        raw='Chiếc bánh sai tuổi\nMình tò mò nhất là mình có thể giữ nguyên cái bánh hay không.\nNếu là mình, mình sẽ hỏi tiệm xem có đổi riêng phần chữ được không.\nVì chỉ có tuổi bị nhầm, đâu cần làm lại cả một chiếc bánh.\nBạn sẽ giữ cái bánh hay đổi phần chữ?'
        s=opinion.parse(raw,b,'test');self.assertEqual(s['beats'][0]['text'],b['context'])
        self.assertTrue(s['beats'][0]['quoted']);self.assertEqual(opinion.assess(s,b),[])
        s['beats'][0]['text']='Nội dung không có trong bài.';self.assertTrue(opinion.assess(s,b))
    def test_sources_over_guesses(self):
        b={'method':'ocean','kind':'story','assets':[{'name':'Glass Squid'}],'context':'Visible below each eye are photophores, which are light-producing organs.'}
        self.assertTrue(editorial.violations('Mực thủy tinh dùng nó để giao tiếp và ngụy trang.',b,True))
        self.assertFalse(editorial.violations('Mực thủy tinh có cơ quan phát sáng dưới mắt.',b,True))
    def test_unsupported_number(self):
        b=dict(kind='story',method='local',context='Một khu rừng.',assets=[])
        s=dict(title='Con số',beats=[dict(id=1,text='Có tới 920 con cá ở đây.')])
        errors,_=editorial.story_audit(s,b,[dict(id=1,usable=True)])
        self.assertTrue(any('con số' in w for w in errors))
    def test_blocking_review(self):
        s=dict(title='Tiêu đề',needsReview=True,beats=[dict(id=1,text='Câu mở đầu.',kind='open')])
        self.assertRaises(Problem,work.validate_script,s,dict(beats=s['beats']),dict(kind='story',warnings=[]))
    def test_only_use_known_shots(self):
        b=dict(kind='story',method='local',assets=[])
        s=dict(title='Câu chuyện',beats=[dict(id=9,text='Góc hình không khớp với lời.')])
        self.assertTrue(editorial.story_audit(s,b,[dict(id=2,usable=True)])[0])
    def test_script_format(self):
        title,lines=editorial.parsed_lines('Tựa: Trên đường về\n1 | Câu hỏi ở đây?\n2. Câu trả lời ở đó.')
        self.assertEqual(title,'Trên đường về');self.assertEqual([k for k,t in lines],[1,2])
    def test_no_duplicate_news(self):
        t=dict(id='only',kind='food',week=950,growth=12)
        with mock.patch.object(main,'library',return_value=[dict(topicId='only',topicType='food',video=True)]):
            self.assertFalse(main.choose({'items':[t]},'food'))

