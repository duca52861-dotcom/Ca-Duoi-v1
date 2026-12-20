"""Trim isolated noise outside a spoken phrase. Original WAV files remain unchanged.
Silero VAD (MIT). See licenses/Silero-VAD.txt. No download, no in-phrase cuts.
"""
from pathlib import Path
import hashlib,functools
import numpy as np
MODEL=Path(__file__).parent/'coach/silero_vad.onnx'
SHA='f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31'
@functools.lru_cache(maxsize=1)
def session():
    if not MODEL.exists() or hashlib.sha256(MODEL.read_bytes()).hexdigest()!=SHA:return None
    import onnxruntime as ort
    s=ort.SessionOptions()
    s.intra_op_num_threads=1;s.inter_op_num_threads=1;s.enable_cpu_mem_arena=False
    return ort.InferenceSession(str(MODEL),sess_options=s,providers=['CPUExecutionProvider'])
def probabilities(w):
    # Downsample only the detection path. The master stays at 48 kHz.
    x=w[:len(w)//3*3].reshape(-1,3).mean(axis=1,dtype=np.float32)
    frames=np.pad(x,(64,(-len(x))%512));sr=np.array(16000,dtype=np.int64)
    ss=session()
    if ss is None:return np.array([])
    state=np.zeros((2,1,128),dtype='float32');values=[]
    for j in range(0,len(frames)-64,512):
        prob,state=ss.run(None,dict(input=frames[None,j:j+576],state=state,sr=sr))
        values.append(float(prob[0,0]))
    return np.asarray(values)
def edges(x,left,right):
    """Limit the old energy gate only with clear evidence of a quiet lead/tail.
    Pad both edges for unvoiced consonants. Never cut a gap within the voice.
    """
    if len(x)<48000*.55:return left,right
    try:
        p=probabilities(x)
    except (OSError,ValueError,ImportError,RuntimeError):return left,right
    frame=1536
    voiced=np.where(p>.28)[0]
    if len(voiced)<7 or p.max()<.82:return left,right
    begin=int(voiced[0])*frame;end=int(voiced[-1]+1)*frame
    volume=np.sqrt(np.mean(np.pad(x,(0,(-len(x))%frame)).reshape(-1,frame)**2,axis=1))
    if not np.isfinite(volume).all():return left,right
    level=max(.006,np.percentile(volume[voiced],80)*.11)
    pronounced=np.flatnonzero(volume>level)
    if len(pronounced):
        begin=min(begin,int(pronounced[0])*frame)
        end=max(end,(int(pronounced[-1])+1)*frame)
    l=max(left,begin-round(48000*.118));r=min(right,end+round(48000*.129))
    if r-l<max(48000*.30,(right-left)*.54):return left,right
    return (l if l-left>48000*.068 else left,r if right-r>48000*.068 else right)
