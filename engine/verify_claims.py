"""Optional CPU-only triage of Vietnamese sentences, after the storyteller exits.

Use local sentence pairs, never whole articles or cross-language NLI scores.
A missing match is a request for review, never evidence that a statement is false.
"""
from __future__ import annotations
from core import *
FOLDER=DATA/'Models.noindex/mDeBERTa-NLI'
REV='8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c'
PYTHON=R/'models/vietnamese/runtime/bin/python'
FILES={'tokenizer.json':(16331396,'3aca3ce69a0a35aeb144a52c4f1d41c4246b8785f8f398315cc8fb6b24057810'),
    'model_quantized.onnx':(338679133,'27c39e884c14b03cf46cfc5485971b6db70ff330220d93dfe729c63fde43af0e')}
def ready(check=False):
    try:
        if not PYTHON.is_file() or read(FOLDER/'verified.json',{}).get('revision')!=REV:return False
        return all(not (FOLDER/k).is_symlink() and (FOLDER/k).stat().st_size==n and (not check or file_sha(FOLDER/k)==sha) for k,(n,sha) in FILES.items())
    except OSError:return False
def sentences(text):
    xs=re.split(r'(?<=[.!?])\s+',text)
    return [x for x in xs if len(x.split())>=4 and not x.rstrip().endswith('?') and not re.search(
        r'^(?:bây giờ,? )?(?:đố bạn|quan sát|nhìn|thử|hãy|để ý|nếu|mình (?:sẽ|nghĩ|thích)|theo mình|giả sử|tưởng tượng|bạn (có|thử|nhìn)|khoan|nhớ|lần tới|với mình)\b',x,re.I)]
def matching_phrase(terms,ref):
    # A quoted concrete phrase can survive a change of subject or a pronoun.
    s=plain(terms,550).casefold()
    if re.search(r'\b(?:không|mọi|duy nhất|toàn bộ|đều|buộc|phải|giúp|chỉ|nhờ|bởi|do|luôn)\b',s):return False
    words=re.findall(r'\w+',s);source=' '.join(re.findall(r'\w+',ref.casefold()))
    return any(' '.join(words[j:j+4]) in source for j in range(max(0,len(words)-3)))
def dispatch(refs,claims):
    if not ready(True):return []
    import onnxruntime as ort,numpy as np
    from tokenizers import Tokenizer
    tok=Tokenizer.from_file(str(FOLDER/'tokenizer.json'))
    options=ort.SessionOptions()
    options.intra_op_num_threads=2;options.inter_op_num_threads=1
    options.enable_cpu_mem_arena=False;options.enable_mem_pattern=False
    sess=ort.InferenceSession(str(FOLDER/'model_quantized.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
    if {v.name for v in sess.get_inputs()}!={'input_ids','attention_mask'}:return []
    results=[]
    for row in claims[:40]:
        label=row['claim']
        scores=[]
        for i,fact in enumerate(refs[:10]):
            e=tok.encode(fact,label)
            if len(e.ids)>300:continue
            v=sess.run(None,{'input_ids':np.array([e.ids],np.int64),'attention_mask':np.array([e.attention_mask],np.int64)})[0][0]
            z=np.exp(v-v.max());prob=z/z.sum()
            scores.append((round(float(prob[0]),4),i,round(float(prob[2]),4)))
        if scores:
            confidence,ix,disagree=max(scores)
            quote=matching_phrase(label,refs[ix])
            results.append(dict(**row,match=ix,support=confidence,contradiction=disagree,phrase=quote,review=confidence<.12 and not quote))
    return results
def annotate(job,b,script):
    # The model's notes are a reading aid. The upstream reference is always retained separately.
    if not ready() or script.get('decision') in ('discussion','editorial'):return {}
    known=script.get('evidence')=='fieldnotes' and b.get('method') in ('film','comic')
    if not known and b['method'] not in ('commons','ocean','opinion','headline'):return {}
    facts=read(job/'reading.json',{}).get('notes',[])
    if b['method'] in ('opinion','headline'):facts=[plain(b.get('context'),610)]
    language='Ghi chú tiếng Việt do AI rút từ nguồn'
    if read(job/'reading.json',{}).get('origin')=='editorial-notes':language='Phiếu tư liệu tiếng Việt đã đối chiếu nguồn'
    if b['method'] in ('opinion','headline'):language='Nội dung đầu vào'
    if known:
        from fieldnotes import edition
        book=edition(b)
        if not book:return {}
        notes=[row[1] for row in book[1]]
        step_n=max(1,math.ceil(len(notes)/10))
        facts=[' '.join(notes[j:j+step_n]) for j in range(0,len(notes),step_n)]
        language='Ghi chú đối chiếu theo bản phim hoặc truyện đã nhận diện'
    for r in b.get('references',[]):
        if r.get('language')=='vi':
            language='Phiếu tư liệu do biên tập viên tổng hợp' if r.get('type')=='editorial-notes' or read(job/'reading.json',{}).get('origin')=='editorial-notes' else 'Tư liệu tiếng Việt và ghi chú của AI'
            facts+=r.get('facts',[])[:6]
    refs=list(dict.fromkeys(plain(x,460) for x in facts if x and re.search('[à-ỹÀ-ỸđĐ]',x)))[:10]
    claims=[dict(id=c['id'],claim=plain(t,265)) for c in script['beats'] if not c.get('quoted') for t in sentences(c['text'])]
    if not refs or not claims:return {}
    try:
        from resources import Budget,room
        if not room('speech'):return {}
        step(66,'Rà từng câu với tư liệu tiếng Việt · mDeBERTa trên Mac')
        with (job/'crosscheck.log').open('wb') as log:
            p=sp.Popen([str(PYTHON),'-s','-B',str(HERE/'verify_claims.py')],stdin=sp.PIPE,stdout=sp.PIPE,stderr=log,pass_fds=inherited_lock())
            with Budget(job,p,'mDeBERTa NLI',95):
                out,_=p.communicate(json.dumps({'refs':refs,'claims':claims}).encode(),timeout=98)
            if p.returncode:return {}
        ratings=json.loads(out)
        result=dict(model='mDeBERTa · XNLI',revision=REV,scope=language,reference=refs,items=ratings,
                    flagged=sorted(set(r['id'] for r in ratings if r.get('review'))),advisory=True)
        write(job/'crosscheck.json',result)
        return result
    except (OSError,Problem,KeyError,ValueError,sp.TimeoutExpired):return {}
if __name__=='__main__':
    payload=json.load(sys.stdin)
    print(json.dumps(dispatch(payload['refs'],payload['claims']),ensure_ascii=False))
