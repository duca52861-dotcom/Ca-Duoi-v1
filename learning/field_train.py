"""Second framing experiment. Group real examples by work, not random frames.
No protected frames are distributed. Only descriptions and editorial choices.
The independent test command reads the new sources only after weights are fixed.
"""
from pathlib import Path
import sys,json,random,time,hashlib,math
from train import init,apply,stats,capture,sha,data,LABELS,CFG,BASE,mx,optim,tree_flatten,nn,predict,DEFAULT_MODEL
OUT=BASE/'field';OUT.mkdir(exist_ok=True)
CASES=BASE/'data/observed'
TRAIN=['spring','more','sushi','octo','glass']
VALID=['sintel','koi','llama']
RESERVE=['gallery','bunny','steel','berry']
FIRST=BASE/'experiment/edits.safetensors'
def save(name,body):
    (OUT/name).write_text(json.dumps(body,ensure_ascii=False,indent=2)+'\n')
def rows(k):
    doc=json.loads((CASES/(k+'.json')).read_text())
    assert doc['label']==k
    return [(r['target'],r.get('seen') or '(no description)') for r in doc['frames']]
def factors(stat):
    m=stat['matrix'];recalls=[v[j]/sum(v) for j,v in enumerate(m) if sum(v)]
    return sum(recalls)/len(recalls)
def score(results,names):
    # Equal weight to each source. Erring on the side of wide is safer than discarding.
    weighted=0
    for k in names:
        s=results[k]
        weighted+=(factors(s)*.54+.46*s['correct']/s['count']-s['discardedUsable']/s['count'])
    return weighted/len(names)
def freeze(groups):
    model,tok,sel,w=init();blocks={};refs={};checks={}
    for k,items in groups.items():
        blocks[k],checks[k]=capture(model,tok,w,sel,k,items)
        refs[k]=stats(model,w,blocks[k])
    del model;mx.clear_cache()
    return w,blocks,refs,checks
def evaluate(blocks,w,adapter):
    model,_,_,_=init();apply(model,adapter)
    ev={k:stats(model,w,v) for k,v in blocks.items()}
    del model;mx.clear_cache()
    return ev
def counts(by):
    return {k:[v['correct'],v['count']] for k,v in by.items()}
def aggregate(group,names):
    return dict(correct=sum(group[k]['correct'] for k in names),count=sum(group[k]['count'] for k in names),
                discards=sum(group[k]['discardedUsable'] for k in names),sourceScore=round(score(group,names),5))
