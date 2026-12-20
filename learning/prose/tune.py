"""Supervised response-only LoRA. Reuse frozen prefill via local SSD, verify logits."""
from pathlib import Path
import argparse,random,time,sys,json,hashlib,os
import mlx.core as mx, mlx.nn as nn, mlx.optimizers as optim
from mlx.utils import tree_flatten,tree_map
from mlx_lm.models.qwen3_5 import create_attention_mask,create_ssm_mask
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'engine/coach'))
from voicewriter import init,attach,answer,prompt,MODEL
A=argparse.ArgumentParser()
A.add_argument('--experiment',default='pilot')
A.add_argument('--style',choices=('plain','talk'),default='plain')
A.add_argument('--layers',type=int,default=1)
A.add_argument('--epochs',type=int,default=6)
A.add_argument('--rate',type=float,default=.00013)
A.add_argument('--rank',type=int,default=16)
A.add_argument('--scale',type=float,default=8)
A.add_argument('--eval-only',action='store_true')
A.add_argument('--base-only',action='store_true')
A.add_argument('--proof',default='examples')
A.add_argument('--train',default='train')
args=A.parse_args()
if not all(k.replace('-','').replace('_','').isalnum() for k in (args.experiment,args.proof,args.train)):raise ValueError('Tên thử nghiệm')
O=D/args.experiment; O.mkdir(exist_ok=True)
def getsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def rows(n):
    lines=[x.strip().split('|') for x in (D/(n+'.txt')).read_text().splitlines() if x.strip()]
    assert all(len(parts)==7 and all(parts) for parts in lines)
    return lines
def mask(h):return (create_attention_mask(h,None),create_ssm_mask(h,None))
def through(h,layers):
    a,b=mask(h)
    for l in layers:h=l(h,mask=b if l.is_linear else a,cache=None)
    return h
def head(model,h):
    lm=model.language_model.model
    return lm.embed_tokens.as_linear(lm.norm(h))
def capture(model,tok,items,target):
    data=[];checked=[]
    storage=D/'.residuals.noindex'/str(args.layers)
    storage.mkdir(exist_ok=True,parents=True)
    for i,(post,*lines) in enumerate(items):
        user=tok.encode(prompt(post,mode=args.style),add_special_tokens=False)
        if args.style=='talk':
            lines=[lines[0]]+[k+' · '+t for k,t in zip(('Chi tiết','Nếu là mình','Góc nhìn','Câu hỏi'),lines[2:])]
        gold=tok.encode('\n'.join(lines)+'<|im_end|>',add_special_tokens=False)
        tokens=mx.array([user+gold[:-1]])
        key=hashlib.sha256((revision+str(tokens.shape)+str(user)+str(gold)).encode()).hexdigest()
        f=storage/(key+'.safetensors')
        if not f.exists():
            h=through(model.language_model.model.embed_tokens(tokens),model.layers[:-args.layers])
            mx.eval(h)
            tmp=f.with_suffix('.new.safetensors')
            mx.save_safetensors(str(tmp),{'hidden':h})
            tmp.replace(f)
        else:h=mx.load(str(f))['hidden']
        if i in (0,len(items)-1):
            norm=model.language_model.model
            ref=norm(tokens)
            replay=norm.norm(through(h,model.layers[-args.layers:]))
            cmp=mx.max(mx.abs(replay.astype(mx.float32)-ref.astype(mx.float32))).item()
            assert cmp<.1,cmp
            checked.append(cmp)
        data.append((f,len(user)-1,mx.array(gold)))
        if i%5==0:print('prefill',target,i,'tokens',tokens.shape[-1],'MiB',int(mx.get_peak_memory()/2**20),flush=True)
        mx.clear_cache()
    return data,checked
def loss(model,h,start,gold):
    response=through(h,model.layers[-args.layers:])[:,start:,:]
    scores=head(model,response)[0]
    return nn.losses.cross_entropy(scores,gold,reduction='mean').astype(mx.float32)
def test(model,samples):
    model.eval();acc=0;sz=0
    for f,offset,y in samples:
        err=loss(model,mx.load(str(f))['hidden'],offset,y)
        acc+=float(err.item())*y.size;sz+=y.size
    mx.clear_cache()
    return round(acc/sz,5)
