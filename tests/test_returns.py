"""Only designated, completed CapCut exports may become suggested blind pairs."""
import os,time,hashlib
from unittest import mock
from test_engine import Case,Problem,write,core
import comparison as ab

class Returns(Case):
    def setUp(self):
        super().setUp()
        self.job=self.make_job();self.folder=self.job/'CapCut';self.folder.mkdir()
        self.meta=dict(job=self.job.name,version=1,visual='hinh-sach.mp4',embeddedCards=False,
                       cleanHash='2'*64,originalHash=hashlib.sha256(b'original').hexdigest())
        write(self.folder/'dung.json',self.meta)
        (self.job/'video.mp4').write_bytes(b'original')
        write(self.job/'story.json',dict(title='Video thử'))
        self.text='capcut-chu-af1078db.mp4'
        self.zoom='capcut-hinh-ab123456.mp4'
    def add(self,name,data=b'a',at=100):
        f=self.folder/name;f.write_bytes(data*33000)
        os.utime(f,(at,at));return f
    def test_unique_pending_names_and_time_order(self):
        self.add(self.zoom,b'b',125);p=self.add(self.text,b'a',93)
        self.add('capcut-chu-01020304.mp4',b'a',157)
        self.add('hinh-sach.mp4',b'c')
        self.add('capcut-the-00ffaa99.mp4',b'd',time.time()+20)
        self.add('ban-doi-chieu.mp4',b'e',200)
        q=ab.awaiting(self.job,[])
        self.assertEqual(len(q),3)
        self.assertEqual(q[0]['returnName'].split('-')[1],'chu')
        self.assertEqual(q[1]['returnName'],self.zoom)
        self.assertEqual(q[-1]['returnName'],'ban-doi-chieu.mp4')
        self.assertEqual(set(q[0]),{'returnName','job','title'})
        self.assertEqual(len(ab.awaiting(self.job,[dict(variants={'B':dict(sha=core.file_sha(p))})])),2)
    def test_narrow_allowlist(self):
        p=self.add(self.text)
        self.assertEqual(ab.returned_video(self.job,True,self.text),p)
        for name in ['../video.mp4','hinh-sach.mp4','the-threads.mp4','captions.mp4','capcut-chu-zzzzzzzz.mp4','capcut-chu-ab123456.mp4\n',
                     'capcut-chu-1234.mp4','capcut-chu-12345678.MP4','wrong',None,[],0,{}]:
            self.assertIsNone(ab.returned_video(self.job,True,name))
        f=self.folder/self.zoom;f.symlink_to(p)
        self.assertIsNone(ab.returned_video(self.job,True,self.zoom))
        (self.folder/'dung.json').unlink()
        (self.folder/'dung.json').symlink_to(self.job/'story.json')
        self.assertIsNone(ab.returned_video(self.job,True,self.text))
    def test_wrong_project_or_original(self):
        self.add(self.text)
        write(self.folder/'dung.json',dict(self.meta,job='not-this-job'))
        self.assertRaises(Problem,ab.returned_video,self.job,True,self.text)
        write(self.folder/'dung.json',self.meta)
        (self.job/'video.mp4').write_bytes(b'changed')
        self.assertRaises(Problem,ab.returned_video,self.job,True,self.text)
    def test_scope_requires_matching_plan(self):
        self.assertEqual(ab.requested_scope(self.job,self.text),'Chữ')
        self.assertEqual(ab.requested_scope(self.job,self.zoom),'')
        p=self.folder/'chi-dao.json'
        data=dict(job=self.job.name,cleanHash=self.meta['cleanHash'],events=[dict(startMs=1500)],version=1)
        write(p,data);self.assertEqual(ab.requested_scope(self.job,self.zoom),'Chữ và hình')
        for kw in [dict(events=[]),dict(events=['evt']*9),dict(cleanHash='mismatch'),dict(job='unknown')]:
            write(p,dict(data,**kw));self.assertEqual(ab.requested_scope(self.job,self.zoom),'')
        write(self.folder/'dung.json',dict(self.meta,embeddedCards=True))
        self.assertEqual(ab.requested_scope(self.job,self.text),'')
        for name in ['ban-doi-chieu.mp4','capcut-the-00000000.mp4']:
            self.assertEqual(ab.requested_scope(self.job,name),'')
    def test_skip_verified_return_until_file_changes(self):
        p=self.add(self.text)
        current=[dict(variants={'A':dict(sha=core.file_sha(p),returnStamp=ab.return_stamp(p))})]
        with mock.patch.object(ab,'file_sha',side_effect=AssertionError('should not read again')):
            self.assertFalse(ab.awaiting(self.job,current))
        self.add(self.text,b'b',275)
        self.assertEqual(len(ab.awaiting(self.job,current)),1)
    def test_race_keeps_incomplete_files_out(self):
        self.add(self.text)
        with mock.patch.object(ab,'return_stamp',side_effect=[[1,2,3,4,5],[1,2,6,7,8]]):
            self.assertFalse(ab.awaiting(self.job,[]))
    def test_selected_file_only(self):
        p=self.add(self.text);self.add(self.zoom,b'b')
        with mock.patch.object(ab,'make',return_value={'ok':True}) as make:
            result=ab.new(self.job,dict(returned=True,returnName=self.text))
        self.assertTrue(result['ok'])
        self.assertEqual(make.call_args.args,(self.job,p,'capcut'))
        self.assertEqual(make.call_args.kwargs['scope'],'Chữ')
