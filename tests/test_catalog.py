"""A large local catalog returns metadata first, then one page of thumbnails."""
from test_engine import Case,Path,write,mock,Problem,main,core

class Catalog(Case):
    def test_full_index_and_visible_page(self):
        with mock.patch.object(main,'LIB',self.p),mock.patch.object(core,'LIB',self.p):
            for i in range(88):
                d=self.p/('20261220-12%04d-33ad'%i)
                write(d/'status.json',dict(status='planned',title='Gói bánh'))
                write(d/'story.json',dict(title='Một tay',edition='Gói hoành thánh',beats=[dict(id=1)]))
                (d/'thumbnail.jpg').write_bytes(b'jpeg')
            self.assertEqual(len(main.dispatch(dict(action='library'))),70)
            allrows=main.dispatch(dict(action='library',catalog=True))
            self.assertEqual(len(allrows),88)
            self.assertEqual(sum(bool(x['cover']) for x in allrows),3)
            self.assertEqual(allrows[-1]['edition'],'Gói hoành thánh')
            ids=[x['id'] for x in allrows[-20:]]
            got=main.dispatch(dict(action='library',thumbnails=ids))
            self.assertEqual(list(got),ids)
            self.assertTrue(all(v.startswith('data:image/jpeg;base64,') for v in got.values()))
            self.assertRaises(Problem,main.covers_for_page,ids+ids)
            self.assertRaises(Problem,main.covers_for_page,'../outside')
            self.assertEqual(main.covers_for_page(['../outside',ids[0],ids[0]]),{ids[0]:got[ids[0]]})
    def test_linked_cover_is_ignored(self):
        p=self.p/'thumbnail.jpg'
        (self.p/'note').write_text('privacy')
        p.symlink_to(self.p/'note')
        self.assertEqual(main.jpeg(p),'')
    def test_hidden_or_archived_projects_are_not_scanned(self):
        with mock.patch.object(main,'LIB',self.p),mock.patch.object(core,'LIB',self.p):
            old=self.p/'Thử nghiệm cũ'/'20261220-120000-0000'
            write(old/'status.json',dict(status='planned',title='old'))
            (self.p/old.name).symlink_to(old,target_is_directory=True)
            write(self.p/'aaaaaaaa-bbbbbb-cccc'/'status.json',dict(status='planned'))
            self.assertEqual(main.dispatch(dict(action='library',catalog=True)),[])
