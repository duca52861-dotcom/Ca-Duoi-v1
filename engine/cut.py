"""A frame-accurate local edit. No external video project or online renderer."""
from __future__ import annotations
from core import *
sys.path.insert(0,str(HERE/'src'))
import numpy as np, cv2 as cv
from PIL import Image
from inspect_media import open_image
import shorts
from typography import Type,write_srt,smooth
from contextlib import redirect_stdout,contextmanager
cv.setNumThreads(2)
FPS,W,H=30,1080,1920

def group_key(b):
    return b["method"] if b["topic"]["kind"] in ("search","local") else b["topic"]["kind"]
def resolve_style(bundle,o):
    if o['style']!='auto':return o['style']
    from rhythm import chosen
    ref=chosen(o)
    if ref and ref.get('layout')=='video' and bundle.get('kind')!='comic':return ref['style']
    from comparison import taste
    preferred=taste(group_key(bundle))
    if preferred:return preferred
    if bundle['kind']=='comic':return 'comic'
    if bundle['method']=='film':return 'cinema'
    if bundle['topic'].get('kind')=='wild' or bundle['method']=='ocean':return 'yellow'
    return 'clean'
def voice(job,script,o,thread=False):
    plan=[{**v} for v in script['beats']]
    if not plan or sum(len(v['text']) for v in plan)>6100:raise Problem('Kịch bản vượt độ dài cho một video ngắn. Bỏ bớt câu rồi xuất lại.')
    step(67,'Đọc lời bằng giọng '+o['voice']+' · VieNeu')
    require_memory()
    shorts.say_all(plan,job,o['voice'])
    step(73,'Khớp câu, phụ đề và thời lượng từng cảnh')
    rate=o['speed']
    frames=shorts.assemble(plan,job,rate,music=o['music'],compact=not thread)
    # Preserve the selected narration pace. Short speech is rewritten or held for review.
    if frames>179*FPS:
        if rate<1.29:
            rate=1.30;frames=shorts.assemble(plan,job,rate,music=o['music'],compact=not thread)
        if frames>179*FPS:raise Problem('Lời đọc dài quá 179 giây. Rút ngắn nội dung hoặc giảm số bình luận rồi xuất lại.')
    from spoken_marks import align
    spoken=align(job,plan)
    write(job/'voice-info.json',dict(aligner='Whisper small · DTW' if spoken.get('adjusted') else 'energy',voice=o['voice'],speed=rate,seconds=round(frames/FPS,3),frames=frames,engine='VieNeu-TTS v3 Turbo · local ONNX'))
    return plan
def edit_list(job,script,plan,bundle,options,locked=None):
    by_id={x['id']:x for x in read(job/'shots.json',[])}
    cuts=[]
    for i,b in enumerate(plan):
        shot=by_id.get(b['id'])
        if shot is None:raise Problem('Câu kể trỏ đến cảnh không có trong nguồn.')
        span=(b['frame_out']-b['frame_in'])/FPS;idx=shot['asset']
        ar=shot['width']/shot['height']
        box=shot.get('box');movies=shot['kind']=='video'
        keep=options['framing']=='fit' or (options['framing']=='auto' and (bundle['kind']=='comic' or (movies and ar>0.87) or (not movies and ar>=1.94)))
        if ar<.66 and options['framing']!='fit':keep=False
        value=dict(id=b['id'],asset=idx,source=bundle['assets'][idx]['name'],framed=keep,ar=ar,box=box,frame_in=b['frame_in'],frame_out=b['frame_out'],seconds=round(span,4),kind=shot['kind'])
        if movies:
            srcd=shot['duration'];center=shot['at']
            value.update(anchor=center,available=srcd)
        cuts.append(value)
    from framing import allocate,prepare
    from decision import apply_to_cut,screened
    apply_to_cut(cuts,job,options)
    if locked is None:
        allocate(cuts,bundle,by_id,screened(job,read(job/'observations.json',[])),job)
    else:
        if len(locked)!=len(cuts):raise Problem('Mốc cắt của bản gốc đã thay đổi.')
        for cut,original in zip(cuts,locked):
            if any(cut[k]!=original.get(k) for k in ('id','asset','kind','frame_in','frame_out')):
                raise Problem('Mốc cắt của bản gốc không khớp lời.')
            if cut['kind']=='video':
                cut.update({k:original[k] for k in ('start','end','speed','anchor','focus') if k in original})
    
    prepare(cuts,bundle,options,[b.get('text','') for b in script['beats']])
    from rhythm import accent_marks
    accent_marks(cuts,plan,bundle,options)
    write(job/'edit.json',cuts);return cuts
