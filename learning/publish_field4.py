"""Package the verified 4B release with both evaluation records."""
from pathlib import Path
import hashlib,json
base=Path(__file__).resolve().parent
coach=base.parent/'engine/coach'
def read(f):return json.loads((base/f).read_text())
def sha(f):return hashlib.sha256((base/f).read_bytes()).hexdigest()
def publish():
    asset='field4plus/candidate.safetensors'
    fit=read('field4plus/fit.json');score=read('field4plus/evaluation.json');extra=read('field4plus/transfer.json')
    first=read('field4/evaluation.json');e1=read('field4/transfer.json')
    assert score['candidatePass'] and score['adapterHash']==fit['adapterHash']==extra['adapterHash']==sha(asset)
    assert score['modelRevision']==fit['modelRevision']==extra['modelRevision']
    assert first['adapterHash']==e1['adapterHash']==sha('field4/candidate.safetensors')
    assert first['base']==score['base'] and e1['targets']==extra['targets'] and e1['metrics']['base']==extra['metrics']['base']
    for k,h in {**fit['dataHash'],**score['dataHash']}.items():
        if sha('data/observed/'+k+'.json')!=h:raise RuntimeError('Changed observations '+k)
    for k,h in fit['scenarioHashes'].items():assert sha('data/'+k+'.tsv')==h
    m=dict(base='mlx-community/Qwen3.5-4B-4bit',version='field4plus',labels='CWX',task='shot framing from descriptions',
        data='Editorial labels on descriptions and original scenarios. No votes, no target footage.',
        dataHash={**fit['scenarioHashes'],'test':sha('data/test.tsv')},
        before={'test':score['base']['synthetic-test']},after={'test':score['candidate']['synthetic-test']},
        holdout={**score['holdout'],'first':first['holdout']['candidate']},passed=True,seconds=fit['elapsed'],
        **{k:fit[k] for k in ('split','adapterHash','modelRevision','epochs','bestEpoch','rank','peakMiB','examples')})
    stats={'base':extra['scores']['base']['correct'],'first':e1['scores']['field4']['correct'],'current':extra['scores']['field4']['correct']}
    brief=dict(scores=stats,count=extra['scores']['base']['count'],allWide=extra['allWide'],bySource=[])
    for k,n in [('meal','Tô cơm'),('fish','Bắt cá'),('noodle','Mì kéo tay'),('taco','Bánh trứng'),('shark','Cá mập'),('dream','Elephants Dream')]:
        a=extra['metrics']['base'][k];b=e1['metrics']['field4'][k];c=extra['metrics']['field4'][k]
        brief['bySource'].append(dict(name=n,n=a['count'],scores=[x['correct'] for x in (a,b,c)]))
    assert all(sum(x['scores'][i] for x in brief['bySource'])==s for i,s in enumerate(stats.values()))
    for f,buf in [('edits.safetensors',(base/asset).read_bytes()),('result.json',m),('transfer.json',brief)]:
        tmp=coach/(f+'.new');tmp.write_bytes(buf if isinstance(buf,bytes) else (json.dumps(buf,indent=2,ensure_ascii=False)+'\n').encode());tmp.replace(coach/f)
    print('Published',m['base'],m['version'],m['adapterHash'],stats)
if __name__=='__main__':publish()
