"""Word timing on the speech-only track. Transcript text is never replaced.
Use whisper.cpp small DTW as soft anchors. Ignore unreliable or missing matches.
"""
from __future__ import annotations
from core import *
import numpy as np
from resources import Budget,room
from difflib import SequenceMatcher
MODEL=R/'models/ggml-small-q5_1.bin'
def unpack(data):
    tokens=[]
    for segment in data.get('transcription',[]):
        current=None
        for t in segment.get('tokens',[]):
            point=t.get('t_dtw',-1)
            s=t.get('text','')
            if not s or point<0 or s.startswith('[_'):continue
            if s[0].isspace() or current is None:
                current={'word':'','times':[],'p':[]}
                tokens.append(current)
            current['word']+=s
            if any(c.isalnum() for c in s):
                current['times'].append(point*.01);current['p'].append(t.get('p',0))
    out=[]
    for t in tokens:
        if not t['times'] or not fold(t['word']):continue
        value=float(np.median(t['times']))
        if out and value<out[-1]['time']-.07:continue
        out.append({'key':fold(t['word']).replace(' ',''),'time':value,'p':round(float(np.mean(t['p'])),3)})
    return out
def associate(plan,recognized):
    # Never match across two sentences merely because a word repeats.
    anchors={};gaps=[]
    for ix,item in enumerate(plan):
        for part in item['phrases']:
            a,b=part['start_word'],part['end_word']
            picked=[w for w in recognized if part['in']-.035<=w['time']<=part['out']+.155]
            src=[fold(w[0]).replace(' ','') for w in item['words'][a:b]]
            match=SequenceMatcher(None,src,[r['key'] for r in picked],autojunk=False)
            for ii,jj,n in match.get_matching_blocks():
                for k in range(n):
                    pos=ii+k+a;r=picked[jj+k];w=item['words'][pos]
                    delta=r['time']-(w[1]+w[2])*.5
                    if abs(delta)>.72 or r['p']<.19 or (n<2 and (abs(delta)>.26 or r['p']<.72)):continue
                    if n>1:gaps.append(delta)
                    anchors[ix,pos]=r['time']
    # Timestamps are model attention peaks, not the leading speech edge.
    delay=float(np.clip(np.median(gaps),-.045,.165)) if len(gaps)>6 else .05
    return {k:v-delay for k,v in anchors.items()},delay
def revise(plan,recognized,x):
    anchors,delay=associate(plan,recognized)
    total=sum(len(s['words']) for s in plan)
    log=dict(method='Whisper small · DTW',total=total,matched=len(anchors),offsetMs=round(1000*delay),adjusted=0,confidence='limited',changes=[])
    if len(anchors)<max(4,.48*total):return log
    log['confidence']='partial' if len(anchors)<total*.80 else 'high'
    volume=np.sqrt(np.mean(np.square(x[:len(x)//480*480].reshape(-1,480)),axis=1))
    if len(volume)<30:return log
    env=np.convolve(volume,[.10,.23,.34,.23,.10],mode='same')
    normal=max(.016,float(np.percentile(env,68)))
    for ix,row in enumerate(plan):
        words=row['words']
        for ph in row['phrases']:
            start,end=ph['start_word'],ph['end_word']
            if end-start<2:continue
            previous=words[start][1];finish=words[end-1][2];new=[]
            for k in range(start+1,end):
                before=words[k][1];lo=anchors.get((ix,k-1));hi=anchors.get((ix,k))
                goal=before
                if lo is not None and hi is not None and .038<hi-lo<.81:
                    center=(lo+hi)*.5
                    movement=min(.30,(ph['out']-ph['in'])*.11)
                    if abs(center-before)<movement+.16:
                        target=np.clip(.83*center+.17*before,before-movement,before+movement)
                        radius=min(.103,max(.055,(hi-lo)*.33))
                        ran=np.arange(max(0,math.ceil(100*(target-radius))),min(len(env),math.floor(100*(target+radius))+1))
                        if len(ran):
                            score=np.minimum(1.6,env[ran]/normal)+.53*((ran*.01-target)/radius)**2
                            goal=float(ran[int(np.argmin(score))])*.01
                # Require a positive and perceptible interval on both sides.
                goal=round(max(previous+.040,min(goal,finish-.040*(end-k),words[k][2]-.040)),4)
                new.append(goal);previous=goal
            if not new or not all(a<b for a,b in zip([words[start][1],*new],[*new,finish])):continue
            for k,point in enumerate(new,start+1):
                old=words[k][1]
                if abs(old-point)>.015:
                    log['changes'].append(dict(beat=row.get('id',ix),index=k,deltaMs=round(1000*(point-old))))
                words[k-1][2]=point;words[k][1]=point
    log['adjusted']=len(log['changes'])
    return log
def align(job,plan):
    track=job/'.speech-only.wav'
    try:
        if not track.is_file() or not MODEL.is_file() or not shutil.which('whisper-cli') or not room('speech'):return {}
        import shorts,copy
        step(74,'Nghe lại giọng đọc để căn phụ đề · Whisper trên Mac')
        with tempfile.TemporaryDirectory(prefix='.listen-',dir=job) as folder:
            stem=Path(folder)/'track';clip=stem.with_suffix('.wav')
            command(['ffmpeg','-nostdin','-v','error','-i',track,'-ar','16000','-ac','1',clip],timeout=20)
            args=['whisper-cli','-m',MODEL,'-f',clip,'-l','vi','-t','3','-nfa','-dtw','small','-ojf','-of',stem,'-np']
            with (job/'whisper-timing.log').open('wb') as logs:
                p=sp.Popen(list(map(str,args)),stdout=sp.DEVNULL,stderr=logs,stdin=sp.DEVNULL,pass_fds=inherited_lock())
                with Budget(job,p,'Whisper DTW',114):
                    if p.wait(timeout=116):raise ValueError('Không đọc được mốc từ.')
            doc=json.loads(stem.with_suffix('.json').read_text(errors='replace'))
            candidate=copy.deepcopy(plan)
            r=revise(candidate,unpack(doc),shorts.wavread(track))
            if r['adjusted']:
                write(job/'timeline.json',candidate);plan[:]=candidate
            write(job/'speech-alignment.json',r)
            return r
    except (ValueError,IndexError,KeyError,TypeError,Problem,sp.TimeoutExpired,OSError) as exc:
        write(job/'speech-alignment.json',dict(method='energy',reason=plain(exc,160)))
        return {}
    finally:track.unlink(missing_ok=True)
