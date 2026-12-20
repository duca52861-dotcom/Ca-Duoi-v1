"""Evaluate frozen camera adapters on additional labeled videos. No training.

Only per-sample labels and metrics leave the evaluation directory: do not write
source images, paths, transcripts, or descriptions into the output report.
"""
from field_train import *
import re
def run(src,out):
    groups={};known=set();names=[];meta={}
    for p in CASES.glob('*.json'):
        d=json.loads(p.read_text())
        known.update(u.get('sha256','') for u in d.get('source',[]))
        if d.get('sha256'):known.add(d['sha256'])
    obs=json.loads(src.read_text())
    for r in obs:
        k=r['label'];t=r['target'];s=r['descriptions']
        assert re.fullmatch('[a-z]{1,18}',k) and k not in groups and 1<=len(t)==len(s)<=120
        assert all(a in LABELS for a in t) and all(type(x)==str and 1<=len(x)<=800 for x in s)
        assert re.fullmatch(r'[a-f0-9]{64}',r['source']) and r['source'] not in known
        known.add(r['source']);groups[k]=list(zip(t,s));names.append(k)
        meta[k]=dict(portrait=bool(r.get('portrait')),labels=t,classes={q:t.count(q) for q in LABELS},alwaysWide=t.count('W'),alwaysDetail=t.count('C'))
    shipped=BASE.parent/'engine/coach/edits.safetensors'
    info=json.loads((BASE.parent/'engine/coach/result.json').read_text())
    assert sha(shipped)==info['adapterHash']
    w,blocks,base,checks=freeze(groups)
    first=evaluate(blocks,w,FIRST);candidate=evaluate(blocks,w,shipped)
    reports={'base':base,'first':first,'field2':candidate}
    for k,v in reports.items():print(k,counts(v),aggregate(v,names),flush=True)
    report=dict(experiment='extra-video-test',sourceSeparation='no source digest in the previous train, validation or test splits',
        labelsBy='Codex, assigned on numbered images before reading test predictions',
        scores={k:aggregate(z,names) for k,z in reports.items()},allWide=sum(v['alwaysWide'] for v in meta.values()),
        allDetail=sum(v['alwaysDetail'] for v in meta.values()),metrics=reports,targets=meta,adapterHash=sha(shipped),firstHash=sha(FIRST),forward=checks,
        labelOrder=LABELS,peakMiB=round(mx.get_peak_memory()/1048576))
    if out.is_symlink():raise ValueError('Output may not be a symlink')
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