def fit():
    start=time.monotonic();random.seed(905)
    seen=set();training=[]
    groups={'synthetic-train':data('train'),'synthetic-valid':data('valid')}
    groups.update({k:rows(k) for k in TRAIN+VALID})
    for k in ['synthetic-train']+TRAIN:
        for label,s in groups[k]:
            if s in seen or s.lower().strip(' .') in ('skip','(no description)','no description'): continue
            if not s or len(s)<16:continue
            if any(s==x for g in VALID for _,x in groups[g]):continue
            seen.add(s);training.append((label,s))
    groups['combined']=training
    tg={k:ss for k,ss in groups.items() if k!='synthetic-train' and k not in TRAIN}
    w,blocks,base,checks=freeze(tg)
    old=evaluate(blocks,w,FIRST)
    model,_,_,_=init();apply(model,None)
    train=blocks.pop('combined')
    opt=optim.AdamW(learning_rate=.00016,weight_decay=.015)
    def loss(m,z,y):return nn.losses.cross_entropy(predict(m,w,z),y,reduction='mean')
    update=nn.value_and_grad(model,loss);x,y=train
    classes=[[i for i,c in enumerate(training) if c[0]==code] for code in LABELS]
    size=max(map(len,classes));curve=[];best=None
    for epoch in range(1,66):
        order=[]
        for c in classes:
            pick=c+random.choices(c,k=size-len(c));random.shuffle(pick);order.append(pick)
        model.train();seq=[item for triple in zip(*order) for item in triple]
        for j in range(0,len(seq),36):
            ix=mx.array(seq[j:j+36]);v,g=update(model,x[ix],y[ix])
            opt.update(model,g);mx.eval(model.trainable_parameters(),opt.state,v)
        model.eval()
        val={k:stats(model,w,v) for k,v in blocks.items()}
        metric=score(val,VALID)*.78+score(val,['synthetic-valid'])*.22
        key=(metric,-sum(st['loss'] for st in val.values()))
        curve.append(dict(epoch=epoch,score=round(metric,5),details=counts(val)))
        if not best or key>best[0]:
            best=(key,epoch,val);mx.save_safetensors(str(OUT/'candidate.safetensors'),dict(tree_flatten(model.trainable_parameters())))
        if epoch%10==0:print(epoch,counts(val),round(metric,4))
    save('curve.json',curve);chosen=best[2]
    report=dict(split=dict(train=TRAIN,validation=VALID,holdout=RESERVE),validation=counts(chosen),original=counts(base),first=counts(old),
        baseValidation=aggregate(base,VALID),firstValidation=aggregate(old,VALID),candidateValidation=aggregate(chosen,VALID),
        seed=905,examples=len(training),distribution=list(map(len,classes)),bestEpoch=best[1],epochs=65,rank=CFG['rank'],
        adapterHash=sha(OUT/'candidate.safetensors'),firstHash=sha(FIRST),dataHash={k:sha(CASES/(k+'.json')) for k in TRAIN+VALID},
        elapsed=round(time.monotonic()-start,2),peakMiB=round(mx.get_peak_memory()/1048576),forward=checks,installed=False)
    save('fit.json',report);print('VALIDATION',report['examples'],report['bestEpoch'],report['baseValidation'],report['firstValidation'],report['candidateValidation'])
def test():
    fit=json.loads((OUT/'fit.json').read_text())
    assert fit['adapterHash']==sha(OUT/'candidate.safetensors') and fit['firstHash']==sha(FIRST) and fit['split']['holdout']==RESERVE
    assert len(set(RESERVE+TRAIN+VALID))==len(RESERVE+TRAIN+VALID)
    used=set()
    for k in TRAIN+VALID:
        doc=json.loads((CASES/(k+'.json')).read_text())
        used.update(x['sha256'] for x in doc.get('source',[]))
        if doc.get('sha256'):used.add(doc['sha256'])
    for k in RESERVE:
        doc=json.loads((CASES/(k+'.json')).read_text())
        assert doc['source'] and all(x['sha256'] not in used for x in doc['source'])
    group={k:rows(k) for k in RESERVE}
    group['synthetic-test']=data('test')
    w,blocks,base,checks=freeze(group);first=evaluate(blocks,w,FIRST);candidate=evaluate(blocks,w,OUT/'candidate.safetensors')
    hold={name:aggregate(z,RESERVE) for name,z in [('base',base),('first',first),('candidate',candidate)]}
    for name,stat in hold.items():print('HOLDOUT',name,stat)
    orig,pro=hold['first'],hold['candidate']
    passed=bool(pro['correct']>orig['correct'] and pro['sourceScore']>orig['sourceScore'] and pro['discards']<=orig['discards'] and candidate['synthetic-test']['correct']>=first['synthetic-test']['correct']-2)
    d=dict(holdout=hold,base=base,first=first,candidate=candidate,forward=checks,candidatePass=passed,adapterHash=fit['adapterHash'],firstHash=fit['firstHash'],dataHash={k:sha(CASES/(k+'.json')) for k in RESERVE})
    save('evaluation.json',d);print('CANDIDATE ACCEPTABLE',passed,counts(candidate))
if __name__=='__main__':
    if sys.argv[1:] not in (['fit'],['test']):raise SystemExit('fit | test')
    if sys.argv[1]=='fit':fit()
    else:test()
