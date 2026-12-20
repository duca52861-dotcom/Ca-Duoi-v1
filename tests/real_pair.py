"""Run against a private copy of a completed, genuinely different CapCut pair."""
from pathlib import Path
import sys,os,tempfile,contextlib,io,shutil,json,time
root=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(root/'engine'),str(root/'engine/src')]
def sha(path):
    import hashlib
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
area=Path(sys.argv[1]).expanduser().resolve()
if not (area/'CapCut'/'dung.json').is_file():raise SystemExit('Provide a job with an existing CapCut package and complete blind pair.')
files=list((area/'So-sanh').glob('*/review.json'))
original={f:sha(f) for f in files};stamps={f:f.stat().st_mtime_ns for f in files}
src=next(f for f in files if json.loads(f.read_text()).get('type')=='capcut')
d=json.loads(src.read_text());asset=next(src.parent/(k+'.mp4') for k,t in d['variants'].items() if t['engine']=='capcut')
with tempfile.TemporaryDirectory(prefix='caduoi-pair-') as td:
    base=Path(td);os.environ['CADUOI_DATA']=str(base/'test');os.environ['CADUOI_MOVIES']=str(base/'movies')
    import main
    from core import LIB,DATA,Problem
    assert LIB==base/'movies' and DATA==base/'test' and LIB!=area.parent
    job=LIB/area.name;job.mkdir(parents=True);(job/'CapCut').mkdir()
    for k in ('sources.json','story.json','check.json','options.json','look.json','status.json','video.mp4','CapCut/dung.json'):
        if (area/k).exists():shutil.copyfile(area/k,job/k)
    ret=job/'CapCut/ban-doi-chieu.mp4'
    shutil.copyfile(asset,ret);os.utime(ret,(time.time()-4,time.time()-4))
    def call(a,**kw):
        with contextlib.redirect_stdout(io.StringIO()):return main.dispatch(dict(action=a,job=job.name,**kw))
    prog=call('comparisons')
    assert not prog['pairs'] and [x['job'] for x in prog['pending']]==[job.name]
    pair=call('compare',returned=True);pid=pair['id']
    assert not pair['voted'] and 'labels' not in pair and 'variants' not in pair
    assert pair['stats']['aligned'] and pair['stats']['audioMatches']>=3 and not call('comparisons')['pending']
    assert call('compare',returned=True)['id']==pid
    voted=call('vote',pair=pid,ratings=dict(open='tie',pace='A',text='B',picture='tie',ending='A'),choice='tie',note='Test cục bộ, phiếu tạm.')
    assert voted['voted'] and len(voted['labels'])==2
    report=call('comparisons')['totals']['capcut']
    assert report['count']==1 and report['ties']==1 and not report['wins'] and len(report['criteria'])==5
    try:call('vote',pair=pid,ratings={},choice='A')
    except Problem:pass
    else:raise AssertionError('Repeated vote accepted')
    clean=call('unvote',pair=pid)
    assert 'labels' not in clean and not clean['voted'] and not call('comparisons')['totals']['capcut']['count']
    assert len(call('comparisons')['pairs'])==1
assert all(sha(f)==original[f] and f.stat().st_mtime_ns==stamps[f] for f in files)
print('PASS · Tự nhận đúng tệp. Giấu tên. Âm thanh khớp. Không tạo cặp trùng. 5 mục. Chặn chấm hai lần. Hoàn tác. Bản thật nguyên vẹn.')

