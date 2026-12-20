"""Time-coded visual evidence. Run only in the offline worker."""
from __future__ import annotations
from core import *
from vendor.recap.media import video_info, probe
from vendor.subtitle_text import read_subtitle_text
from vendor.panels import find_separators,is_blank_frame
from vendor.distance import _mean_pixel_distance
import numpy as np, cv2 as cv
from PIL import Image,ImageOps,ImageDraw
cv.setNumThreads(2)
def fit(im,w,h):
    return ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
def open_image(path):
    try:
        with Image.open(path) as x:
            if x.width*x.height>84_000_000:raise Problem('Ảnh quá lớn để dựng an toàn.')
            if 'A' in x.getbands():
                x=x.convert('RGBA');out=Image.new('RGB',x.size,'white');out.paste(x,mask=x.getchannel('A'));return out
            return ImageOps.exif_transpose(x).convert('RGB')
    except (OSError,ValueError):
        import io
        try:
            b=command(['ffmpeg','-v','error','-nostdin','-threads','2','-i',path,'-frames:v','1','-vf','scale=2200:3200:force_original_aspect_ratio=decrease','-c:v','png','-f','image2pipe','pipe:1']).stdout
            return Image.open(io.BytesIO(b)).convert('RGB')
        except Exception:raise Problem('Không mở được ảnh '+Path(path).name+'. Dùng JPEG hoặc PNG để thử lại.')
def evenly(items,n):
    if len(items)<=n:return list(items)
    return [items[round(i*(len(items)-1)/max(1,n-1))] for i in range(n)]
def srt(path):
    txt=read_subtitle_text(str(path)).text
    result=[]
    def sec(s):
        a,b,c=s.replace(',','.').split(':');return int(a)*3600+int(b)*60+float(c)
    for m in re.finditer(r'(?m)^(\d{2}:\d\d:\d\d(?:[,.]\d{1,3})?)\s*-->\s*(\d{2}:\d\d:\d\d(?:[,.]\d{1,3})?)[^\n]*\n(.+?)(?=\n\s*\n|\Z)',txt,re.S):
        v=plain(re.sub(r'<[^>]+>|\{\\[^}]+\}|\[[^\]]+\]',' ',m[3]),320)
        v=re.sub(r'\s*\([^)]*(?:music|singing|clanking|laughter|footsteps|inaudible|sighs|silence|wind blowing|whirring|applause|screaming|roaring|grunting|noise|nhạc nền)[^)]*\)',' ',v,flags=re.I).strip(' ,-\t')
        if '♪' in v or '♫' in v:continue
        if len(v)<2 or re.fullmatch(r'[\s♪♫.%…\-]+',v):continue
        result.append((round(sec(m[1]),3),round(sec(m[2]),3),v))
    return result
