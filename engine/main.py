#!/usr/bin/env python3
"""JSON event protocol for the macOS host and the local command line."""
from __future__ import annotations
from core import *
if os.getenv("CADUOI_HOST")=="1" and os.getpgrp()!=os.getpid():
    try:os.setsid()
    except OSError:pass
sys.path.insert(0,str(HERE/'src'))
from pathlib import Path
import traceback,base64
import acquire,scout
from writer import available as large_available
from resources import shared_machine,summary,sample,load_hint
def jpeg(p):
    try:
        if p.is_symlink() or not p.is_file() or p.stat().st_size>400_000:return ''
        return 'data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
    except OSError:return ''
def describe(p,full=False,thumbnail=True):
    m=read(p/'status.json',{});b=read(p/'sources.json',{});s=read(p/'story.json',{})
    if not all(isinstance(d,dict) for d in (m,b,s)):return None
    if not m:return None
    q=read(p/'check.json',{});video=bool((p/'video.mp4').is_file() and q.get('ok'))
    state=m.get('status','error')
    if state=='running':
        pid=m.get('pid');dead=False
        if isinstance(pid,int) and pid>1:
            try:os.kill(pid,0)
            except ProcessLookupError:dead=True
            except PermissionError:pass
        if dead or (not pid and time.time()-(p/'status.json').stat().st_mtime>7200):
            state='error';m['error']='Lượt trước bị gián đoạn. Các bước đã ghi ra SSD vẫn còn.'
    t=b.get('topic',{})
    cover=jpeg(p/'thumbnail.jpg') if thumbnail else ''
    if thumbnail and not cover and (p/'shots.json').is_file():
        shots=read(p/'shots.json',[]);idx=(s.get('beats') or [{}])[0].get('id',1)
        x=next((u for u in shots if u['id']==idx),None)
        if x and re.fullmatch(r'analysis/[vp][0-9]+-[0-9]+\.jpg',x.get('image','')):cover=jpeg(p/x['image'])
    v=dict(id=p.name,title=s.get('title') or t.get('title') or m.get('title','Bản dựng'),topicLabel=plain(t.get('title'),120),edition=plain(s.get('edition'),100),source=t.get('source',''),kind=b.get('kind','story'),topicType=t.get('kind',''),topicId=t.get('id',''),date=m.get('at',''),status='done' if video else state,
           script=bool(s),video=video,cover=cover,seconds=q.get('video_s',0),model=s.get('model',''),error=m.get('error',''),total=len(s.get('beats',[])),edited=bool(s.get('edited')))
    if not full:return v
    from comparison import pairs,public
    from decision import look
    cam=look(p)
    v.update(cameraModel=read(p/'camera.json',{}).get('source',''),durationCheck=read(p/'duration-check.json',{}),narration=read(p/'narrative-summary.json',{}))
    from lessons import category
    from hand_guard import eligible
    v.update(lesson=read(p/'lesson.json',{}),category=category(b),
        handCheck=eligible(b,[x.get('text','') for x in s.get('beats',[])]))
    v.update(screenWords=read(p/'analysis/screen-words.json',{}),timing={k:v for k,v in read(p/'speech-alignment.json',{}).items() if k in ('method','total','matched','adjusted')},checked=read(p/'crosscheck.json',{}),packed=bool((p/'CapCut/dung.json').is_file()),accents=read(p/'CapCut/chi-dao.json',{}).get('events',[]),comparisons=[public(d) for d in pairs(p)],
        alignment=read(p/'alignment.json',{}).get('changed'),look=read(p/'look.json',{}),cameraCount=len(cam),canReframe=bool((p/'observations.json').is_file() and b.get('kind')=='story'),
        guided=s.get('guided',False),noAIDraft=bool(s.get('noAIDraft')),partialAI=bool(s.get('partialAI')),kitchen=bool(b.get('kitchen')),actionStudy=b.get('actionStudy',''),composed=bool(s.get('composed')),writing=s.get('writing',''))
    cap=p/'caption.txt';v.update(path=str(p),caption=cap.read_text()[:12500] if cap.exists() else '',options=read(p/'options.json',{}),warnings=b.get('warnings',[]),method=b.get('method',''),check=q,
        topic=t,references=b.get('references',[]),resources=summary(p),canRetry=bool(b and state not in ('running','done','planned')),
        editorial=read(p/'editorial-check.json',{}),edition=s.get('edition',''),evidence=s.get('evidence',''),commentary=s.get('commentary',''),credits=[{k:item.get(k) for k in ('author','name','license','url','licenseURL','bytes','cache')} for item in b.get('assets',[])],angle=s.get('angle') or '',link=t.get('link',''),fromJob=m.get('fromJob',''))
    lookup={u.get('id'):u for u in read(p/'observations.json',read(p/'shots.json',[]))}
    from script_history import describe as compare_scripts
    v['scriptHistory']=compare_scripts(p,b,s,lookup)
    beats=[];proofs={}
    if b.get('method') in ('recording','photos'):
        from card_evidence import public as public_cards
        proofs=public_cards(p,s.get('beats',[]))
    for z in s.get('beats',[]):
        shot=lookup.get(z['id'],{});img=shot.get('image','')
        beats.append(dict(id=z['id'],kind=z['kind'],text=z['text'],videoSource=shot.get('kind')=='video',passage=plain(z.get('supportText',''),1650),readingNote=plain(z.get('readingNote',''),330),heard=plain(shot.get('heard',''),220),screen=plain(shot.get('screen',''),205),screenAt=shot.get('screenAt'),agreement=shot.get('agreement',0),proof=proofs.get(z['id']),paraphrase=bool(z.get('paraphrase')),likes=z.get('likes'),at=shot.get('at'),image=jpeg(p/img) if re.fullmatch(r'analysis/[vp][0-9]+-[0-9]+\.jpg',img) else '',seen=shot.get('seen',''),source=(b.get('assets') or [{}])[shot.get('asset',0)].get('name','')))
    v['beats']=beats
    return v