def train():
    start=time.monotonic()
    entries=rows(args.train);valid=rows('valid')
    assert len(set(p[0].casefold() for p in entries+valid))==len(entries)+len(valid)
    mod,tok=init()
    cfg=dict(fine_tune_type='lora',format=args.style,num_layers=args.layers,lora_parameters=dict(rank=args.rank,scale=args.scale,dropout=0.,
        keys=['mlp.up_proj','mlp.gate_proj','mlp.down_proj','self_attn.q_proj','self_attn.k_proj','self_attn.v_proj','self_attn.o_proj','linear_attn.out_proj','linear_attn.in_proj_z']))
    trainset,check_train=capture(mod,tok,entries,args.train);vs,check_valid=capture(mod,tok,valid,'valid')
    base=test(mod,vs)
    print('before',base,flush=True)
    attach(mod,cfg)
    # The prefix has been materialised atomically on SSD. Keep indices of the
    # adapter tensors stable, free every frozen block that won't run again.
    import gc
    lm=mod.language_model.model
    for k in range(len(lm.layers)-args.layers):lm.layers[k]=nn.Identity()
    mx.synchronize();gc.collect();mx.clear_cache()
    print('retained MiB',round(mx.get_active_memory()/2**20),flush=True)
    assert abs(test(mod,vs)-base)<.03
    opt=optim.AdamW(learning_rate=args.rate,weight_decay=.01)
    evaluate=nn.value_and_grad(mod,loss)
    random.seed(143)
    save('adapter_config.json',cfg)
    tunable=sum(a.size for k,a in tree_flatten(mod.trainable_parameters()))
    print('number of trainable parameters',tunable,flush=True)
    best=(base,0);history=[]
    for epoch in range(1,args.epochs+1):
        random.shuffle(trainset)
        mod.train();acc=0.
        for j,(f,offset,y) in enumerate(trainset):
            h=mx.load(str(f))['hidden']
            l,g=evaluate(mod,h,offset,y)
            g,norm=optim.clip_grad_norm(g,1.)
            opt.update(mod,g)
            mx.eval(mod.trainable_parameters(),opt.state,l)
            acc+=l.item()
            if j%6==0:print('step',epoch,j,round(l.item(),4),round(norm.item(),4),'peak MiB',round(mx.get_peak_memory()/2**20),'elapsed',round(time.monotonic()-start,2),flush=True)
            if j%5==4:mx.clear_cache()
        score=test(mod,vs)
        history.append(dict(epoch=epoch,train=round(acc/len(entries),5),validation=score))
        if score<best[0]:
            best=(score,epoch)
            mx.save_safetensors(str(O/'adapters.safetensors'),dict(tree_flatten(mod.trainable_parameters())))
        save('curve.json',history)
        print('validation',score,best,flush=True)
        if epoch>=best[1]+3:break
    weights=O/'adapters.safetensors'
    report=dict(enabled=False,base='mlx-community/Qwen3.5-4B-4bit',task='Vietnamese short editorial response to a social post',modelRevision=revision,
        train=len(trainset),valid=len(vs),seed=143,parameters=tunable,learningRate=args.rate,bestEpoch=best[1],baseLoss=base,bestLoss=best[0],
        seconds=round(time.monotonic()-start,2),peakMiB=round(mx.get_peak_memory()/2**20),forwardErrors=check_train+check_valid,
        dataHash={n:getsha(D/(n+'.txt')) for n in (args.train,'valid')},sha256=getsha(weights) if weights.is_file() else None)
    save('result.json',report)
    print('RESULT',report,flush=True)
def evaluate():
    from mlx_lm import generate
    mod,tok=init()
    if not args.base_only:
        cfg=json.loads((O/'adapter_config.json').read_text())
        assert cfg.get('format','plain')==args.style
        attach(mod,cfg,O/'adapters.safetensors')
    result=[]
    for i,post in enumerate((D/(args.proof+'.txt')).read_text().splitlines()):
        if not post.strip():continue
        text=answer(mod,tok,post,mode=args.style)
        result.append(dict(post=post,text=text))
        print(i,'output',len(text.splitlines()),len(text.split()),text[:100].replace('\n',' · '),flush=True)
        save(args.proof+('-base' if args.base_only else '-tuned')+'.json',result)
        mx.clear_cache()
revision=json.loads((MODEL/'verified.json').read_text())['revision']
if __name__=='__main__':evaluate() if args.eval_only else train()