def transcript(p,info,job,idx,bundle,options):
    base=job/'analysis'/f'audio-{idx:02}';dest=base.with_suffix('.srt')
    provided=bundle.get('subtitle') if idx==0 else None
    if provided:
        rows=srt(Path(provided))
        if not rows:raise Problem('Không tìm thấy lời thoại có mốc thời gian trong SRT.')
        return rows,'SRT'
    if not options['transcribe'] or bundle.get('method') in ('commons','ocean'):return [],'off'
    text_tracks=sorted((x for x in info['subtitles'] if x['text_based']),key=lambda x:x['language'] not in ('vie','vi','eng','en'))
    if text_tracks:
        result=command(['ffmpeg','-v','error','-nostdin','-y','-i',p,'-map',f'0:{text_tracks[0]["index"]}','-c:s','srt',dest],check=False)
        if result.returncode==0 and dest.exists() and srt(dest):return srt(dest),'embedded'
    if not info['audio'] or (bundle['method']=='film' and bundle['topic'].get('kind')!='anime' and bundle['topic'].get('archive') not in ('Sintel','Tears-of-Steel','ElephantsDream','CosmosLaundromatFirstCycle')):return [],'silent'
    if info['duration']>3600:
        bundle['warnings'].append('Video dài hơn một giờ. Đã phân tích hình, cần SRT đi kèm để dùng lời thoại.');return [],'visual'
    wave=base.with_suffix('.wav')
    try:
        step(20,'Whisper đang nghe tiếng gốc trên máy · '+p.name[:50])
        command(['ffmpeg','-v','error','-nostdin','-y','-threads','2','-i',p,'-map','0:a:0','-vn','-ar','16000','-ac','1','-c:a','pcm_s16le',wave],timeout=210)
        lang='en' if bundle.get('method')=='film' else 'auto'
        from source_speech import listen
        rows,asr_name=listen(wave,base,job,info['duration'],lang,srt)
        # Non-speech annotations (including repeated automatic sound guesses)
        # cannot support factual claims about the subject of a shot.
        rows=[(a,z,re.sub(r'\([^()]{1,95}\)',' ',v).strip(' ,-\t')) for a,z,v in rows]
        rows=[(a,z,v) for a,z,v in rows if len(fold(v))>=2]
        # Whisper can emit the same sentence every few seconds over an instrumental outro.
        from collections import Counter
        repeated=Counter(fold(z) for _,_,z in rows if len(fold(z).split())>=5)
        noise={k for k,n in repeated.items() if n>=4}
        if noise:
            bundle['warnings'].append('Đã bỏ các câu Whisper lặp nhiều lần. Có thể kiểm tra lại bản nghe thô trong thư mục analysis.')
            rows=[r for r in rows if fold(r[2]) not in noise]
        return rows,asr_name
    except Exception:
        bundle['warnings'].append('Không trích được âm thanh. Lời kể chỉ dùng thông tin hình ảnh.');return [],'visual'
    finally:wave.unlink(missing_ok=True)