def choices_for_job(job):
    from decision import screened
    from fieldnotes import window
    b=read(job/'sources.json',{})
    if b.get('kind')=='threads':return []
    chosen=read(job/'story.json',{})
    valid={x['id'] for x in chosen.get('beats',[])}
    items=[]
    for u in screened(job,read(job/'observations.json',[])):
        if not u.get('usable') and u['id'] not in valid:continue
        if not window(b,u.get('at',0)):continue
        img=u.get('image','')
        if not re.fullmatch(r'analysis/[vp][0-9]+-[0-9]+\.jpg',img):continue
        items.append(dict(id=u['id'],at=u.get('at',0),source=b['assets'][u['asset']]['name'],asset=u['asset'],image=jpeg(job/img),seen=u.get('seen',''),heard=plain(u.get('heard',''),220),screen=plain(u.get('screen',''),205),screenAt=u.get('screenAt'),agreement=u.get('agreement',0),kind=u['kind'],focus=u.get('sharpness')))
    return items
def library(limit=70,*,catalog=False):
    out=[]
    for p in sorted(LIB.glob('????????-??????-????'),reverse=True):
        if p.is_symlink() or not p.is_dir():continue
        if not re.fullmatch(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{4}',p.name):continue
        try:m=describe(p,thumbnail=not catalog or len(out)<3)
        except (OSError,KeyError,IndexError,AttributeError,ValueError,TypeError):continue
        if m:out.append(m)
        if limit and len(out)>=limit:break
    return out

def covers_for_page(names):
    if not isinstance(names,list) or len(names)>20 or any(not isinstance(n,str) for n in names):
        raise Problem('Mỗi trang chỉ lấy tối đa 20 ảnh bìa.')
    images={}
    for name in dict.fromkeys(names):
        try:
            d=describe(validated_job(name))
            if d:images[name]=d['cover']
        except (OSError,Problem,KeyError,IndexError,AttributeError,ValueError,TypeError):continue
    return images

def setup():
    info=check_setup();info['Qwen 9B']=nine_ready();info['Bộ viết Qwen 35B']=large_available()
    from verify_claims import ready
    from alignment import ready as alignment_ready
    from source_speech import ready as turbo_ready
    info['So khớp hình SigLIP 2']=alignment_ready()
    info['Whisper Turbo']=turbo_ready()
    gallery=LIB/'Xem mẫu.html'
    memory=sample();memory['hint']=load_hint(memory)
    return dict(gallery=gallery.is_file() and not gallery.is_symlink(),nli=ready(),checks=info,memory=memory,voices=VOICES,library=str(LIB),cache=str(CACHE),cacheBytes=sum(v.stat().st_size for v in CACHE.iterdir() if v.is_file() and not v.is_symlink()),free=shutil.disk_usage(LIB).free,active=pressure(),version='1.1.0')
def choose(snap,kind,excluded=()):
    recent=library(35,catalog=True)
    used={v.get('topicId') for v in recent if v.get('video') or v.get('script')}
    last=[v.get('topicType') for v in recent if v.get('video') or v.get('script')][:3]
    choices=[]
    for i,x in enumerate(snap['items']):
        k=x['kind']
        if x['id'] in excluded or x['id'] in used:continue
        if k=='threads' and x.get('topicType') in ('meta','headline'):
            if scout.reply_value(x)<0:continue
        if k=='threads' and x['topicType']=='share':
            if scout.reply_value(x)<0:continue
            try:
                if (datetime.now(timezone.utc).date()-datetime.fromisoformat(x['moment']).date()).days>30:continue
            except Exception:continue
        if kind in ('mixed','','all') and k in ('comic','threads'):continue
        # Cross-feed scores are a heuristic for finding a viable production, never shown as measured popularity.
        if k=='ocean':
            desc=x.get('original',{}).get('description','')
            score=42-i*.32+min(16,len(desc)/43)+min(8,2*len(re.findall(r'\b(?:because|actually|both|used to|during|below|center|thought to|unusual|rarely|appears)\b',desc,re.I)))
        elif k=='anime':score=46-i*.12
        elif k=='film' and x.get('topicType')=='studio':score=33+min(14,math.log10(x['allViews']+1)*3.8)
        elif k=='film':
            week=x['week'];month=x.get('month') or week*4;ratio=week*30/max(1,month*7)
            score=26+min(15,math.log10(week+1)*3.2)+min(16,ratio*10)
        elif k in ('food','wild') and x.get('topicType')=='stock':score=20
        elif k in ('food','wild'):score=26+min(15,math.log10(x['week']+1)*2.8)+max(-10,min(22,x['growth']*.30))
        elif k=='threads':score=75-i*.35 if x['topicType']=='meta' else 47-i*.21 if x['topicType']=='headline' else 30-i*.32
        elif k=='vn':score=39-i*.28
        elif k=='comic':score=60-i*.18
        else:score=65
        if k=='threads' and x.get('topicType') in ('meta','headline'):score+=scout.reply_value(x)
        if k=='threads' and x.get('hasReplies'):score+=12
        if k in ('food','wild') and x.get('archiveCount'):score+=12+min(4,x['archiveCount'])
        if k=='wild' and x.get('park'):score+=15
        if k=='food' and x.get('kitchen'):score+=17
        if k in ('food','wild') and x.get('actionStudy'):score+=17
        if kind in ('mixed','all',''):
            if k=='film':score+=14
            if k=='wild' and __import__('ocean').term_for(x.get('query','')):score+=11
            if k in last:score-=24
        choices.append((score,i,x))
    return [x for _,_,x in sorted(choices,key=lambda a:(-a[0],a[1]))]
def source(req,job,o,token):
    action=req['action'];kind=req.get('kind','mixed')
    if action=='local':return acquire.local(req,o,job)
    if action=='link':
        link=scout.thread_link(req.get('url',''))
        t=scout.topic('threads',o['topic'] or 'Bài công khai trên Threads','Threads','Bài mở công khai',link,topicType='url')
        step(7,'Đang đọc bài Threads công khai');return acquire.get_thread(t)
    if action=='topic':items=[scout.resolve_topic(req.get('topicId'))]
    elif action=='query':
        query=plain(req.get('keyword') or o.get('topic'),90)
        if not query:raise Problem('Nhập tên chủ đề để tìm tư liệu.')
        items=scout.collected('search',query)
    elif action=='auto':
        if kind=='threads' and o.get('requireReplies') and not token:
            raise Problem('Đang bật yêu cầu phản hồi thật. Để tự tìm, hãy nhập quyền API ở Thiết lập. Hoặc vào Dựng từ nguồn và dùng bản quay, ảnh hay JSON có phản hồi.')
        step(2,'Đọc các bảng xếp hạng và số liệu gần đây')
        snap=scout.scan(kind,plain(req.get('keyword'),75),token)
        write(job/'radar.json',snap);ranked=choose(snap,kind);items=ranked[:8]
        if kind in ('wild','food'):
            # Keep a few independent repositories behind the front page so one
            # rate-limited or already used source doesn't halt a batch.
            extra=[x for x in ranked[8:] if x.get('park') or x.get('archiveCount') or x.get('actionStudy') or x.get('kitchen')]
            items+=[x for x in extra if x.get('park')][:3]+[x for x in extra if not x.get('park')][:4]
        if not items:
            if kind=='threads':
                from net import hold
                if not token:hold('https://news.google.com/')
                raise Problem('Chưa có bài mới đủ ngữ cảnh cho lượt tự động. Chọn một bài, đổi từ khóa hoặc nhập bản ghi có phản hồi.')
            raise Problem('Các đề tài đủ điều kiện đều đã có bản dựng. Chọn đề tài cụ thể hoặc đổi nguồn.')
    else:raise Problem('Lệnh tạo video chưa được hỗ trợ.')
    attempts=[];recent_media=set()
    if action=='auto':
        for entry in library(36,catalog=True):
            if entry.get('video') or entry.get('status')=='planned':
                previous=read(LIB/entry['id']/'sources.json',{})
                recent_media.update(x.get('sha256') for x in previous.get('assets',[]) if x.get('sha256') and not x.get('local'))
    for i,t in enumerate(items):
        step(6,f'Tìm tư liệu · {t["title"]}',topicId=t['id'])
        try:
            b=acquire.acquire(t,dict(o,autoStock=action=='auto'),token)
            if action=='auto' and kind=='threads' and o.get('requireReplies') and not b.get('discussion',{}).get('replies'):
                raise Problem('Chưa đọc được phản hồi thật cho bài này. Hãy kiểm tra quyền Meta hoặc nhập ảnh và JSON.')
            if b.get('kind')!='threads' and not b.get('assets'):raise Problem('Không có tư liệu tương ứng.')
            if action=='auto' and b.get('kind')!='threads':
                from runtime_length import short_source
                if short_source(b):raise Problem('Thiếu tư liệu cho một phút kể chuyện. Chuyển sang đề tài khác.')
            if recent_media and b.get('assets') and all(x.get('sha256') in recent_media for x in b['assets']):
                raise Problem('Đã dùng đúng tư liệu này trong một bản gần đây.')
            write(job/'acquisition.json',dict(at=now(),selected=t,rejected=attempts))
            return b
        except (OSError,ValueError,KeyError,Problem,sp.TimeoutExpired) as e:
            attempts.append(dict(id=t['id'],title=t['title'],reason=plain(e,235)))
            write(job/'acquisition.json',dict(at=now(),rejected=attempts))
            if len(items)==1:raise
            step(8,'Bỏ qua '+plain(t['title'],48)+' · '+plain(e,105))
    raise Problem('Đã kiểm tra '+str(len(items))+' chủ đề, chưa có đủ nguồn sử dụng được. '+attempts[-1]['reason'][:166])
def copies(old,job,req,o):
    b=read(old/'sources.json',{});s=read(old/'story.json')
    retry=req['action']=='retry'
    if not s and not retry:raise Problem('Bản cũ chưa có kịch bản để sửa.')
    if not b:raise Problem('Không tìm thấy thông tin nguồn gốc.')
    for item in b.get('assets',[]):
        p=Path(item['path'])
        if not p.is_file():raise Problem('Cần tệp gốc để dựng lại · '+item['name'])
        if (p.stat().st_size!=item.get('bytes') or file_sha(p)!=item.get('sha256')):raise Problem('Tệp gốc đã thay đổi. Hãy tạo dự án mới từ tệp hiện tại.')
    for name in ('shots.json','observations.json','ai-original.json','editorial-script.json','source.txt','candidates-source.json','selection.json','model-votes.json','ocr.jsonl','the-nguon.json','outline.json','editor-notes.json','lesson.json','camera.json','slates.json','reading.json','alignment.json','post-audit.json','film-review.json','editorial-check.json','ocr-body.json','source-map.json','soat-chu.txt','tim-tren-anh.txt','passages.json','sequence.json','acquisition.json'):
        if retry and name not in ('shots.json','observations.json','acquisition.json'):continue
        if retry and name in ('shots.json','observations.json'):
            prior=read(old/'options.json',{})
            if prior.get('seconds',0)<60 or o.get('seconds',0)>prior.get('seconds',0)+15:continue
            if name=='observations.json' and not all(x.get('observer') in ('vlm4','vlm9') for x in read(old/name,[])):continue
        if not retry and name=='camera.json':
            from decision import ROOT
            if read(old/name,{}).get('adapterHash')!=read(ROOT/'result.json',{}).get('adapterHash'):continue
        if (old/name).is_file():shutil.copy2(old/name,job/name)
    if (old/'analysis').is_dir() and (job/'shots.json').exists():shutil.copytree(old/'analysis',job/'analysis',ignore=shutil.ignore_patterns('.scan-*','*.wav'),symlinks=False)
    if retry:
        b['warnings']=[w for w in b.get('warnings',[]) if not w.startswith(('Cần duyệt trước khi xuất.','Đã sửa bản có cảnh báo.', 'Lượt viết 35B','Chưa có lời kết riêng.', 'Lời kết là nhận xét','Lời kể ngắn.'))]
        if (old/'decisions').is_dir():
            for path in (old/'decisions').glob('view-*.json'):
                if path.is_file() and not path.is_symlink():
                    (job/'decisions').mkdir(exist_ok=True);shutil.copy2(path,job/'decisions'/path.name)
        return b
    if b.get('method') in ('recording','photos'):
        from card_evidence import keep
        keep(job,s['beats'],read(job/'ocr-body.json',[]),old=old)
    write(job/'base-script.json',s);write(job/'edits.json',req.get('edits',dict(title=s['title'],beats=s['beats'])))
    return b
def worker(job):
    with shared_machine(job) as lockfd, (job/'worker.log').open('wb') as log:
        args=OFFLINE+[str(R/'.venv/bin/python'),'-B','-s','-u',str(HERE/'work.py'),str(job)]
        p=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=log,cwd=HERE,pass_fds=(lockfd,),env={**os.environ,'CADUOI_ML_LOCK':str(lockfd)})
        reason=None
        for line in p.stdout:
            try:v=json.loads(line)
            except ValueError:log.write(line);continue
            if v.get('event')=='failure':reason=v.get('message','');continue
            if v.get('event') in ('progress','script'):print(line.decode().strip(),flush=True)
        if p.wait()!=0:raise Problem(reason or 'Bộ dựng trên Mac đã dừng. Xem worker.log trong thư mục kết quả.')