def motion_stream(movie,cut,n,log):
    ar=cut['ar'];maxw=1220 if cut['framed'] else 2010;maxh=1340 if cut['framed'] else 1950
    w=max(8,round(min(maxw,maxh*ar)/2)*2);h=max(8,round(w/ar/2)*2)
    if w*h>5_500_000:raise Problem('Không thể cân khung cho đoạn video này.')
    speed=max(.4,cut['speed'])
    filt=f'setpts=(PTS-STARTPTS)/{speed:.7f},fps=30,scale={w}:{h}:flags=bicubic,setsar=1,tpad=stop_mode=clone:stop_duration=0.25'
    cmd=['ffmpeg','-nostdin','-loglevel','error','-threads','3','-ss',str(cut['start']),'-i',str(movie),'-an','-sn','-vf',filt,'-frames:v',str(n),'-pix_fmt','bgr24','-filter_threads','2','-f','rawvideo','pipe:1']
    p=sp.Popen(cmd,stdout=sp.PIPE,stderr=log,bufsize=w*h*6)
    prev=None;missing=0
    try:
        for k in range(n):
            buf=p.stdout.read(w*h*3)
            if len(buf)==w*h*3:prev=np.frombuffer(buf,'uint8').reshape(h,w,3)
            elif prev is not None and missing<10:missing+=1
            else:raise Problem('Thiếu cảnh tại giây '+str(round(cut['start'],1))+'. Hãy kiểm tra tệp nguồn.')
            yield prev
    finally:
        p.stdout.close()
        if p.poll() is None:
            try:p.wait(timeout=2)
            except sp.TimeoutExpired:p.terminate();p.wait(timeout=5)
def bg_blur(frame):
    tiny=cv.resize(frame,(62,69),interpolation=cv.INTER_AREA)
    tiny=cv.GaussianBlur(tiny,(0,0),5.3)
    y=np.linspace(0,1,69)[:,None,None]
    mask=(.18+.36*np.sin(y*np.pi)**2)*(.88-.35*y)
    tint=np.array([18,15,9],np.float32)[None,None,:]
    rgb=np.clip(tiny*mask+tint,0,255).astype(np.uint8)
    return cv.resize(rgb,(1080,1920),interpolation=cv.INTER_LINEAR)
def saliency_x(img):
    small=cv.resize(img,(90,62),interpolation=cv.INTER_AREA)
    gray=cv.cvtColor(small,cv.COLOR_BGR2GRAY)
    lap=np.abs(cv.Laplacian(gray,cv.CV_32F));hsv=cv.cvtColor(small,cv.COLOR_BGR2HSV)
    s=(lap*.7+hsv[:,:,1]*.38+gray*.08).mean(0)*(.3+np.sin(np.linspace(0,np.pi,90))**2)
    x=float(np.dot(s,np.linspace(0,1,90))/(s.sum()+.01))
    return max(.25,min(.75,x))
def still_image(path,box):
    raw=open_image(path)
    if box:raw=raw.crop(box)
    raw.thumbnail((2650,3250),Image.Resampling.LANCZOS)
    return cv.cvtColor(np.asarray(raw),cv.COLOR_RGB2BGR)
