"""Local, blinded paired review. No AI/technical score is counted as a vote."""
from core import *
import secrets, tempfile
from project_pack import inspect_av
RUBRIC=('open','pace','picture','text','ending')
LABELS={'hands':'AI local · giữ tay trong khung','standard':'AI local · khung ban đầu','unaccented':'CapCut · giữ khung','punch':'CapCut · nhấn hình theo Qwen','local':'AI local','capcut':'AI local + CapCut','variant':'AI local · kiểu chữ khác','trained':'AI local · Qwen đã học lấy khung','original':'AI local · khung gốc'}
VERSIONS={'hands':'Giữ thao tác tay trong khung','punch':'Hai bản CapCut · cắt cận','capcut':'Local và CapCut','variant':'Hai kiểu phụ đề local','training':'Trước và sau tinh chỉnh'}
def audio_piece(path,at,span=2.6):
    import numpy as np
    return np.frombuffer(command(['ffmpeg','-nostdin','-v','error','-ss',str(at),'-i',path,'-t',str(span),'-vn','-ac','1','-ar','12000','-f','f32le','pipe:1'],timeout=30).stdout,'<f4').astype(float)
def sync(a,b):
    import numpy as np
    if len(a)<5500 or len(b)<5500 or min(np.std(a),np.std(b))<.001:return None
    n=1<<(len(a)+len(b)-1).bit_length()
    z=np.fft.irfft(np.fft.rfft(b,n)*np.conj(np.fft.rfft(a,n)),n);i=int(np.argmax(z))
    return dict(ms=round(1000*(i if i<n//2 else i-n)/12000,2),similarity=round(float(z[i]/max(1e-10,np.sqrt((a@a)*(b@b)))),4))
def video_sample(path,t):
    import numpy as np
    r=command(['ffmpeg','-nostdin','-v','error','-ss',str(t),'-threads','2','-i',path,'-vf','scale=84:150:flags=area,format=gray','-frames:v','1','-pix_fmt','gray','-f','rawvideo','pipe:1'],timeout=30)
    if len(r.stdout)!=84*150:return None
    return np.frombuffer(r.stdout,np.uint8).reshape(150,84).astype(float)
def check_pair(a,b):
    import numpy as np
    x,y=inspect_av(a),inspect_av(b)
    if min(y['video_s'],x['video_s'])<3 or max(x['video_s'],y['video_s'])>187:raise Problem('Độ dài mỗi bản phải từ 3 đến 187 giây.')
    if abs(y['width']/y['height']-9/16)>.035:raise Problem('Chọn bản video dọc 9∶16 để so sánh.')
    d=min(x['video_s'],y['video_s'])
    delta=round(1000*abs(y['video_s']-x['video_s']),1)
    if delta>max(2800,d*200):raise Problem('Hai bản khác nhau quá nhiều về độ dài. Chọn đúng video xuất từ cùng lời kể.')
    lag=[];diff=[];images=[]
    for j in range(5):
        t=round((d-2.75)*(.035+.23*j),3);m=sync(audio_piece(a,t),audio_piece(b,t))
        if m:lag.append(m)
        for f in [t+.32,t+1.68]:
            frame1=video_sample(a,f);frame2=video_sample(b,f)
            if frame1 is None or frame2 is None:continue
            pix=np.abs(frame1-frame2);diff.append(round(float(pix[48:99,5:-5].mean()),2))
            images.append(round(float(pix.mean()),3))
        step(60+6*j,'So độ khớp hình và lời · '+str(j+1)+'/5')
    if not diff or max(images)<.025:raise Problem('Không thấy khác biệt giữa hai bản. Chọn tệp đã được dựng lại.')
    points=[q for q in lag if q['similarity']>.53]
    stable=len(points)>=3 and max(abs(q['ms']) for q in points)<=85 and delta<=180
    if not points and np.median(diff)>19:raise Problem('Hình và tiếng đều khác bản gốc. Chọn đúng tệp xuất của bản này.')
    return dict(audioSamples=len(lag),audioMatches=len(points),maxDelayMs=max((abs(v['ms']) for v in points),default=None),aligned=stable,
            durationDeltaMs=delta,duration=round(d,3),imageSamples=len(diff),imageMedian=round(float(np.median(diff)),2),
            sameShots=bool(np.median(diff)<9 and sum(i<13 for i in diff)>=int(len(diff)*.75)),log=lag)
def root_for(job):
    root=job/'So-sanh'
    if root.is_symlink():raise Problem('Thư mục so sánh không hợp lệ.')
    return root
def validate_pair(job,pair):
    if not isinstance(pair,str) or not re.fullmatch('[0-9a-f]{16}',pair):raise Problem('Mã cặp chưa hợp lệ.')
    p=root_for(job)/pair
    if p.is_symlink() or not p.is_dir():raise Problem('Không tìm thấy cặp so sánh.')
    d=read(p/'review.json',{})
    if d.get('job')!=job.name or d.get('id')!=pair or d.get('type') not in VERSIONS:raise Problem('Không đọc được kết quả so sánh.')
    if any(not (p/f'{letter}.mp4').is_file() or (p/f'{letter}.mp4').is_symlink() for letter in 'AB'):raise Problem('Tệp so sánh đã được di chuyển.')
    return p,d
def public(d):
    v=d['metrics']
    out={k:d[k] for k in ('job','id','at','type','title','group')}
    focus=d.get('scope','') if d.get('scope') in ('Chữ','Chữ và hình','Cắt cận') else ''
    out.update(scope=focus,name=VERSIONS[d['type']]+(' · '+focus if focus and d['type']=='capcut' else ''),stats={k:v[k] for k in ('duration','durationDeltaMs','maxDelayMs','aligned','sameShots','audioMatches','audioSamples','imageSamples')},voted=bool(d.get('vote')))
    if d.get('vote'):
        out['labels']={k:LABELS[t['engine']] for k,t in d['variants'].items()};out['vote']=d['vote'];out['audit']=d.get('audit','')
    return out
def pairs(job):
    root=root_for(job);items=[]
    for p in root.glob('????????????????'):
        try:_,d=validate_pair(job,p.name);items.append(d)
        except (OSError,Problem,KeyError):continue
    return sorted(items,key=lambda d:d['at'],reverse=True)
LEGACY_RETURN='ban-doi-chieu.mp4'
RETURN_PATTERN=re.compile(r'capcut-(chu|hinh|the)-[0-9a-f]{8}\.mp4')
def returned_video(job,checked=False,name=LEGACY_RETURN):
    # Only our slots and the original manual filename are eligible. Never
    # accept a path, the input picture track, or an arbitrary MP4 in a folder.
    if not isinstance(name,str) or (name!=LEGACY_RETURN and not RETURN_PATTERN.fullmatch(name)):return None
    folder=job/'CapCut';p=folder/name;manifest=folder/'dung.json'
    if (folder.is_symlink() or manifest.is_symlink() or not manifest.is_file() or p.is_symlink()
            or not p.is_file() or p.resolve().parent!=folder.resolve()):return None
    v=p.stat()
    if v.st_size<32000 or v.st_size>1_500_000_000 or time.time()-v.st_mtime<2:return None
    if checked:
        meta=read(manifest,{})
        if not isinstance(meta,dict) or meta.get('originalHash')!=file_sha(job/'video.mp4'):raise Problem('Bản CapCut không còn khớp bản gốc.')
        if name!=LEGACY_RETURN and (meta.get('version')!=1 or meta.get('job')!=job.name):
            raise Problem('Gói đối chiếu không thuộc video này.')
    return p

def requested_scope(job,name):
    # A requested comparison is not proof of how the other file was made.
    m=RETURN_PATTERN.fullmatch(name)
    if not m or m[1]=='the':return ''
    folder=job/'CapCut';d=read(folder/'dung.json',{})
    if (not isinstance(d,dict) or d.get('job')!=job.name or d.get('embeddedCards') is not False
        or d.get('visual')!='hinh-sach.mp4'):return ''
    if m[1]=='chu':return 'Chữ'
    path=folder/'chi-dao.json'
    if path.is_symlink() or not path.is_file() or path.stat().st_size>32000:return ''
    plan=read(path,{})
    if (not isinstance(plan,dict) or plan.get('job')!=job.name or plan.get('version')!=1 or
        not d.get('cleanHash') or plan.get('cleanHash')!=d.get('cleanHash') or
        not isinstance(plan.get('events'),list) or not 1<=len(plan['events'])<=8):return ''
    return 'Chữ và hình'

def return_stamp(path):
    s=path.stat()
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def awaiting(job,current):
    folder=job/'CapCut'
    if folder.is_symlink() or not folder.is_dir():return []
    hashes=set();stamps=set()
    for pair in current:
        for side in pair.get('variants',{}).values():
            hashes.add(side.get('sha'))
            stamp=side.get('returnStamp')
            if isinstance(stamp,list) and len(stamp)==5 and all(type(v) is int for v in stamp):stamps.add(tuple(stamp))
    available={}
    for f in folder.iterdir():
        try:
            p=returned_video(job,name=f.name)
            if not p:continue
            stamp=return_stamp(p)
            if tuple(stamp) in stamps:continue
            digest=file_sha(p)
            if digest in hashes or stamp!=return_stamp(p):continue
            item=(stamp[3],p.name)
            if digest not in available or item<available[digest]:available[digest]=item
        except OSError:continue
    if not available:return []
    title=read(job/'story.json',{}).get('title',job.name)
    return [dict(job=job.name,title=title,returnName=name) for _,name in sorted(available.values())]
def source_signature(job):
    b=read(job/'sources.json',{})
    digests=sorted(set(v.get('sha256') for v in b.get('assets',[]) if re.fullmatch('[0-9a-f]{64}',v.get('sha256') or '')))
    if digests:return key(digests)
    return key(b.get('topic',{}).get('id') or job.name)
def empty_score():
    return dict(count=0,wins={},ties=0,criteria={},projects=set(),sources=set())
def add_vote(total,row,vote,ident):
    total['count']+=1;total['projects'].add(row['job']);total['sources'].add(ident)
    for k,pick in vote.get('ratings',{}).items():
        if k not in RUBRIC or pick not in ('A','B','tie'):continue
        bucket=total['criteria'].setdefault(k,{})
        label=row['labels'][pick] if pick!='tie' else 'Ngang'
        bucket[label]=bucket.get(label,0)+1
    if vote['choice']=='tie':total['ties']+=1
    else:
        engine=row['labels'][vote['choice']];total['wins'][engine]=total['wins'].get(engine,0)+1
def library():
    pending=[];allrows=[];totals={k:empty_score() for k in VERSIONS};breakdown={}
    for job in LIB.glob('????????-??????-????'):
        if job.is_symlink() or not job.is_dir():continue
        current=pairs(job)
        try:
            pending.extend(awaiting(job,current))
        except OSError:pass
        for v in current:
            row=public(v);allrows.append(row);vote=v.get('vote',{})
            if not vote:continue
            ident=source_signature(job)
            add_vote(totals[v['type']],row,vote,ident)
            if v['type']=='capcut':
                scope=row['scope'] or 'Tự nhập'
                add_vote(breakdown.setdefault(scope,empty_score()),row,vote,ident)
    for total in [*totals.values(),*breakdown.values()]:
        for k in ('projects','sources'):total[k]=len(total[k])
    totals['capcut']['byScope']=breakdown
    return dict(pairs=sorted(allrows,key=lambda r:(r['voted'], -datetime.fromisoformat(r['at']).timestamp())),totals=totals,pending=pending)
def votes(job,req):
    p,d=validate_pair(job,req.get('pair'));item=req.get('ratings') or {}
    if req.get('action')=='unvote':
        d.pop('vote',None)
    else:
        if d.get('vote'):raise Problem('Cặp này đã chấm. Muốn đổi kết quả, hãy chọn bỏ phiếu cũ.')
        if not isinstance(item,dict) or req.get('choice') not in ('A','B','tie'):raise Problem('Chọn A, B hoặc ngang nhau.')
        if any(k not in RUBRIC or v not in ('A','B','tie') for k,v in item.items()):raise Problem('Phiếu chấm không hợp lệ.')
        d['vote']=dict(choice=req['choice'],ratings=item,note=plain(req.get('note'),320),learn=bool(req.get('learn')),at=now())
    write(p/'review.json',d);return public(d)
def taste(group):
    # Only explicit use-for-next-cut votes. Don't infer a local style from CapCut,
    # transfer tastes across formats, or turn a tie into a win.
    c={}
    for f in LIB.glob('????????-??????-????/So-sanh/????????????????/review.json'):
        if f.is_symlink():continue
        d=read(f,{});v=d.get('vote',{})
        if d.get('type')!='variant' or d.get('group')!=group or not v.get('learn'):continue
        side=v.get('ratings',{}).get('text',v.get('choice'))
        if side not in ('A','B'):continue
        st=d.get('variants',{}).get(side,{}).get('style')
        if st in ('yellow','clean','cinema','comic'):c[st]=c.get(st,0)+1
    best=sorted(c,key=c.get,reverse=True)
    return best[0] if best and (len(best)==1 or c[best[0]]>c[best[1]]) else ''
def make(job,other,kind,otherStyle='',audit='',baseline=None,*,first_path=None,scope=''):
    from cut import resolve_style,group_key
    a=job/'video.mp4' if first_path is None else Path(first_path);b=Path(other)
    if first_path is not None and kind!='punch':raise Problem('Chỉ một phép so hai bản cùng hậu kỳ mới dùng cặp tệp ngoài.')
    if kind not in VERSIONS or not read(job/'check.json',{}).get('ok'):raise Problem('Cần một video gốc đã kiểm tra.')
    if a.is_symlink() or not b.is_file() or b.is_symlink():raise Problem('Tệp không hợp lệ.')
    incoming=return_stamp(b) if kind=='capcut' and b.parent==job/'CapCut' else None
    ah=file_sha(a);bh=file_sha(b)
    if ah==bh:raise Problem('Hai tệp giống hệt nhau.')
    for existing in pairs(job):
        if {ah,bh}=={v['sha'] for v in existing['variants'].values()}:return public(existing)
    if shutil.disk_usage(job).free<a.stat().st_size+b.stat().st_size+350_000_000:raise Problem('Thiếu dung lượng SSD cho hai bản.')
    root=root_for(job);root.mkdir(exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.compare-',dir=root));pair=secrets.token_hex(8)
    try:
        bundle=read(job/'sources.json');opts=read(job/'options.json');story=read(job/'story.json')
        style=read(job/'look.json',{}).get('style') or resolve_style(bundle,opts)
        order=['A','B'] if secrets.randbits(1) else ['B','A']
        vs=[dict(engine=baseline or 'local',sha=ah,style=style),dict(engine=('standard' if kind=='hands' and baseline=='hands' else kind) if kind!='training' else ('trained' if baseline=='original' else 'original'),sha=bh,style=otherStyle)]
        if kind in ('capcut','punch'):
            step(15,'Kiểm tra tệp CapCut từ đầu đến cuối')
            probe=inspect_av(b)
            if not 3<=probe['video_s']<=187 or max(probe['width'],probe['height'])>4096:raise Problem('Chọn bản dọc dưới 3 phút 7 giây, tối đa 4K.')
            command(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',b,'-map','0:v:0','-map','0:a:0','-f','null','-'],timeout=225)
        for letter,media,identity in zip(order,[a,b],vs):
            dst=temp/(letter+'.mp4')
            # Preserve the originals. Use the same neutral filenames for either assignment.
            if media.suffix.lower()=='.mp4':shutil.copyfile(media,dst)
            else:command(['ffmpeg','-nostdin','-v','error','-i',media,'-map','0:v:0','-map','0:a:0','-c:v','libx264','-preset','fast','-crf','17','-threads','3','-c:a','aac','-b:a','192k','-map_metadata','-1',dst],timeout=460)
            identity['reviewHash']=file_sha(dst)
            if media.suffix.lower()=='.mp4' and identity['reviewHash']!=identity['sha']:
                raise Problem('Tệp vừa thay đổi. Chờ xuất xong rồi thử lại.')
            if media==b and incoming is not None:
                if incoming!=return_stamp(media):raise Problem('Tệp trả về vừa thay đổi. Hãy thử lại sau khi tải xong.')
                identity['returnStamp']=incoming
        metrics=check_pair(temp/'A.mp4',temp/'B.mp4')
        if kind=='capcut' and (not metrics['aligned'] or (scope=='Chữ' and not metrics['sameShots'])):
            scope=''
        d=dict(job=job.name,id=pair,title=story['title'],type=kind,at=now(),group=group_key(bundle),variants=dict(zip(order,vs)),metrics=metrics,scope=scope,audit=audit or ('Tệp MP4 do người dùng chọn là bản CapCut.' if kind=='capcut' else 'Đã dùng cùng nguồn và âm thanh trên máy.'))
        write(temp/'review.json',d);temp.rename(root/pair)
        step(100,'Đã giấu tên và xáo thứ tự hai bản')
        return public(d)
    except BaseException:
        shutil.rmtree(temp,ignore_errors=True);raise
def new(job,req):
    with runlock():
        if req.get('returned') is True:
            p=returned_video(job,checked=True,name=req.get('returnName',LEGACY_RETURN))
            if not p:raise Problem('Chưa thấy tệp trả về hoàn chỉnh trong gói CapCut.')
            return make(job,p,'capcut',scope=requested_scope(job,p.name),audit='Đã đối chiếu bản gốc. Phạm vi thử lấy từ yêu cầu trong gói nếu có. Nguồn trình dựng do người xuất xác nhận.')
        files=req.get('files',[])
        if len(files)!=1:raise Problem('Hãy chọn đúng một video CapCut để đối chiếu.')
        b=assert_local_media(files[0])
        if b.suffix.lower() not in ('.mp4','.mov','.m4v'):raise Problem('Chọn MP4, MOV hoặc M4V.')
        return make(job,b,'capcut')
def alternate(job,req):
    """Render one variable at a time. Never resynthesise or change the voice."""
    from cut import render_story,resolve_style,group_key
    from resources import shared_machine
    from decision import advise
    from project_pack import ensure_source
    bundle=read(job/'sources.json');script=read(job/'story.json');tl=read(job/'timeline.json')
    if not tl or not script or not (job/'edit.json').exists() or bundle['kind']=='threads':raise Problem('Chọn một bản kể chuyện đã xuất video. Thẻ Threads có thể so với MP4 nhập ngoài.')
    o=read(job/'options.json');c=read(job/'look.json',{})
    original=c.get('style') or resolve_style(bundle,o)
    o['style']=original
    hands=req.get('mode')=='hands'
    if hands and o['framing']!='auto':raise Problem('Cần bản dựng tự cân khung để so thao tác tay.')
    training=req.get('mode')=='training';used=bool(c.get('training'))
    if training and (o['framing']!='auto' or bundle['kind']=='comic' or not (job/'observations.json').exists()):raise Problem('Cần video có cảnh đã xem bằng AI và bật tự cân khung.')
    if training:o['coach']=not used
    elif not hands:
        style=req.get('style')
        if style not in ('clean','yellow','cinema','comic') or style==original:style='clean' if original=='yellow' else 'yellow'
        o['style']=style
    with runlock(),shared_machine(job,timeout=360) as fd,tempfile.TemporaryDirectory(prefix='.ab-',dir=job) as q:
        prev=os.environ.get('CADUOI_ML_LOCK');os.environ['CADUOI_ML_LOCK']=str(fd)
        try:
            ensure_source(bundle);dst=Path(q)
            for name in ('mix.wav','shots.json','observations.json','camera.json','voice-info.json'):
                if (job/name).is_file():shutil.copyfile(job/name,dst/name)
            if training and not o['coach']:
                write(dst/'camera.json',dict(applied=False,source='geometry',omit=read(job/'camera.json',{}).get('omit',[])))
            if training and o['coach']:
                if not advise(dst,bundle,o).get('applied'):raise Problem('Chưa chạy được bản tinh chỉnh. Đợi máy đủ RAM rồi thử lại.')
            if training:
                from cut import edit_list
                old=read(job/'edit.json')
                alt=edit_list(dst,script,tl,bundle,o,locked=old)
                keys=('framed','tracking','cinemaCrop','cropHeight','insetText','captionEdge','accents')
                if all(all(a.get(k)==b.get(k) for k in keys) for a,b in zip(old,alt)):
                    raise Problem('Hai cách chọn khung cho kết quả giống nhau ở video này. Thử một phim có cả cảnh rộng lẫn chi tiết.')
            if hands:
                from hand_guard import pair
                step(9,'Đối chiếu vị trí tay trên cùng từng đoạn gốc')
                protected,alt=pair(read(job/'edit.json'),bundle,o,[x.get('text','') for x in script['beats']])
            if not training and not hands:
                # Keep both the shot list and all camera moves from the original.
                alt=read(job/'edit.json')
            render_story(dst,script,tl,bundle,o,reuse_cuts=alt)
            if hands:
                x=make(job,dst/'video.mp4','hands',original,baseline='hands' if protected else 'standard',
                       audit='Kiểm tra vị trí hai tay bằng Apple Vision, giữ đoạn phim gốc, lời đọc, nhạc và mốc cắt. Khung rộng hơn có thể làm chủ thể nhỏ đi.')
                p,d=validate_pair(job,x['id'])
                write(p/'alternate-cuts.json',alt)
                return x
            x=make(job,dst/'video.mp4','training' if training else 'variant',o['style'],baseline=('trained' if used else 'original') if training else None,
                   audit='Chỉ đổi cách cân khung. Giữ cùng nguồn, mốc hình, chữ và tiếng.' if training else 'Cùng cảnh, giọng và mốc cắt. Chỉ đổi kiểu chữ.')
            if training:
                p,d=validate_pair(job,x['id'])
                write(p/'alternate-camera.json',read(dst/'camera.json',{}));write(p/'alternate-cuts.json',read(dst/'edit.json',[]))
            return x
        finally:
            if prev is None:os.environ.pop('CADUOI_ML_LOCK',None)
            else:os.environ['CADUOI_ML_LOCK']=prev
