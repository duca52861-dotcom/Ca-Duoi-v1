"""Compare only real, saved narration with the current edit."""
import json, copy
from test_engine import Case, write
import script_history

def plan(*pairs, **kw):
    return dict(dict(title='Nhìn kỹ một chút', model='vlm4', decision='narration',
                     beats=[dict(id=i,text=t) for i,t in pairs]), **kw)

class History(Case):
    def setUp(self):
        super().setUp()
        self.src=self.p/'ai-original.json'
        self.bundle=dict(kind='story',assets=[{'name':'Một'},{'name':'Hai'}])
        self.shots={k:dict(asset=int(k>3),kind='video',at=k*1.25) for k in range(1,9)}
        self.original=plan((1,'Chim nhấc chân.'),(2,'Nước gợn sóng.'),(3,'Cá lặn xuống.'))
        write(self.src,self.original)
    def diff(self, saved, **bundle):
        return script_history.describe(self.p,dict(self.bundle,**bundle),saved,self.shots)
    def test_match_unique_words_before_frames(self):
        new=plan((2,'Chim nhấc chân.'),(4,'Nước gợn sóng.'),(3,'Cá quẫy đuôi.'))
        d=self.diff(new)
        self.assertEqual(d['counts'],dict(moved=2,wording=1))
        self.assertEqual([(x['before']['id'],x['after']['id']) for x in d['rows']],[(1,2),(2,4),(3,3)])
        r=d['rows'][1]
        self.assertEqual((r['before']['at'],r['before']['asset'],r['after']['at'],r['after']['asset']),(2.5,1,5,2))
        self.assertTrue(d['multi'])
        self.assertFalse(d['reordered'])
    def test_reorder_add_remove_never_pairs_by_position(self):
        new=plan((4,'Diệc rình cá.'),(3,'Cá lặn xuống.'),(1,'Chim nhấc chân.'),(5,'Kết thúc.'))
        d=self.diff(new)
        self.assertTrue(d['reordered'])
        self.assertEqual(d['counts'],dict(same=2,added=2,removed=1))
        self.assertEqual([r['after']['seq'] if r['after'] else None for r in d['rows']],[1,2,3,4,None])
        self.assertEqual([r['before']['seq'] if r['before'] else None for r in d['rows']],[None,3,1,None,2])
    def test_repeated_words_cannot_establish_move(self):
        write(self.src,plan((1,'Cùng nhìn nhé.'),(2,'Cùng nhìn nhé.')))
        d=self.diff(plan((2,'Cùng nhìn nhé.'),(3,'Cùng nhìn nhé.')))
        self.assertEqual(d['counts'],dict(added=1,same=1,removed=1))
        self.assertEqual(d['rows'][0]['before']['id'],2)
    def test_unchanged_hidden_title_or_order_only_accepted(self):
        self.assertIsNone(self.diff(self.original))
        d=self.diff(dict(self.original,title='Cánh diệc'))
        self.assertEqual((d['afterTitle'],d['counts']),('Cánh diệc',{'same':3}))
        self.assertTrue(self.diff(dict(self.original,beats=self.original['beats'][::-1]))['reordered'])
    def test_comic_clears_timestamps_and_unknown_metadata(self):
        self.shots[1]['kind']='image'
        self.shots[2]['at']=float('nan')
        self.original['beats'][0]['prompt']='private test prompt'
        self.original.update(needsReview=True,raw='untrusted raw text')
        write(self.src,self.original)
        saved=plan((1,'Đổi câu đầu.'),(2,'Câu thứ hai.'),edited=True)
        state=copy.deepcopy(saved)
        start=self.src.read_bytes()
        d=self.diff(saved,kind='comic')
        self.assertTrue(d['flagged'])
        self.assertIsNone(d['rows'][0]['before']['at'])
        self.assertIsNone(d['rows'][1]['before']['at'])
        self.assertNotIn('private test prompt',json.dumps(d))
        self.assertNotIn('untrusted raw text',json.dumps(d))
        self.assertEqual(self.src.read_bytes(),start)
        self.assertEqual(saved,state)
        self.assertEqual([f.name for f in self.p.iterdir()],['ai-original.json'])
    def test_malformed_or_unsupported(self):
        changed=plan((1,'Sửa lại.'))
        self.assertIsNone(self.diff(changed,kind='threads'))
        for kw in [dict(noAIDraft=True),dict(partialAI=True),dict(beats=[])]:
            self.assertIsNone(self.diff(dict(changed,**kw)))
        for k in ['guided','partialAI','edited']:
            write(self.src,dict(self.original,**{k:True}))
            self.assertIsNone(self.diff(changed))
        for src in ['{broken',[],plan((1,'Câu một'),(1,'Câu trùng')),plan((99,'Không có hình')),
                    plan((True,'Không phải số thứ tự')),plan((1,' ')),plan((1,[])),
                    dict(self.original,decision='fragment'),dict(self.original,model='manual'),
                    dict(self.original,title={'raw':'private'}),'['*1600+']'*1600]:
            write(self.src,src)
            self.assertIsNone(self.diff(changed))
    def test_missing_linked_and_oversized_original(self):
        changed=plan((1,'Chỉ còn một câu.'))
        target=self.p/'other.json'
        self.src.rename(target)
        self.assertIsNone(self.diff(changed))
        self.src.symlink_to(target)
        self.assertIsNone(self.diff(changed))
        self.src.unlink()
        write(self.src,dict(self.original,raw='x'*512001))
        self.assertIsNone(self.diff(changed))
