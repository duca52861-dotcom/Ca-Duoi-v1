"""On-device Threads-style video prototype. Input is local text, output is always a private file."""
from pathlib import Path
import argparse, os, sys, json, math, time, datetime, re, fcntl, hashlib, subprocess as sp, unicodedata, tempfile
import numpy as np, wave
R=Path(os.environ.get('SHORTS_RUNTIME',Path.home()/'Library/Application Support/SubVox/Runtime'))
ROOT=Path(__file__).resolve().parent.parent
BASE=Path(__file__).resolve().parent
FF='ffmpeg'
FPS=30
SR=48000
def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def pressure():
    return int(sp.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level'],text=True).strip())
def model_call(cmd,stdin,where,timeout):
    if pressure()>1: raise RuntimeError('Bộ nhớ Mac đang chịu tải. Đã dừng trước khi nạp model.')
    if where.name!='voice.log':
        from resources import wait_model
        if not wait_model('text4'):raise RuntimeError('Chờ thêm RAM để Qwen 4B chọn ý kiến, hoặc chọn theo tim.')
    with tempfile.TemporaryFile() as response, tempfile.TemporaryFile() as feed,where.open('wb') as err:
        feed.write(stdin.encode());feed.seek(0)
        from core import inherited_lock
        proc=sp.Popen(cmd,stdin=feed,stdout=response,stderr=err,cwd=ROOT,pass_fds=inherited_lock())
        from resources import Budget
        with Budget(where.parent,proc,'VieNeu' if where.name=='voice.log' else 'text4',timeout):
            proc.wait()
            if proc.returncode:raise RuntimeError(f'Model thoát mã {proc.returncode}. Xem {where}')
        response.seek(0);return response.read().decode().strip()
def norm(s):return ' '.join(re.findall(r'\w+',s.lower(),flags=re.UNICODE))
def read_story(src):
    from shortlist import CONTACT
    meta={};blocks=[];seen=set();flag=[];current=None
    for lineno,line in enumerate(unicodedata.normalize('NFC',src.read_text(encoding='utf-8-sig')).splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'):continue
        parts=[s.strip() for s in line.split('|')]
        key=parts[0].upper()
        if len(parts)<2 or not parts[-1]:raise ValueError(f'Dòng {lineno} thiếu nội dung.')
        text=parts[-1]
        if key=='Y':
            current=None; likes=None
            if len(parts)==3 and parts[1]:
                if not parts[1].isdigit():raise ValueError(f'Dòng {lineno} cần ghi số tim nguyên, hoặc bỏ trống.')
                likes=int(parts[1])
            if len(parts)>3:raise ValueError(f'Thừa dấu | ở dòng {lineno}.')
            if len(norm(text).split())<4 or norm(text) in seen or CONTACT.search(text):
                flag.append({'line':lineno,'reason':'trùng, quá ngắn, chứa URL hoặc số điện thoại'});continue
            seen.add(norm(text));current=dict(id=len(blocks)+1,text=text,likes=likes,children=[]);blocks.append(current)
        elif key=='DAP':
            if len(parts)!=2:raise ValueError(f'Thừa dấu | ở dòng {lineno}.')
            if current is None:flag.append({'line':lineno,'reason':'thiếu thẻ cha hợp lệ'});continue
            if not norm(text) or norm(text) in seen or CONTACT.search(text):flag.append({'line':lineno,'reason':'phản hồi trùng hoặc chứa liên hệ'});continue
            seen.add(norm(text));current['children'].append(text)
        elif key in ('MO','KET','CHU_DE','TIEU_DE','NGUON','GHI_CHU','HOI','NHAN'):
            if key in meta or len(parts)!=2:raise ValueError(f'Kiểm tra nhãn hoặc dấu | ở dòng {lineno}.')
            if key!='GHI_CHU' and CONTACT.search(text):raise ValueError(f'Dòng {lineno} có thông tin liên hệ. Hãy dùng bản đã ẩn liên hệ.')
            meta[key]=text
        else:raise ValueError(f'Nhãn không hỗ trợ ở dòng {lineno}: {key}')
    if not blocks:raise ValueError('Cần ít nhất một dòng Y hợp lệ.')
    for key in ('TIEU_DE','MO','KET','HOI'):
        if not meta.get(key):raise ValueError(f'Thiếu dòng {key}.')
    meta.setdefault('NGUON','Bản nháp');meta.setdefault('CHU_DE','THẢO LUẬN')
    if len(blocks)>35 or sum(len(b['children']) for b in blocks)>35:raise ValueError('Bản thử nhận tối đa 35 nhánh và 35 câu đáp.')
    return meta,blocks,flag
def select(meta,blocks,n,where,mode):
    n=min(n,len(blocks))
    if mode=='balanced' and n<len(blocks):
        from vote import make_rounds,aggregate
        rounds=make_rounds(blocks,n)
        save(where/'candidates.json',rounds)
        queries=[dict(post=meta['MO'][:400],number_to_select=n,candidates=r['candidates']) for r in rounds]
        out=model_call([R/'.vlm/bin/python','-B','-s',BASE/'select_local.py'],json.dumps(queries,ensure_ascii=False),where/'model.log',220)
        result=json.loads(out.splitlines()[-1]);result['mode']='balanced'
        save(where/'model-votes.json',result)
        result.update(aggregate(blocks,n,rounds,result['raw']))
    elif mode=='likes':
        eligible=[b for b in blocks if type(b['likes']) is int and b['likes']>=0]
        if not eligible:raise ValueError('Không đọc được số tim nguyên ở bình luận chính. Kiểm tra nguồn hoặc chọn AI chọn ý đa dạng.')
        ranked=sorted(eligible,key=lambda b:b['likes'],reverse=True)[:n]
        result={'mode':'likes','selected':[b['id'] for b in ranked],'likes':[b['likes'] for b in ranked],
                'missing':[b['id'] for b in blocks if b['likes'] is None]}
    elif mode=='source' or (mode=='balanced' and n==len(blocks)):
        result={'mode':'source','selected':[b['id'] for b in blocks[:n]]}
    else:
        inp=dict(post=meta['MO'][:450],number_to_select=n,candidates=[{'id':b['id'],'text':b['text'][:400],'likes':b['likes'],'reply':b['children'][:1][0][:180] if b['children'] else None} for b in blocks])
        save(where/'candidates.json',inp)
        out=model_call([R/'.vlm/bin/python','-B','-s',BASE/'select_local.py'],json.dumps(inp,ensure_ascii=False),where/'model.log',150)
        result=json.loads(out.splitlines()[-1]);result['mode']='local'
        save(where/'selection.json',result)
        match=re.search(r'\[\s*\d+(?:\s*,\s*\d+)*\s*\]',result['raw'])
        ids=json.loads(match.group(0)) if match else []
        if len(ids)!=n or len(set(ids))!=n or not set(ids).issubset({b['id'] for b in blocks}):
            raise ValueError('Qwen trả về danh sách không hợp lệ. Đã lưu kết quả thô. Có thể dùng --order source để giữ thứ tự đầu vào.')
        result['selected']=ids
    save(where/'selection.json',result)
    return [next(b for b in blocks if b['id']==i) for i in result['selected']]
def cards(meta,selected):
    out=[dict(kind='open',text=meta['MO'],group=0,source_id=0)]
    for k,b in enumerate(selected,1):
        out.append(dict(kind='main',text=b['text'],group=k,source_id=b['id'],likes=b['likes']))
        for child in b['children']:out.append(dict(kind='reply',text=child,group=k,source_id=b['id']))
    out.append(dict(kind='take',text=meta['KET'],group=0,source_id=None))
    return out
# Each TTS call has a known sentence boundary. Inside a sentence we estimate
# syllable boundaries from quiet valleys near a Vietnamese reading-rate prior.
def speech(text):
    from vendor.slang import normalize_teencode_offline
    from amounts import normalize
    text=re.sub(r'(?<=\d)\s*(cm|mm|km|kg|m)(?!\w)',lambda m:' '+{'cm':'xen ti mét','mm':'mi li mét','km':'ki lô mét','kg':'ki lô gam','m':'mét'}[m[1].lower()],text,flags=re.I)
    text=normalize(normalize_teencode_offline(text))
    for k,v in [('AI','ây ai'),('app','áp'),('App','Áp'),('vibe code','vai cốt'),('vibe','vai'),('code','cốt'),('feedback','phít bách'),('demo','đê mô'),('token','tô kần'),('claude','clao'),('astra','át tra'),('Fact','Phéc'),('lun','luôn'),('ae','anh em'),('vl','vờ lờ'),('mic','mích'),('ko','không'),('đc','được'),('mn','mọi người'),('Threads','Thờ rét'),('Sintel','Sin ten'),('Scales','Xcâyl'),('diet','đai ợt'),('PT','pi ti'),('Koi','côi'),('koi','côi'),('Koro','Cô rô'),('Oti','Ô ti'),('Carrot','Ca rốt'),('Pepper','Pép pờ'),('Ivan','I van'),('Marya','Ma ri a'),('Morevna','Mô rét na'),('Caminandes','Ca mi nan đét'),('matcha','mát cha'),('sushi','su shi'),('latté','la tê'),('latte','la tê'),('NOAA','Nô a'),('Penguin Bank','Pen guin Banh'),('Deep Discoverer','Đíp Đi sờ cơ vờ rờ')]:
        text=re.sub(r'(?<!\w)'+re.escape(k)+r'(?!\w)',v,text)
    return re.sub(r'[:=]\)+','',text).strip()
def phrases(text):
    toks=text.split();result=[];start=0
    while start<len(toks):
        end=start
        while end<len(toks):
            end+=1
            if re.search(r'[.!?…][”"’)]?$',toks[end-1]) and end-start>=5:break
            if len(' '.join(toks[start:end]))>=108:
                k=next((i for i in range(end-1,start+6,-1) if re.search(r'[,;:]$',toks[i-1])),end)
                end=k;break
        if len(toks)-end<=2 and len(' '.join(toks[start:]))<=118:end=len(toks)
        result.append((start,end,' '.join(toks[start:end])));start=end
    return result
def say_all(plan,where,voice):
    path=where/'voice';path.mkdir(exist_ok=True)
    requests=[];objs=[]
    for i,item in enumerate(plan):
        chunks=[]
        for j,(a,b,txt) in enumerate(phrases(item['text'])):
            tts=speech(txt)
            if not tts:raise ValueError('Thẻ không có lời đọc.')
            file=path/f'{i:02}-{j:02}.wav'
            req=dict(text=tts,voice=voice,scale=.94,variation=.29,path=str(file))
            requests.append(json.dumps(req,ensure_ascii=False))
            chunks.append(dict(file=str(file.relative_to(where)),start_word=a,end_word=b,display=txt,spoken=tts))
        item['phrases']=chunks
    save(where/'script.json',plan)
    res=model_call([R/'models/vietnamese/runtime/bin/python','-B','-s','-u',R/'scripts/vi_voice_worker.py'],
            '\n'.join(requests)+'\n',where/'voice.log',max(160,len(requests)*25))
    if res.splitlines()!=['OK']*len(requests):raise RuntimeError('Lỗi tổng hợp âm thanh. Xem voice.log.')
def wavread(file):
    with wave.open(str(file),'rb') as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(SR,2,1)
        return np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('float32')/32768
def wavwrite(file,x):
    with wave.open(str(file),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((np.clip(x,-.996,.996)*32767).astype('<i2').tobytes())
def trim_and_speed(file,speed):
    x=wavread(file)
    activity=np.where(np.abs(x)>max(.002,abs(x).max()*.012))[0]
    if len(activity)<100 or not np.isfinite(x).all():raise ValueError('Thiếu tiếng ở '+str(file))
    left=max(0,int(activity[0])-int(SR*.035));right=min(len(x),int(activity[-1])+int(SR*.07))
    from speech_edges import edges
    left,right=edges(x,left,right)
    x=x[left:right]
    if abs(speed-1)>.001:
        x=np.frombuffer(sp.check_output([FF,'-nostdin','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-af',f'atempo={speed:.5f}','-f','f32le','pipe:1'],input=x.tobytes()),'<f4').copy()
    if len(x)<9000:raise ValueError('Âm thanh quá ngắn ở '+str(file))
    env=np.sqrt(np.mean(x*x)); x*=min(7,.125/(env+1e-8))
    fade=np.linspace(0,1,480);x[:480]*=fade;x[-480:]*=fade[::-1]
    return x
def timings(x,words):
    w=[(1.58 if word.strip('?!.,') in ('AI','mic') else .80+min(7,len(word.strip('!?.,')))*.060)+(.49 if word.endswith((',',':',';')) else 0) for word in words]
    expected=np.r_[0,np.cumsum(w)]/sum(w)
    dur=len(x)/SR
    rms=np.sqrt(np.mean(np.square(x[:len(x)//480*480].reshape(-1,480)),axis=1))
    env=np.convolve(rms,[.15,.25,.2,.25,.15],mode='same')/(np.median(rms)+.0001)
    bounds=[0.]
    for i,t in enumerate(expected[1:-1],1):
        ideal=t*dur;span=min(.15,.45*(ideal-bounds[-1]),.43*(expected[i+1]-t)*dur)
        choices=np.arange(max(0,math.ceil((ideal-span)*100)), min(len(env),math.floor((ideal+span)*100)+1))
        if len(choices):
            score=np.minimum(env[choices],2.8)+.52*((choices*.01-ideal)/max(.01,span))**2
            pick=choices[int(np.argmin(score))]*.01
        else:pick=ideal
        bounds.append(max(bounds[-1]+.01,pick))
    return bounds+[dur]
def soundtrack(duration,plan,voice_mix):
    rng=np.random.default_rng(10387)
    N=len(voice_mix);bed=np.zeros(N,'float32')
    def lay(at,wave):
        i=round(at*SR)
        if i<0 or i>=N:return
        n=min(N-i,len(wave));bed[i:i+n]+=wave[:n]
    def tone(at,key,gain,decay=1.4):
        t=np.arange(round(SR*min(3.4,decay*3.4)))/SR;f=440*2**((key-69)/12)
        e=(1-np.exp(-t*220))*np.exp(-t/decay)*(1-np.exp((t-t[-1])*18))
        a=np.sin(2*np.pi*f*t)+.28*np.sin(2*np.pi*f*2.002*t)*np.exp(-t*2)+.11*np.sin(2*np.pi*f*3.009*t)*np.exp(-t*4)
        lay(at,gain*e*a)
    # Original, lightly syncopated electric-piano figure. No external music.
    chords=[(43,55,59,62,69),(38,54,57,62,66),(40,55,59,62,66),(36,52,55,59,62)]
    beat=60/86
    for bar in range(int(duration/beat/4)+1):
        ts=bar*4*beat;c=chords[bar%4]
        tone(ts,c[0],.009,1.6)
        for j,k in enumerate(c[1:4]):tone(ts+.03*j,k,.0065,1.35)
        for n,idx in [(1.5,4),(2.05,3),(3.25,2)]:
            if bar%2 or n!=2.05:tone(ts+n*beat,c[idx]+(12 if n==3.25 else 0),.006,.64)
    for item in plan:
        start=item['frame_in']/FPS
        if item['kind'] in ('open','take'):
            for dt,k in ((.015,83),(.115,90)):tone(start+dt,k,.050,.16)
        else:
            n=int(.332*SR);t=np.arange(n)/SR;v=rng.normal(size=n)
            w=np.convolve(v,np.ones(12)/12,mode='same')-np.convolve(v,np.ones(42)/42,mode='same')
            lay(start,.016*w*np.sin(np.pi*t/.332)**2.5)
            tone(start+.115,77 if item['kind']=='reply' else 72,.014,.068)
    k=min(len(bed),int(.88*SR));bed[-k:]*=np.linspace(1,0,k)
    return np.tanh((voice_mix+bed)*1.21)*.95
def assemble(plan,where,rate,music=True,compact=False):
    cursor=0;pieces=[]
    for i,item in enumerate(plan):
        item['frame_in']=int(cursor);samples=round((cursor/FPS+(.10 if i==0 else (.13 if compact else .39)))*SR)
        item['voice_in']=round(samples/SR,4);marks=[]
        for j,p in enumerate(item['phrases']):
            x=trim_and_speed(where/p['file'],rate)
            tokens=p['display'].split()
            if len(x)/SR < .073*len(tokens) or len(x)/SR>max(2,.75*len(tokens)): raise ValueError('Cần kiểm tra thời lượng giọng cho '+p['display'])
            parts=timings(x,tokens)
            p['in']=round(samples/SR,4);p['out']=round((samples+len(x))/SR,4)
            for k,w in enumerate(tokens):
                marks.append([w,round(samples/SR+parts[k],4),round(samples/SR+parts[k+1],4)])
            pieces.append((samples,x));samples+=len(x)+round(.125*SR)
        item['voice_out']=item['phrases'][-1]['out']; item['words']=marks
        cursor=math.ceil((item['voice_out']+((.08 if compact else .17) if i+1<len(plan) else (.58 if compact else 2.0)))*FPS)
        item['frame_out']=cursor
    total=cursor;voice=np.zeros(round(total*SR/FPS),'float32')
    for start,x in pieces:voice[start:start+len(x)]+=x
    wavwrite(where/'.speech-only.wav',voice)
    wavwrite(where/'mix.wav',soundtrack(total/FPS,plan,voice) if music else np.tanh(voice*1.13)*.95)
    save(where/'timeline.json',plan)
    def stamp(s):
        t=round(s*1000);return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'
    cues=[p for item in plan for p in item['phrases']]
    (where/'subtitles.srt').write_text('\n'.join(f"{i}\n{stamp(p['in'])} --> {stamp(p['out'])}\n{p['display']}\n" for i,p in enumerate(cues,1)))
    return total
def prepare(where,src,n,voice,rate,order):
    a,b,flags=read_story(src);save(where/'input.json',dict(meta=a,candidates=b,filters=flags))
    (where/'source.txt').write_bytes(src.read_bytes())
    tm=time.monotonic()
    print(f'1/3 · Chọn {min(n,len(b))} trong {len(b)} nhánh hợp lệ. Đã loại {len(flags)} dòng.',flush=True)
    chosen=select(a,b,n,where,order)
    print('   Thứ tự',', '.join(str(b['id']) for b in chosen))
    plan=cards(a,chosen)
    from cards import Cards
    Cards(a,plan)  # catch overflow before starting speech synthesis
    save(where/'meta.json',a)
    print(f'2/3 · Đọc {len(plan)} thẻ với giọng {voice} trên máy.',flush=True)
    tm2=time.monotonic()
    say_all(plan,where,voice)
    tm3=time.monotonic()
    frames=assemble(plan,where,rate)
    save(where/'session.json',dict(audio_prepared_at=datetime.datetime.now().isoformat(),input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),select_s=round(tm2-tm,2),tts_s=round(tm3-tm2,2),audio_s=round(time.monotonic()-tm3,2),voice=voice,tempo=rate,frames=frames,offline=True,post_status='local_only'))
    print(f'   {frames/FPS:.2f} giây · {len(plan)} thẻ · {frames} khung hình.')
    return a,plan
def streambg(movie,frames):
    if not movie:
        from rain import Rain
        bg=Rain()
        for i in range(frames):yield bg.frame(i/FPS)
        return
    import cv2 as cv
    p=Path(movie).expanduser().resolve(strict=True)
    if p.suffix.lower() not in {'.mp4','.mov','.m4v'}:raise ValueError('Nền cần là MP4, MOV hoặc M4V trên máy.')
    cmd=[FF,'-nostdin','-loglevel','error','-threads','2','-stream_loop','-1','-i',str(p),'-an','-vf','fps=30,scale=540:960:force_original_aspect_ratio=increase,crop=540:960,eq=brightness=-0.14:saturation=0.7','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
    proc=sp.Popen(cmd,stdout=sp.PIPE,bufsize=540*960*3*2)
    try:
        for i in range(frames):
            buf=proc.stdout.read(540*960*3)
            if len(buf)!=540*960*3:raise RuntimeError('Không đọc đủ hình nền từ tệp.')
            yield np.frombuffer(buf,'uint8').reshape(960,540,3)
    finally:
        proc.stdout.close()
        if proc.poll() is None:proc.terminate()
        try:proc.wait(timeout=3)
        except sp.TimeoutExpired:proc.kill();proc.wait()
def render(where,meta,plan,movie=None,progress=None):
    from cards import Cards
    import cv2 as cv
    cv.setNumThreads(2)
    frames=plan[-1]['frame_out'];cs=Cards(meta,plan);target=where/'video.mp4'
    if target.exists():raise FileExistsError(f'Đã có {target}. Hãy tạo thư mục mới.')
    started=time.monotonic();print('3/3 · Xuất video dọc kèm lời và nhạc.',flush=True)
    cmd=[FF,'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-framerate',str(FPS),'-i','pipe:0','-i',str(where/'mix.wav'),'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-filter_threads','2','-af',f'loudnorm=I=-15:LRA=8:TP=-1.6,aresample={SR},apad,atrim=end_sample={round(frames*SR/FPS)},asetpts=N/SR/TB','-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-movflags','+faststart','-metadata','title='+meta['TIEU_DE']]
    for enc,settings in [('h264_videotoolbox',['-b:v','5900k','-maxrate','8000k','-realtime','0','-allow_sw','1']),('libx264',['-threads','4','-crf','19','-preset','veryfast'])]:
        output=where/'pending.mp4'
        with (where/f'{enc}.log').open('wb') as log:
            proc=sp.Popen(cmd+['-c:v',enc,'-g','60']+settings+[str(output)],stdin=sp.PIPE,stderr=log)
            try:
                try:
                    for k,bg in enumerate(streambg(movie,frames)):
                        frame=cs.frame(bg,k)
                        proc.stdin.write(memoryview(frame).cast('B'))
                        if k in (int(FPS*1.0),int(frames*.47),frames-10):cv.imwrite(str(where/f'frame-{k:04}.jpg'),frame,[cv.IMWRITE_JPEG_QUALITY,91])
                        if progress and k%100==0:progress(k,frames)
                        if (k+1)%450==0:print(f'   Đã dựng {k+1}/{frames} hình.',flush=True)
                    proc.stdin.close()
                except BrokenPipeError:pass
                code=proc.wait(timeout=120)
                if code==0:break
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=4)
                    except sp.TimeoutExpired:proc.kill();proc.wait()
    else:raise RuntimeError('Hai bộ mã hoá đều lỗi. Xem các tệp .log trong '+str(where))
    elapsed=time.monotonic()-started
    proof=check(output,frames)
    proof['encoder']=enc;proof['render_seconds']=round(elapsed,2);proof['bg']=str(movie) if movie else 'generated-rain'
    save(where/'check.json',proof)
    if not proof['ok']: raise RuntimeError('Cần kiểm tra tệp pending.mp4. Xem check.json.')
    output.rename(target)
    caption=meta['TIEU_DE']+'\n\n'+meta['KET']+'\n\n'+meta['HOI']
    (where/'caption.txt').write_text(caption+'\n',encoding='utf8')
    save(where/'handoff.json',dict(status='LOCAL_PREVIEW_ONLY',uploaded=False,caption='caption.txt',file='video.mp4',source=meta.get('GHI_CHU','Kiểm tra trước khi dùng'),needs_review=['ngữ cảnh, số liệu và tên riêng','quyền với tư liệu và nhạc','giá trị bình luận gốc của kênh','công khai tài trợ, gắn sản phẩm nếu phù hợp','nghe giọng và soát chữ trong vùng giao diện của từng kênh'],platforms=['YouTube Shorts','Facebook Reels','Instagram Reels','TikTok']))
    print(f'   {enc} · {elapsed:.1f} giây dựng · giải mã lại thành công.\n{target}',flush=True)
    return target
def check(video,n):
    res=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]))
    v=next(s for s in res['streams'] if s['codec_type']=='video');a=next(s for s in res['streams'] if s['codec_type']=='audio')
    pr=sp.run([FF,'-v','error','-xerror','-threads','2','-i',str(video),'-map','0:v:0','-map','0:a:0','-f','null','-'],capture_output=True)
    ok=pr.returncode==0 and (v['width'],v['height'],v['codec_name'],v['avg_frame_rate'],v['pix_fmt'],a['codec_name'])==(1080,1920,'h264','30/1','yuv420p','aac') and int(v['nb_frames'])==n and abs(float(a['duration'])-float(v['duration']))<.035
    return dict(ok=ok,video=[v['width'],v['height'],v['codec_name'],v['avg_frame_rate'],v['pix_fmt']],frames=int(v['nb_frames']),audio=[a['codec_name'],a['sample_rate'],a['channels']],video_s=float(v['duration']),audio_s=float(a['duration']),av_delta_s=round(abs(float(v['duration'])-float(a['duration'])),5),decode_returncode=pr.returncode,decode_error=pr.stderr.decode(errors='replace')[:480],size_bytes=video.stat().st_size)
def main():
    parser=argparse.ArgumentParser(description='Dựng bản thử dọc từ tệp văn bản trên máy. Không có tính năng đăng bài.')
    parser.add_argument('source',nargs='?',type=Path,default=ROOT/'DAU-VAO.txt')
    parser.add_argument('--images',type=Path,help='Thư mục ảnh 00, 01, 01-1, 02… Mỗi ảnh chứa một thẻ.')
    parser.add_argument('--json',type=Path,help='Nguồn bài và trả lời JSON có trường post, replies. Xem examples.')
    parser.add_argument('--import-only',action='store_true',help='Dừng sau khi nhập nguồn để soát chữ.')
    parser.add_argument('--count',type=int,choices=range(1,9),default=5)
    parser.add_argument('--order',choices=['balanced','local','source','likes'],default='balanced')
    parser.add_argument('--voice',choices=['Trúc Ly','Thiện Minh','Mỹ Duyên','Quang Sơn','Ngọc Trân','Adam'],default='Trúc Ly')
    parser.add_argument('--speed',type=float,default=1.075)
    parser.add_argument('--background',type=Path)
    parser.add_argument('--audio-only',action='store_true')
    parser.add_argument('--resume',type=Path,help='Chỉ xuất hình cho một thư mục có timeline.json và mix.wav, chưa có video.mp4.')
    parser.add_argument('--reveal',action='store_true')
    args=parser.parse_args()
    if not .85<=args.speed<=1.35:parser.error('Tốc độ phải trong khoảng 0.85 đến 1.35.')
    start=time.monotonic()
    out=ROOT/'output';out.mkdir(exist_ok=True)
    lock=(out/'.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Một lượt dựng trong thư mục này vẫn đang chạy.')
    if args.resume:
        folder=args.resume.resolve()
        if not folder.is_relative_to(out.resolve()):raise ValueError('Thư mục này nằm ngoài output.')
        meta=json.loads((folder/'meta.json').read_text());plan=json.loads((folder/'timeline.json').read_text())
    else:
        folder=out/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(exist_ok=False)
        print('Thư mục kết quả',folder)
        src=args.source
        if args.images and args.json:parser.error('Chỉ dùng một nguồn mỗi lần.')
        if args.images or args.json:
            from read_cards import get_images, plain_story, json_story
            if args.images:
                print('Đang đọc ảnh trên Mac.')
                rows=get_images(args.images.resolve(),folder,use_likes=args.order=='likes')
                src=plain_story(rows,folder,args.images.resolve()/'ghi-chu.txt')
                if args.order=='likes':
                    print('Chọn bằng số tim đọc từ ảnh. Cần soát tim-tren-anh.txt trước khi dùng.')
                    lines=src.read_text().splitlines()
                    src.write_text('\n'.join('NGUON | Tim do máy đọc · chưa kiểm tra' if ln.startswith('NGUON |') else ln for ln in lines)+'\n')
            else:
                src=json_story(args.json.resolve(),folder,prefer_likes=args.order=='likes')
            print('Đã nhập văn bản. Cần kiểm tra nguồn trước khi công bố.',src)
            if args.import_only:
                if args.reveal:sp.run(['/usr/bin/open','-R',str(src)],check=False)
                return
        elif args.import_only:parser.error('--import-only đi kèm --images hoặc --json.')
        meta,plan=prepare(folder,src,args.count,args.voice,args.speed,args.order)
    if not args.audio_only:
        target=render(folder,meta,plan,args.background)
        if args.reveal:sp.run(['/usr/bin/open','-R',str(target)],check=False)
    elapsed=round(time.monotonic()-start,2)
    save(folder/('render-run.json' if args.resume else 'run.json'),dict(elapsed_seconds=elapsed,mode='audio' if args.audio_only else 'video',network_denied=True,uploaded=False))
    print('Tổng thời gian lượt chạy',elapsed,'giây.')
if __name__=='__main__':
    try:main()
    except (RuntimeError,FileNotFoundError,FileExistsError,ValueError) as e:
        sys.exit('Dừng · '+str(e))