def create(req):
    token=req.pop('token','') or ''
    with runlock():
        prev=validated_job(req.get('job')) if req['action'] in ('revise','retry') else None
        options={**(read(prev/'options.json',{}) if prev else {}),**req.get('options',{})}
        if req['action']=='revise' and 'planOnly' not in req.get('options',{}):options['planOnly']=False
        o=safe_options(options);o['writer']=options.get('writer') if options.get('writer') in ('fast','large','auto','quality') else 'auto'
        job=project();m=dict(at=now(),pid=os.getpid(),status='running',title=o.get('topic') or 'Đang tìm nội dung',fromJob=prev.name if prev else '',appVersion='1.1.0')
        write(job/'status.json',m);write(job/'options.json',o)
        emit('job',id=job.name)
        try:
            if prev:b=copies(prev,job,req,o)
            else:b=source(req,job,o,token)
            del token
            if req['action']!='revise' and b.get('method')=='film':
                from movie_essay import attach
                attach(b)
            if b['kind']=='threads' and req.get('background'):
                bg=assert_local_media(req['background'])
                if bg.suffix.lower() not in ('.mp4','.mov','.m4v'):raise Problem('Nền Threads cần MP4, M4V hoặc MOV.')
                b['background']=str(bg)
            from lessons import attach
            attach(job,b,o,req['action'])
            write(job/'sources.json',b);m.update(title=b['topic']['title']);write(job/'status.json',m)
            step(17,'Đã chọn nguồn · '+b['topic']['title'],assets=len(b.get('assets',[])),kind=b['kind'])
            try:worker(job)
            finally:write(job/'resources.json',summary(job))
            state='review' if (job/'review-needed.json').is_file() else 'planned' if o['planOnly'] else 'done'
            if not (job/'story.json').is_file() or (state=='done' and not (job/'video.mp4').is_file()):raise Problem('Thiếu đầu ra cuối cùng của lượt dựng.')
            m.update(status=state,finishedAt=now());write(job/'status.json',m)
            step(100,'Có lời cần duyệt, đã giữ bản nháp' if state=='review' else 'Đã lưu kịch bản' if o['planOnly'] else 'Đã xuất video và kiểm tra xong')
            return describe(job,True)
        except BaseException as e:
            m.update(status='error',error=plain(e,400));write(job/'status.json',m)
            raise
