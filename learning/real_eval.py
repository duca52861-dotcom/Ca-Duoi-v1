from pathlib import Path
import json,sys
path=Path(__file__).parent.resolve();sys.path.insert(0,str(path.parent/'engine/coach'))
from vision import *
truth={int(ix):lab for ix,lab,desc in [s.split('\t') for s in (path/'data/sintel-review.tsv').read_text().splitlines()]}
f=path/'data/sintel-observations.json';data=json.loads(f.read_text());obs=data['frames']
assert len(obs)==len(truth)
cases=[dict(id=v['id'],seen=v['seen'] or '(no description)') for v in obs]
report=dict(source='Sintel · 25 frames, labels chosen from the contact sheet before classification',sha256=data['sha256'])
for name,p in [('base',None),('lora',ROOT/'edits.safetensors')]:
    raw=classify(cases,p)
    for i,v in enumerate(raw):v.update(target=truth[v['id']],seconds=obs[i]['at'],usable=obs[i]['usable'])
    score=sum(v['target']==v['label'] for v in raw)
    print(name,score,len(raw),' '.join(f"{v['id']}:{v['target']}>{v['label']}" for v in raw if v['target']!=v['label']))
    report[name]=dict(correct=score,total=len(raw),items=raw)
(path/'experiment').mkdir(exist_ok=True)
(path/'experiment/sintel.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for i,z in enumerate(cases):print(i+1,raw[i]['target'],raw[i]['label'],obs[i]['usable'],z['seen'][:100])
