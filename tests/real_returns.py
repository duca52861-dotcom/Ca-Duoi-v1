"""Exercise the same-package two-export flow using copies of two real CapCut MP4s.
Provide the path to a project with both versions already paired. Never changes a
source project or prints anything about the assignment of its anonymous sides.
"""
from pathlib import Path
import os,sys,tempfile,shutil,json,time,hashlib,contextlib,io
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'engine/src')]
def read(p):return json.loads(p.read_text())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
source=Path(sys.argv[1]).expanduser().resolve()
names={'Chữ':'capcut-chu-cc190001.mp4','Chữ và hình':'capcut-hinh-cc200002.mp4'}
files={}
for f in (source/'So-sanh').glob('*/review.json'):
    d=read(f)
    if d.get('type')=='capcut' and d.get('scope') in names:
        files[d['scope']]=next(f.parent/(key+'.mp4') for key,v in d['variants'].items() if v['engine']=='capcut')
assert names.keys()==files.keys()
original={p:(sha(p),p.stat().st_mtime_ns) for p in [source/'video.mp4',*files.values(),*(source/'So-sanh').glob('*/review.json')]}
with tempfile.TemporaryDirectory(prefix='caduoi-returns-') as td:
    root=Path(td);os.environ['CADUOI_DATA']=str(root/'data');os.environ['CADUOI_MOVIES']=str(root/'movies')
    import main,comparison
    job=root/'movies'/source.name
    assert comparison.LIB==job.parent and job.parent!=source.parent
    folder=job/'CapCut';folder.mkdir(parents=True)
    for s in ['look.json','check.json','story.json','options.json','sources.json','status.json','video.mp4','CapCut/dung.json','CapCut/chi-dao.json']:
        if (source/s).exists():shutil.copyfile(source/s,job/s)
    for idx,(scope,f) in enumerate(files.items()):
        path=folder/names[scope]
        shutil.copyfile(f,path)
        os.utime(path,(time.time()-6+idx,time.time()-6+idx))
    def run(a,**extra):
        with contextlib.redirect_stdout(io.StringIO()):return main.dispatch(dict(action=a,job=job.name,**extra))
    snapshot=run('comparisons')
    assert not snapshot['pairs'] and len(snapshot['pending'])==2
    got=set()
    for row in snapshot['pending']:
        p=run('compare',returned=True,returnName=row['returnName'])
        assert 'labels' not in p and 'audit' not in p and 'variants' not in p and not p['voted']
        assert p['scope'] in names and names[p['scope']]==row['returnName']
        assert p['stats']['audioMatches']==5 and p['stats']['aligned']
        print('Verified',p['scope'],p['stats']['audioMatches'],'points,',p['stats']['maxDelayMs'],'ms',flush=True)
        confirmed=run('compare',returned=True,returnName=row['returnName'])
        assert confirmed['id']==p['id']
        got.add(p['scope'])
    assert got==set(names)
    current=run('comparisons')
    assert not current['pending'] and len(current['pairs'])==2
    for p in current['pairs']:run('vote',pair=p['id'],ratings={'picture':'A','text':'B'},choice='tie',note='Phiếu kiểm tra tạm')
    stats=run('comparisons')['totals']['capcut']
    assert stats['count']==2 and stats['sources']==1 and stats['projects']==1
    assert set(stats['byScope'])==set(names) and all(s['ties']==1 for s in stats['byScope'].values())
    for p in current['pairs']:run('unvote',pair=p['id'])
    assert run('comparisons')['totals']['capcut']['count']==0
assert original=={p:(sha(p),p.stat().st_mtime_ns) for p in original}
print('PASS · Two real exports, both scopes, one source, no duplicates or changes to user files.')