def dispatch(req):
    dirs()
    if not isinstance(req,dict):raise Problem('Yêu cầu cần ở dạng JSON.')
    a=req.get('action')
    if a in ('lessons','saveLesson'):
        from lessons import options
        return options(req)
    if a=='study':
        from rhythm import remember
        return remember(req)
    if a=='setup':
        from rhythm import profiles
        from decision import readiness
        return {**setup(),'rhythms':profiles(),'coach':readiness(),'training':read(HERE/'coach/result.json',{}),'transfer':read(HERE/'coach/transfer.json',{}),'field':{k:v['correct'] for k,v in read(HERE/'coach/field-test.json',{}).items() if k in ('base','lora')}}
    if a=='direction':
        from cap_plan import propose
        return propose(validated_job(req.get('job')))
    if a=='pack':
        from project_pack import pack
        return pack(validated_job(req.get('job')))
    if a in ('comparisons','alternative','compare','vote','unvote'):
        import comparison
        if a=='comparisons':return comparison.library()
        loc=validated_job(req.get('job'))
        if a=='compare':return comparison.new(loc,req)
        if a=='alternative':return comparison.alternate(loc,req)
        with (DATA/'ratings.lock').open('a+') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            return comparison.votes(loc,req)
    if a=='library':
        if 'thumbnails' in req:return covers_for_page(req['thumbnails'])
        return library(None,catalog=True) if req.get('catalog') is True else library()
    if a=='detail':return describe(validated_job(req.get('job')),True)
    if a=='previewSource':
        from source_preview import make
        return make(validated_job(req.get('job')),req.get('scene'))
    if a=='shots':return choices_for_job(validated_job(req.get('job')))
    if a=='scan':return scout.scan(req.get('kind','mixed'),plain(req.get('keyword'),100),req.pop('token','') or '')
    if a=='cached':return read(DATA/'radar.json',{})
    if a=='cancelled':
        p=validated_job(req.get('job'));m=read(p/'status.json',{})
        if m.get('status')=='running':m.update(status='cancelled',error='Đã dừng theo yêu cầu.');write(p/'status.json',m)
        return {'ok':True}
    if a in ('auto','local','query','topic','link','revise','retry'):return create(req)
    raise Problem('Lệnh không hợp lệ.')
if __name__=='__main__':
    try:
        payload=sys.stdin.buffer.read(2_000_001)
        if len(payload)>2_000_000:raise Problem('Yêu cầu quá lớn.')
        req=json.loads(payload);action=req.get('action','')
        result=dispatch(req);emit('result',action=action,data=result)
    except (KeyboardInterrupt,SystemExit):sys.exit(130)
    except Exception as e:
        if not isinstance(e,Problem):traceback.print_exc(file=sys.stderr)
        emit('error',message=plain(e,420) or 'Không thực hiện được yêu cầu.');sys.exit(1)