def split_panels(im):
    # Detect real gutters, then split side-by-side panels only across full-height gutters.
    w,h=im.size
    factor=min(1,1050/w,9000/h)
    sample=im if factor==1 else im.resize((max(1,round(w*factor)),max(1,round(h*factor))))
    a=np.asarray(sample)
    def bands(a,lower):
        cuts=[0]+[round((u+v)/2) for u,v in find_separators(a) if u>lower and v<len(a)-lower]+[len(a)]
        accepted=[0]
        for u,v in zip(cuts[1:],cuts[2:]+[None]):
            if v is None or (u-accepted[-1]>=lower and len(a)-u>=lower):accepted.append(u)
        return list(zip(accepted[:-1],accepted[1:]))
    rows=bands(a,max(54,int(a.shape[1]*.17)))
    out=[]
    for top,bot in rows:
        sub=a[top:bot];trim=min(len(sub)//6,25)
        stripped=sub[trim:-trim] if trim else sub
        cols=bands(stripped.transpose((1,0,2)),max(85,int(a.shape[1]*.215)))
        for l,r in cols:
            if is_blank_frame(sub[:,l:r]):continue
            if bot-top>(r-l)*2.1:
                # Tall strips without a visible gutter get overlapping reading windows.
                n=math.ceil((bot-top)/(1.56*(r-l)));ys=np.linspace(top,bot,n+1)
                parts=[(max(top,y-(r-l)*.10),min(bot,z+(r-l)*.10)) for y,z in zip(ys,ys[1:])]
            else:parts=[(top,bot)]
            for y,z in parts:
                out.append([max(0,round(l/factor)),max(0,round(y/factor)),min(w,round(r/factor)),min(h,round(z/factor))])
    return out or [[0,0,w,h]]
def fingerprint(im):
    a=cv.resize(im,(12,10),interpolation=cv.INTER_AREA)
    return a
def focal_detail(frame):
    """Centre-weighted focus energy on the 400px scan, prior to JPEG compression."""
    g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY);h,w=g.shape
    roi=g[h//5:h-h//5,w//3:w-w//3].astype(np.float32)
    grad=cv.magnitude(cv.Sobel(roi,-1,1,0),cv.Sobel(roi,-1,0,1))
    return round(float(np.log1p(float(cv.Laplacian(roi,-1).var()))+.6*np.log1p(float(grad.mean()))),4)

def video_frames(p,info,limit,asset,transcript_rows,job,is_film,bundle=None):
    d=check_duration(info['duration'])
    if d>15000:raise Problem('Video dài quá 4 giờ. Hãy chọn một phần ngắn hơn.')
    if d<.75:raise Problem('Video quá ngắn để lấy cảnh.')
    period=max(.34,min(.63,d/155),d/1450)
    rate=1/period
    ar=info['width']/info['height']
    try:
        stream=next(v for v in probe(p)['streams'] if v['index']==info['video_index'])
        rotation=int(next((v['rotation'] for v in stream.get('side_data_list',[]) if 'rotation' in v),stream.get('tags',{}).get('rotate',0)))
        if abs(rotation)%180==90:ar=1/ar
    except Exception:pass
    w=400 if ar>=1 else round(430*ar/2)*2;h=round(w/ar/2)*2
    if w<68 or h<65:raise Problem('Khung hình video quá hẹp.')
    cmd=['ffmpeg','-nostdin','-v','error','-threads','3','-i',str(p),'-map',f'0:{info["video_index"]}','-an','-sn','-vf',f'fps={rate:.7f},scale={w}:{h}:flags=area','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    rows=[];prev=None
    measure=bool(bundle and bundle.get("method")=="commons")
    # Long films are sampled on disk. In RAM keep just metric rows and tiny fingerprints.
    temp=tempfile.TemporaryDirectory(prefix='.scan-',dir=job/'analysis')
    spool=Path(temp.name)
    with (job/'analysis'/f'frames-{asset}.log').open('wb') as log:
        proc=sp.Popen(cmd,stdout=sp.PIPE,stderr=log,bufsize=w*h*6)
        try:
            while True:
                buf=proc.stdout.read(w*h*3)
                if not buf:break
                if len(buf)!=w*h*3:raise Problem('Khung video bị thiếu dữ liệu.')
                frame=np.frombuffer(buf,np.uint8).reshape(h,w,3)
                sm=cv.resize(frame,(96,60),interpolation=cv.INTER_AREA)
                hsv=cv.cvtColor(sm,cv.COLOR_BGR2HSV);gray=cv.cvtColor(sm,cv.COLOR_BGR2GRAY)
                sat=float(hsv[:,:,1].mean());luma=float(gray.mean());std=float(gray.std())
                diff=0 if prev is None else float(sum(_mean_pixel_distance(prev[:,:,n],hsv[:,:,n]) for n in range(3))/3)
                prev=hsv
                sharp=float(cv.Laplacian(gray,cv.CV_32F).var())
                stamp=min(d-.05,(len(rows)+.5)*period)
                valid=10<luma<245 and std>8.5 and np.mean(gray<13)<.86
                if is_film and (stamp<min(d*.03,3) or (stamp>d*.76 and (np.mean(gray<28)>.71 or sat<4.5))):valid=False
                score=math.log1p(sharp)*2.2+min(1,std/55)*6+min(1,sat/88)*2+min(1,diff/12)*2.6
                thumb=spool/(str(len(rows))+'.jpg')
                if valid:thumb.write_bytes(cv.imencode('.jpg',frame,[cv.IMWRITE_JPEG_QUALITY,88])[1].tobytes())
                rows.append(dict(t=round(stamp,3),focus=focal_detail(frame) if measure else None,diff=round(diff,3),quality=round(score,3),valid=bool(valid),jpg=thumb,fp=fingerprint(sm)))
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                try:proc.wait(timeout=3)
                except sp.TimeoutExpired:proc.terminate();proc.wait(timeout=6)
    if proc.returncode:raise Problem('Không giải mã được video '+p.name+'.')
    valid=[i for i,v in enumerate(rows) if v['valid']]
    if not valid:temp.cleanup();return []
    if measure:
        q15,q88=np.percentile([rows[i]['focus'] for i in valid],[15,88])
        for j in valid:
            r=rows[j];r['sharpness']=round(float(np.clip((r['focus']-q15)/max(1.,q88-q15),0.,1.)),3)
            if q88-q15<.75:r['sharpness']=.75
            r['quality']+=round(r['sharpness']*6,2)
        # The dense list is stored once, not repeated inside each VLM prompt.
        write(job/'analysis'/f'focus-{asset}.json',dict(period=period,focus=[x.get('sharpness',0) for x in rows],valid=[x['valid'] for x in rows]))
    threshold=max(15,min(36,float(np.percentile([v['diff'] for v in rows],82))*1.32))
    cuts=[0]
    for j,r in enumerate(rows):
        if j>0 and j-cuts[-1]>=max(1,int(.8/period)) and (r['diff']>=threshold or (r['valid']!=rows[j-1]['valid'])):cuts.append(j)
    cuts.append(len(rows))
    last=max(valid)
    ff=[];rank=[]
    for a,b in zip(cuts,cuts[1:]):
        for j in range(a,b):
            rows[j]['lo']=round(max(0,a*period),3);rows[j]['hi']=round(min(d,b*period),3)
    for x in valid:
        r=rows[x];mid=.5*(r['lo']+r['hi']);span=r['hi']-r['lo']
        rank.append((x,r['quality']+min(2.8,span)*1.4-min(1,abs(r['t']-mid)/max(.2,span))*4))
    # Keep the best readable shot in each time interval, then fill gaps with different shots.
    chosen=[];fp=[]
    def take(x,gap,threshold):
        if len(chosen)>=limit or any(abs(rows[y]['t']-rows[x]['t'])<gap for y in chosen):return False
        if any(np.abs(rows[x]['fp'].astype('float32')-y).mean()<threshold for y in fp):return False
        fp.append(rows[x]['fp']);chosen.append(x);return True
    from fieldnotes import edition,window
    meta=edition(bundle or {})
    if meta and meta[2]:
        for t,_,weight in sorted(meta[1],key=lambda x:-x[2]):
            # Use a measured frame, never synthesize one if a particular cut is missing.
            candidates=[j for j in valid if abs(rows[j]['t']-t)<1.35 and window(bundle,rows[j]['t'])]
            for j in sorted(candidates,key=lambda x:abs(rows[x]['t']-t)-rows[x]['quality']*.045):
                if take(j,.55,2.0):break
        rank=[(j,z) for j,z in rank if window(bundle,rows[j]['t'])]
    bound=np.linspace(valid[0],last+1,limit+1);gap=max(.32,min(2.2,d/limit*.46))
    for a,b in zip(bound,bound[1:]):
        for x,_ in sorted(((j,z) for j,z in rank if a<=j<b),key=lambda v:-v[1]):
            if take(x,gap,7.0):break
    for x,_ in sorted(rank,key=lambda v:-v[1]):
        if len(chosen)>=limit:break
        take(x,gap,4.3)
    if measure and len(chosen)<min(7,limit) and d>=11:
        # Macro stock shots may have a fixed background. Detect subtle changes
        # without treating exact repeats or a static title as new footage.
        wanted=min(limit,9,max(4,round(d/3.2)))
        for a,b in zip(np.linspace(valid[0],last+1,wanted+1)[:-1],np.linspace(valid[0],last+1,wanted+1)[1:]):
            if len(chosen)>=wanted:break
            for x,_ in sorted(((j,z) for j,z in rank if a<=j<b),key=lambda v:-v[1]):
                if take(x,max(1.8,d/(wanted*1.55)),.95):break
    for x in sorted(chosen):
        r=rows[x];t=r['t'];pic=job/'analysis'/f'v{asset:02}-{x:04}.jpg';shutil.copyfile(r['jpg'],pic)
        near=' '.join(z for a,b,z in transcript_rows if a<=t+2 and b>=t-2.4)
        ff.append(dict(asset=asset,at=t,lo=r['lo'],hi=r['hi'],duration=round(d,3),width=w,height=h,kind='video',image=str(pic.relative_to(job)),heard=plain(near,230),motion=r['diff'],quality=r['quality'],**({'sharpness':r['sharpness']} if measure else {})))
    if (bundle and bundle.get('method')=='local' and bundle.get('kind')=='story'
        and len(bundle.get('assets',[]))==1 and d<601 and transcript_rows):
        from screen_words import read_nearby
        read_nearby(ff,rows,chosen,transcript_rows)
    write(job/'analysis'/f'cuts-{asset}.json',dict(source_samples=len(rows),period=period,threshold=threshold,boundaries=[round(j*period,3) for j in cuts],picked=chosen))
    temp.cleanup()
    return ff
def sheet(job,frames,output=None):
    cols=min(5,len(frames));cellw=235;cellh=167
    if not cols:return
    canvas=Image.new('RGB',(cols*cellw,math.ceil(len(frames)/cols)*cellh),(18,24,33));draw=ImageDraw.Draw(canvas)
    for i,f in enumerate(frames):
        im=fit(open_image(job/f['image']),cellw-6,cellh-26);x=(i%cols)*cellw;y=(i//cols)*cellh
        canvas.paste(im,(x+(cellw-im.width)//2,y+2+(cellh-26-im.height)//2))
        draw.text((x+9,y+cellh-21),f"{f['id']:02}   "+(f"{f['at']:.1f}s" if f.get('kind')=='video' else f"p.{f['asset']+1}"),fill='#d2e7df')
    canvas.save(output or job/'analysis/contact.jpg',quality=88)
def inspect(job,bundle,options):
    (job/'analysis').mkdir(exist_ok=True);assets=bundle['assets']
    frames=[];stories=[];infos={}
    total=int(min(50,max(16,options['seconds']*.43+4)))
    from fieldnotes import edition
    if edition(bundle):total=max(total,len(edition(bundle)[1]))
    if bundle['method']=='film' and bundle['topic'].get('kind')=='anime':total=max(total,25)
    selected=evenly(list(enumerate(assets)),min(42,max(21,total)))
    for i,(index,a) in enumerate(selected):
        p=Path(a['path'])
        if p.suffix.lower() in VEXT:
            info=video_info(p);infos[index]=info
            speeches,method=transcript(p,info,job,index,bundle,options);stories.append(dict(asset=index,method=method,dialogue=speeches))
            step(20+8*i/len(selected),f'Phân tích chuyển cảnh · {i+1}/{len(selected)}')
            frames+=video_frames(p,info,max(2,math.ceil(total/len(selected))),index,speeches,job,bundle['method']=='film',bundle)
        else:
            step(18+9*i/len(selected),f'Đọc {"trang" if bundle["kind"]=="comic" else "ảnh"} {i+1}/{len(selected)}')
            im=open_image(p)
            boxes=split_panels(im) if bundle['kind']=='comic' else [[0,0,*im.size]]
            for j,box in enumerate(evenly(boxes,10)):
                img=im.crop(box);pic=job/'analysis'/f'p{index:03}-{j:02}.jpg'
                thumb=fit(img,670 if bundle['kind']=='comic' else 446,740 if bundle['kind']=='comic' else 504)
                thumb.save(pic,quality=94)
                frames.append(dict(asset=index,at=0,width=img.width,height=img.height,box=box,kind='image',image=str(pic.relative_to(job)),heard=''))
    frames=evenly(frames,total+3)
    if not frames:raise Problem('Không tìm thấy khung hình đủ sáng để phân tích.')
    for i,x in enumerate(frames):x['id']=i+1
    if bundle.get('method')=='local' and bundle.get('kind')=='story':
        import screen_words
        screen_words.inspect(job,bundle,frames)
        write(job/'sources.json',bundle)
    write(job/'analysis/media.json',infos);write(job/'analysis/transcript.json',stories);write(job/'shots.json',frames);sheet(job,frames)
    return frames

