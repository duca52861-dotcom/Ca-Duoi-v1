"""Local QLoRA experiment. Select on validation, evaluate once on separate test."""
from pathlib import Path
import sys,json,random,time,hashlib
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'engine/coach'))
from archived_vision import *
import mlx.optimizers as optim
OUT=BASE/'experiment'; OUT.mkdir(exist_ok=True)
def save(name,body):
    (OUT/name).write_text(json.dumps(body,ensure_ascii=False,indent=2)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def data(k):
    return [s.split('\t',1) for s in (BASE/'data'/(k+'.tsv')).read_text().splitlines() if s]
def stats(model,rows,split,examples=None):
    z,y=split;pred=predict(model,rows,z);answers=pred.argmax(axis=-1).tolist();truth=y.tolist()
    loss=nn.losses.cross_entropy(pred,y,reduction='mean').item()
    matrix=[[sum(t==i and p==j for t,p in zip(truth,answers)) for j in range(3)] for i in range(3)]
    return dict(count=len(truth),correct=sum(a==b for a,b in zip(answers,truth)),loss=round(loss,5),matrix=matrix,discardedUsable=matrix[0][2]+matrix[1][2],predictions=''.join(LABELS[i] for i in answers))
def capture(mod,tok,rows,sel,k,cases):
    hidden=[];verified=[]
    for j,(answer,desc) in enumerate(cases):
        z,tokens=blocks(mod,tok,desc);mx.eval(z)
        if j in (0,len(cases)-1):
            full=mod(tokens)[0,-1,sel].astype(mx.float32);shortcut=predict(mod,rows,z)[0]
            diff=mx.max(mx.abs(full-shortcut)).item();verified.append(round(diff,5))
            assert full.argmax().item()==shortcut.argmax().item() or diff<.15,(full,shortcut)
        hidden.append(z)
        if j%20==0:print(k,j,len(cases),round(mx.get_peak_memory()/2**20),flush=True)
    return (mx.concatenate(hidden),mx.array([LABELS.index(a) for a,b in cases])),verified
def train():
    started=time.monotonic();random.seed(1987)
    parts=['train','valid','test'];cases={k:data(k) for k in parts}
    assert len(set(s.lower() for v in cases.values() for _,s in v))==sum(map(len,cases.values()))
    mod,tok,sel,rows=init();print('model loaded',flush=True)
    splits={};checks={};baseline={}
    for k in parts[:2]:
        splits[k],checks[k]=capture(mod,tok,rows,sel,k,cases[k])
        baseline[k]=stats(mod,rows,splits[k]);print('base',k,baseline[k])
    apply(mod,None)
    print('trainable',[(k,v.shape) for k,v in tree_flatten(mod.trainable_parameters())])
    opt=optim.AdamW(learning_rate=.00018,weight_decay=.015)
    def loss(m,z,y):
        return nn.losses.cross_entropy(predict(m,rows,z),y,reduction='mean')
    step=nn.value_and_grad(mod,loss);x,y=splits['train'];best=None;curve=[]
    for epoch in range(1,81):
        classes=[[j for j,c in enumerate(cases['train']) if c[0]==code] for code in LABELS]
        for group in classes:random.shuffle(group)
        order=[item for group in zip(*classes) for item in group];mod.train()
        for j in range(0,len(order),36):
            ix=mx.array(order[j:j+36]);v,g=step(mod,x[ix],y[ix])
            opt.update(mod,g);mx.eval(mod.trainable_parameters(),opt.state,v)
        mod.eval();ev=stats(mod,rows,splits['valid']);tr=stats(mod,rows,splits['train'])
        score=(ev['correct']-ev['discardedUsable'], -ev['loss'])
        print('epoch',epoch,tr['correct'],ev['correct'],ev['loss'])
        curve.append(dict(epoch=epoch,trained=tr,validation=ev))
        if not best or score>best[0]:
            best=(score,epoch);mx.save_safetensors(str(OUT/'edits.safetensors'),dict(tree_flatten(mod.trainable_parameters())))
    save('curve.json',curve)
    if best[0][0]<13:
        print("STOP on validation",best);return
    # Never use the held-out set for fitting, prompt selection or early stopping.
    del mod;mx.clear_cache();mod,tok,sel,rows=init()
    splits['test'],checks['test']=capture(mod,tok,rows,sel,'test',cases['test'])
    baseline['test']=stats(mod,rows,splits['test'])
    apply(mod,OUT/'edits.safetensors');after={k:stats(mod,rows,splits[k]) for k in parts}
    a,b=baseline['test'],after['test']
    better=b['correct']>a['correct'] and b['discardedUsable']<=a['discardedUsable'] and b['correct']>=.78*b['count']
    report=dict(base=json.loads((DEFAULT_MODEL/'verified.json').read_text())['repo'],modelRevision=json.loads((DEFAULT_MODEL/'verified.json').read_text())['revision'],task='shot framing from descriptions',data='Original scenarios drafted for this experiment. Labels are editorial choices, not viewer votes.',labels=LABELS,config=CFG,epochs=80,bestEpoch=best[1],dataHash={k:sha(BASE/'data'/(k+'.tsv')) for k in parts},before=baseline,after=after,fullForwardMaxError=checks,peakMiB=round(mx.get_peak_memory()/2**20,2),seconds=round(time.monotonic()-started,2),adapterHash=sha(OUT/'edits.safetensors'),passed=better)
    save('result.json',report)
    print('FINAL',a,b,better,'peak',report['peakMiB'],'time',report['seconds'])
if __name__=='__main__':train()
