"""Publish a previously tested, versioned adapter into the source tree. Rebuild app next."""
from pathlib import Path
import json,hashlib
base=Path(__file__).parent.resolve()
coach=base.parent/'engine/coach'
file=base/'field/candidate.safetensors'
read=lambda f:json.loads((base/f).read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def publish():
    first=read('experiment/result.json');fit=read('field/fit.json');score=read('field/evaluation.json')
    if not (score['candidatePass'] and sha(file)==fit['adapterHash']==score['adapterHash'] and
        first['adapterHash']==fit['firstHash']==score['firstHash']==sha(base/'experiment/edits.safetensors')):
        raise RuntimeError('Check the frozen weights and acceptance test before publishing.')
    for k,h in {**fit['dataHash'],**score['dataHash']}.items():
        if sha(base/'data/observed'/(k+'.json'))!=h:raise RuntimeError('Changed dataset '+k)
    metrics={k:first[k] for k in ('base','modelRevision','task','labels','config','dataHash')}
    metrics.update(version='field-2',data='Original scenarios and descriptions from five sources. Editorial labels, no votes.',
        examples=fit['examples'],epochs=fit['epochs'],bestEpoch=fit['bestEpoch'],peakMiB=fit['peakMiB'],seconds=fit['elapsed'],
        before={'test':score['base']['synthetic-test']},after={'test':score['candidate']['synthetic-test']},
        split=fit['split'],holdout=score['holdout'],adapterHash=fit['adapterHash'],passed=True)
    for name,buf in [('edits.safetensors',file.read_bytes()),('result.json',(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n').encode())]:
        tmp=coach/(name+'.new');tmp.write_bytes(buf);tmp.replace(coach/name)
    print('Published to engine/coach',fit['adapterHash'])
if __name__=='__main__':publish()
