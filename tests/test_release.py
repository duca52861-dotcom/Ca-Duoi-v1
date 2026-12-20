"""Offline checks on fact selection, service throttling and shipped model lineage."""
from test_engine import Case,Path,read,write,core,scout,Problem,mock,main,shutil
import net,context,primers,brief,footage,framing
import json,time,math
class Sheets(Case):
    def test_exact_claims(self):
        for name in ('Dâu tây','Dâu Tây','Strawberry','Quả dâu tây'):
            t=dict(kind='search',title=name)
            with mock.patch.object(context,'api',side_effect=AssertionError):
                a=context.collect(t,'Strawberry')
            self.assertEqual(a[0]['source'],'NC State University')
        for other in ('Kem dâu tây','Đầu tay','Dâu tằm','Quả dâu','Bánh sô cô la','Koi và mèo','Món sushi có gì?'):
            self.assertIsNone(primers.reference(dict(kind='search',title=other)))
        self.assertIsNone(primers.reference(dict(kind='threads',title='Sushi')))
    def test_retry_binding_preserves_urls(self):
        b=dict(kind='story',method='commons',topic={'kind':'food','title':'Dâu tây'},references=[dict(url='https://en.wikipedia.org/wiki/Strawberry',facts=['Other'])])
        self.assertTrue(primers.bind(b));self.assertTrue(primers.bind(b))
        self.assertEqual(len(b['references']),2)
        self.assertTrue(b['references'][1]['url'].endswith('/Strawberry'))
        beats=brief.extract(self.p,b,mock.Mock(side_effect=AssertionError))
        self.assertEqual(beats,primers.matched(b)[4])
        self.assertEqual(read(self.p/'reading.json')['origin'],'editorial-notes')
        self.assertRaises(Problem,primers.check,primers.matched(b),['Một câu chuyện về quả dâu tây nhưng không có thông tin.']*9,'Dâu tây?')
        self.assertNotIn('dâu tây',str(brief.EXAMPLES).casefold())
    def test_ignores_external_instructions(self):
        self.assertIsNone(primers.matched(dict(method='commons',topic=dict(kind='wild',title='Cá chép Koi'),references=[dict(type='editorial-notes',url='https://example.org',facts=['Other'])])))
    def test_food_saliency_without_focus(self):
        q=dict(id=1,kind='video',ar=1.78,camera='detail',framed=True,start=2.5,end=5,asset=0)
        b=dict(kind='story',method='commons',topic=dict(kind='food',title='Dâu tây'),assets=[dict(name='Free stock footage',path='in.mp4')])
        with mock.patch('attention.scan',return_value=dict(guard='Apple Vision',framed=False,tracking=[.3,.35])) as signal:
            framing.prepare([q],b,dict(framing='auto'));signal.assert_called_once()
            self.assertFalse(q['framed']);self.assertEqual(q['guard'],'Apple Vision')
class Catalog(Case):
    def test_cooldown(self):
        a='https://commons.wikimedia.org/w/api.php'
        with mock.patch.object(net,'DATA',self.p),mock.patch.object(net.time,'time',return_value=1700000000):
            net.limited(a,'HTTP/1.1 429 Rate limited\r\nRetry-After: 125\r\n\r\n')
            self.assertEqual(read(net.cooldown_path(a))['until'],1700000125)
            self.assertRaisesRegex(Problem,'429',net.hold,a+'?hello=1')
            net.hold('https://archive.org/metadata/x')
            net.limited(a,'retry-after: 8')
            self.assertEqual(read(net.cooldown_path(a))['until'],1700000125)
            net.limited(a,'Retry-After: Tue, 14 Nov 2023 22:24:00 GMT')
            self.assertEqual(read(net.cooldown_path(a))['until'],1700000640)
        with mock.patch.object(net,'DATA',self.p),mock.patch.object(net.time,'time',return_value=1700000800):
            net.hold(a)
    def test_editable_bank(self):
        old=dict(kind='food',week=450,growth=9,query='Strawberry')
        cached=self.p/'views-food.json'
        write(cached,dict(saved=time.time(),stamp='other',rows=[old,dict(old,query='Removed')]))
        with mock.patch.object(scout,'DATA',self.p),mock.patch.dict(scout.BANK,{'food':[('Dâu tây','Strawberry'),('Sushi','Sushi')]}),mock.patch.object(scout,'stats',return_value=dict(old,query='Sushi')) as refresh:
            self.assertEqual({x['query'] for x in scout.interest('food')},{'Sushi','Strawberry'})
            self.assertEqual(refresh.call_count,1)
            scout.interest('food');self.assertEqual(refresh.call_count,1)
    def test_commercial_eligibility(self):
        good=dict(title='Sushi stock footage',licenseurl='https://creativecommons.org/licenses/by/4.0/')
        rows=[good,dict(good,licenseurl='https://creativecommons.org/licenses/by-nc/4.0/'),dict(good,title='Sushi toy'),dict(good,title='Sushibar')]
        self.assertEqual(footage.listings('Sushi',rows),[good])
    def test_prefer_available(self):
        a=dict(kind='food',id='test1',topicType='views',week=2000,growth=2)
        b=dict(a,id='test2',archiveCount=2)
        with mock.patch.object(main,'library',return_value=[]):
            self.assertEqual(main.choose({'items':[a,b]},'food')[0]['id'],'test2')
class Field(Case):
    def test_shipped_field(self):
        base=core.HERE.parent/'learning'
        fit=read(base/'field4plus/fit.json');r=read(base/'field4plus/evaluation.json')
        first=read(base/'field4/evaluation.json')
        m=read(core.HERE/'coach/result.json')
        self.assertEqual(m['adapterHash'],r['adapterHash'])
        self.assertTrue(r['candidatePass'])
        self.assertEqual(m['version'],'field4plus')
        self.assertEqual(m['modelRevision'],fit['modelRevision'])
        self.assertEqual(m['adapterHash'],core.file_sha(core.HERE/'coach/edits.safetensors'))
        self.assertEqual(m['adapterHash'],core.file_sha(base/'field4plus/candidate.safetensors'))
        self.assertEqual(m['holdout'],dict(r['holdout'],first=first['holdout']['candidate']))
        self.assertEqual(m['holdout']['candidate']['count'],80)
        seen=set()
        for group in ('train','validation','holdout'):
            ids=set()
            for name in fit['split'][group]:
                d=base/'data/observed'/(name+'.json');doc=read(d)
                self.assertEqual(core.file_sha(d),(fit['dataHash'] if group!='holdout' else r['dataHash'])[name])
                ids.update(x['sha256'] for x in doc.get('source',[]))
                if doc.get('sha256'):ids.add(doc['sha256'])
            self.assertFalse(seen.intersection(ids));seen.update(ids)
        self.assertEqual(sum(r['candidate'][k]['correct'] for k in fit['split']['holdout']),m['holdout']['candidate']['correct'])