def frame_art(src,u,cut,i,layout):
    h,w=src.shape[:2];p=smooth(u);is_pic=cut['kind']=='image'
    if cut['framed']:
        # A dark colour extension preserves the original horizontal shot and its action.
        if layout.get('bg') is None or (not is_pic and layout['n']%5==0):layout['bg']=bg_blur(src)
        dst=layout['bg'].copy()
        zoom=cut.get('cinemaCrop',1)
        if zoom>1:
            pad=round((w-w/zoom)/2)
            if pad>0:src=src[:,pad:w-pad];h,w=src.shape[:2]
        height=(890 if layout['comic'] and cut['ar']<1.1 and layout.get('roomTall') else 762 if cut['ar']>1.23 else 782)
        if cut.get('insetText'):height=1164
        padding=25 if layout['comic'] else 0
        k=min((W-2*padding)/w,height/h)
        ww=round(w*k);hh=round(h*k)
        x=(W-ww)//2;y=(898 if layout['comic'] and layout.get('roomTall') else 910)-hh//2
        if cut.get('insetText'):y=790-hh//2
        if is_pic and not layout['comic']:
            z=1+.065*(p if i%2==0 else 1-p)
            rect=cv.getRectSubPix(src,(round(w/z),round(h/z)),(w/2,h/2))
        else:rect=src
        crop=cv.resize(rect,(ww,hh),interpolation=cv.INTER_LINEAR if w<ww*1.45 else cv.INTER_AREA)
        if layout['comic']:
            cv.rectangle(dst,(max(0,x-4),y-4),(min(1079,x+ww+3),y+hh+3),(221,234,237),-1)
        dst[y:y+hh,x:x+ww]=crop
        return dst
    if layout.get('center') is None:layout['center']=saliency_x(src)
    z=1.0
    if cut.get('accents'):
        from rhythm import zoom
        z=zoom(cut,layout['n'])
    if is_pic:z=1.025+.077*(p if i%2==0 else 1-p)
    height=cut.get('cropHeight',H)
    k=max(W/w,height/h)*z;ww=min(w,max(1,round(W/k)));hh=min(h,max(1,round(height/k)))
    center=layout['center'] if abs(w/h-.5625)>.04 else .5
    if cut.get('tracking'):
        track=cut['tracking'];q=u*(len(track)-1);j=int(q);mix=q-j
        center=track[j]+(track[min(j+1,len(track)-1)]-track[j])*mix
    dx=(p-.5)*min(w*.14,(w-ww)*.42)*(1 if i%2==0 else -1) if is_pic else 0
    dy=(p-.5)*min(h*.05,(h-hh)*.32) if is_pic else 0
    x=min(w-ww,max(0,round(center*w-ww/2+dx)));y=min(h-hh,max(0,round((h-hh)*.5+dy)))
    if is_pic:
        # Subpixel translation eliminates one-pixel steps on low-resolution stills.
        M=np.array([[k,0,W/2-k*(min(w-ww/2,max(ww/2,center*w+dx)))],[0,k,H/2-k*(h/2+dy)]],np.float64)
        return cv.warpAffine(src,M,(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    fitted=cv.resize(src[y:y+hh,x:x+ww],(W,height),interpolation=cv.INTER_LINEAR)
    if height==H:return fitted
    if layout.get('bg') is None or layout['n']%4==0:layout['bg']=bg_blur(src)
    dst=layout['bg'].copy()
    off=897-height//2
    dst[off:off+height]=fitted
    return dst
def make_frames(job,bundle,plan,cuts,typ,log):
    total=plan[-1]['frame_out']
    for i,cut in enumerate(cuts):
        p=Path(bundle['assets'][cut['asset']]['path']);n=cut['frame_out']-cut['frame_in']
        info={'n':0,'comic':bundle['kind']=='comic','roomTall':getattr(typ,'style','')=='comic'}
        typ.insetText=cut.get('insetText',False)
        typ.kitchen=cut.get('guard') in ('kitchen','hands')
        typ.openWater=cut.get('guard')=='water subject'
        typ.topCaption=(typ.openWater and i>0) or (bundle.get('method') in ('commons','ocean') and cut.get('captionEdge')=='top' and i>0)
        if cut['kind']=='image':
            frame=still_image(p,cut['box'])
            stream=(frame for _ in range(n))
        else:stream=motion_stream(p,cut,n,log)
        for j,src in enumerate(stream):
            frame_no=j+cut['frame_in'];info['n']=j;u=j/max(1,n-1)
            img=frame_art(src,u,cut,i,info)
            typ.paint(img,frame_no,cut['framed'] or cut.get('cropHeight',H)<1050)
            if frame_no<6:cv.convertScaleAbs(img,img,alpha=.72+.28*frame_no/6)
            if frame_no>total-13:cv.convertScaleAbs(img,img,alpha=.30+.7*(total-frame_no)/13)
            if j==0 or (j>0 and j%150==0):step(76+19*frame_no/total,f'Dựng cảnh {i+1}/{len(cuts)} · {round(frame_no/30)}/{round(total/30)} giây')
            yield img
def encode(job,script,n,stream):
    opts=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1080x1920','-framerate','30','-i','pipe:0','-i',str(job/'mix.wav'),'-map','0:v','-map','1:a','-filter_threads','2','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-af',f'loudnorm=I=-15:LRA=8:TP=-1.7,aresample=48000,apad,atrim=end_sample={n*1600},asetpts=N/SR/TB','-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-movflags','+faststart','-metadata','title='+script['title'],'-g','60']
    target=job/'pending.mp4';start=time.monotonic()
    for enc,extra in [('h264_videotoolbox',['-b:v','8200k','-maxrate','11500k','-realtime','0','-allow_sw','1']),('libx264',['-crf','18','-preset','veryfast','-threads','4'])]:
        with (job/(enc+'.log')).open('wb') as log:
            proc=sp.Popen(opts+['-c:v',enc]+extra+[str(target)],stdin=sp.PIPE,stderr=log)
            try:
                try:
                    for k,img in enumerate(stream()):
                        if k==min(30,n//2):cv.imwrite(str(job/'cover.jpg'),img,[cv.IMWRITE_JPEG_QUALITY,94])
                        proc.stdin.write(memoryview(img).cast('B'))
                    proc.stdin.close()
                except BrokenPipeError:pass
                if proc.wait(timeout=170)==0:break
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=5)
                    except sp.TimeoutExpired:proc.kill();proc.wait()
    else:raise Problem('Không xuất được MP4. Nhật ký mã hoá có trong thư mục bản dựng.')
    step(96,'Giải mã kiểm tra từ đầu đến cuối')
    proof=shorts.check(target,n)
    proof.update(encoder=enc,render_seconds=round(time.monotonic()-start,2))
    write(job/'check.json',proof)
    from runtime_length import proof_ok
    if read(job/'duration-check.json',{}).get('minimum')==60 and not proof_ok(proof):
        proof['ok']=False;write(job/'check.json',proof)
        raise Problem('Video chưa qua kiểm tra một phút, hình hoặc tiếng. Đã giữ bản nháp.')
    if not proof['ok']:raise Problem('Hình và âm thanh chưa khớp kiểm tra. Xem check.json trước khi dùng.')
    target.replace(job/'video.mp4')
def render_story(job,script,plan,bundle,o,reuse_cuts=None):
    cuts=edit_list(job,script,plan,bundle,o) if reuse_cuts is None else reuse_cuts
    style=resolve_style(bundle,o)
    from rhythm import chosen
    spec=chosen(o) if bundle.get('kind')!='comic' else None
    write(job/'look.json',dict(style=style,requested=o['style'],group=group_key(bundle),rhythm=spec,accents=sum(len(c.get('accents',[])) for c in cuts),training=bool(o.get('framing')=='auto' and any(z.get('camera') for z in cuts))))
    title=plain(bundle['topic']['title'],39) if bundle['method'] in ('film','comic') else ''
    if bundle['method']=='comic':title=title.split(' · ')[0]+' · '+str(bundle['topic'].get('episode','ep01'))[2:4]
    def make():
        typ=Type(script,plan,style,o['channel'],title)
        write_srt(job,typ.cues)
        with (job/'clips.log').open('wb') as log:yield from make_frames(job,bundle,plan,cuts,typ,log)
    encode(job,script,plan[-1]['frame_out'],make)
def poster(job):
    if not (job/'cover.jpg').exists():
        command(['ffmpeg','-v','error','-nostdin','-y','-ss','0.9','-i',job/'video.mp4','-frames:v','1','-q:v','2',job/'cover.jpg'])
    if (job/'cover.jpg').exists():
        img=Image.open(job/'cover.jpg');img.thumbnail((355,632));img.save(job/'thumbnail.jpg',quality=89)

