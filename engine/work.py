"""Offline post-production entry. JSON line events only on stdout."""
from __future__ import annotations
from core import *
sys.path.insert(0,str(HERE/'src'))
import traceback,copy,contextlib
from mind import titlefix,safe_text
import shorts
from writer import available
from cut import voice,render_story,poster
from resources import Budget,choices,room,sample,summary,log_sample,wait_model
def local_brain(job,options,observe_only=False):
    chain=choices(options.get('writer','auto'));last=''
    for ix,model in enumerate(chain):
        if ix:step(30,'Đã lưu tiến độ, chuyển sang Qwen '+model[-1]+'B')
        try:
            require_memory()
            if model not in ('vlm4','vlm9'):raise Problem('Cần Qwen từ 4B trở lên.')
            stage=model if observe_only or model=='vlm9' else 'text4'
            if not wait_model(stage,0 if model=='vlm9' else 35):
                raise Problem('Chưa đủ bộ nhớ dự phòng để chạy Qwen 4B an toàn. Đã lưu tiến độ. Bấm Thử lại khi máy rảnh.')
            args=[R/'.vlm/bin/python','-s','-B','-u',HERE/'mind.py',job,model]
            args.append('--observe' if observe_only else '--text')
            with (job/('model-'+model+'.log')).open('ab') as log:
                p=sp.Popen(list(map(str,args)),stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=log,pass_fds=inherited_lock())
                with Budget(job,p,stage,1200):
                    for raw in p.stdout:
                        try:event=json.loads(raw)
                        except ValueError:log.write(raw);continue
                        if event.get('event')=='progress':print(raw.decode().strip(),flush=True)
                        if event.get('event')=='failed_model':last=event.get('message','')
                    code=p.wait(timeout=15)
            if not code:return model
        except (Problem,sp.TimeoutExpired,OSError) as exc:last=plain(exc,260)
    raise Problem(last or 'Không nạp được mô hình trên Mac. Đã giữ dữ liệu phân tích.')
def ai(job,b,o):
    use_large=available() and o.get('writer','auto') in ('auto','large')
    observed=None
    if b['kind']!='threads':
        previous=read(job/'observations.json',[]);shots=read(job/'shots.json',[])
        if previous and len(previous)==len(shots) and all('usable' in z and s.get('image')==z.get('image') for z,s in zip(previous,shots)):
            observed='SSD';step(53,'Dùng lại kết quả xem hình đã lưu trên SSD')
        else:observed=local_brain(job,o,True)
    if use_large:
        try:
            from writer import direct
            if b['kind']!='threads':
                from decision import advise
                advise(job,b,o)
            draft=direct(job)
            if observed:draft['vision']=observed
            return draft
        except (OSError,Problem,ValueError,sp.TimeoutExpired) as e:
            write(job/'writer-fallback.txt',str(e))
            memory=bool(re.search('bộ nhớ|RAM|quá tải|áp lực',str(e),re.I))
            b['warnings'].append('Hebrus chưa cấp đủ bộ nhớ đệm cho lượt 35B. Đã chuyển sang Qwen 4B.' if memory else 'Lượt viết 35B chưa đạt yêu cầu. Đã thử lại bằng Qwen 4B trên máy.')
            step(55,'Qwen 4B tiếp tục từ dữ liệu đã lưu trên SSD')
    local_brain(job,o)
    draft=read(job/'ai-original.json')
    if not draft:
        draft=read(job/'editorial-script.json',{})
        if not (draft.get('guided') and draft.get('noAIDraft') and o.get('guides') and not o.get('focus')):
            raise Problem('Không tìm thấy kịch bản đã kiểm tra.')
        b['warnings'].append('Qwen đã xem hình nhưng chưa viết đủ kịch bản. Đã dùng lời biên tập cho đúng video gốc.')
    if observed:draft['vision']=observed
    return draft
def cards_source(job,b,o):
    from read_cards import get_images,json_story,plain_story
    from cards import Cards
    typ=b['method'];src=Path(b['path']) if b.get('path') else None
    if typ=='recording':
        from recording import extract_cards
        src,grouping=extract_cards(src,job)
        b['warnings'].append('Đã trích thẻ từ bản ghi, không dùng lại nhạc hay nền gốc. '+('Đã ghép các câu trả lời theo bộ đếm trên màn hình.' if grouping=='counter' else 'Không đủ chỉ số để ghép câu trả lời, giữ các thẻ ở cùng cấp.'))
    if typ in ('photos','recording'):
        step(28,'Apple Vision đang đọc từng thẻ và số tim')
        rows=get_images(src,job,use_likes=o['order']=='likes')
        card_folder=src
        src=plain_story(rows,job,src/'ghi-chu.txt')
        b['warnings'].append('Chữ và số tim do máy nhận dạng. Hãy đối chiếu với ảnh.')
    elif typ in ('conversation','json'):
        if typ=='conversation':src=write(job/'conversation.json',b['discussion'])
        src=json_story(src,job,prefer_likes=o['order']=='likes')
    elif typ!='txt':raise Problem('Không nhận ra nguồn thảo luận.')
    if src.stat().st_size>8_000_000:raise Problem('Đầu vào Threads quá dài.')
    meta,blocks,flags=shorts.read_story(src)
    meta['TIEU_DE']=titlefix(o['topic'] or meta.get('TIEU_DE'),limit=41)
    if o.get('channel'):meta['CHU_DE']=plain(o['channel'],24)
    meta['NGUON']=plain(meta.get('NGUON'),39)
    if typ in ('photos','recording') and o['order']=='likes':meta['NGUON']='Số tim nhận dạng từ ảnh'
    write(job/'candidates-source.json',dict(meta=meta,candidates=blocks,excluded=flags))
    if src.resolve()!=(job/'source.txt').resolve():write(job/'source.txt',src.read_text(encoding='utf-8-sig'))
    step(43,f'Chọn {min(o["count"],len(blocks))} trong {len(blocks)} nhóm phản hồi')
    mode=o['order']
    if typ=='conversation' and mode=='likes' and not any(type(z.get('likes')) is int for z in blocks):
        mode='balanced'
        b['warnings'].append('API không trả số tim cho các phản hồi. App chọn ý từ nội dung, không xếp theo tim.')
    with contextlib.redirect_stdout(sys.stderr):chosen=shorts.select(meta,blocks,o['count'],job,mode)
    if (job/'selection.json').exists() and read(job/'selection.json',{}).get('missing'):
        b['warnings'].append('Đã bỏ qua nhóm không có số tim đọc được. Xem bảng chọn trong selection.json.')
    original=False
    if meta.get('KET','').startswith('Đây chỉ là một vài ý kiến') and available() and o['writer'] in ('auto','large'):
        try:
            from writer import closing
            new=closing(job,meta,chosen,o)
            if new['take']:
                meta['KET']=new['take'];original=True
            if new['title'] and meta.get('TIEU_DE')=='Cộng đồng nói gì?' and not o['topic']:meta['TIEU_DE']=new['title']
            if new['question']:meta['HOI']=new['question']
        except (OSError,Problem,ValueError,sp.TimeoutExpired) as e:
            write(job/'closing-fallback.txt',str(e))
            b['warnings'].append('Chưa có lời kết riêng. Bạn có thể bổ sung ở đoạn cuối.')
    plan=shorts.cards(meta,chosen)
    if original:plan[-1]['channelComment']=True
    for i,v in enumerate(plan):v['id']=i+1
    if typ in ('recording','photos'):
        from card_evidence import keep
        keep(job,plan,rows,folder=card_folder)
    Cards(meta,plan)
    if original:b['warnings'].append('Lời kết là nhận xét do Qwen viết cho kênh, tách riêng khỏi phản hồi gốc.')
    return dict(title=meta['TIEU_DE'],angle=plain(meta.get('GHI_CHU'),175),beats=plan,decision='discussion',meta=meta,commentary='Qwen3.6-35B-A3B' if original else '',model='Qwen 4B · ba lượt' if mode=='balanced' and o['count']<len(blocks) else ('Theo số tim' if mode=='likes' else 'Theo nguồn'))
def thread_meta(script,b,o):
    if script.get('meta'):
        m=copy.deepcopy(script['meta']);m['TIEU_DE']=titlefix(script['title'],limit=42);m['KET']=script['beats'][-1]['text'];m['MO']=script['beats'][0]['text']
        return m
    return dict(CHU_DE=plain(o.get('channel') or 'GÓC NHÌN THREADS',26),TIEU_DE=titlefix(script['title'],limit=40),MO=script['beats'][0]['text'],KET=script['beats'][-1]['text'],HOI='Nếu là bạn thì sao?',NGUON='Từ tiêu đề được chia sẻ' if b['method']=='headline' else ('Trích một bài Threads' if script['beats'][0].get('quoted') else 'Diễn ý từ Threads'))
def handoff(job,b,script,o,finished):
    assets=b.get('assets',[]);lines=[];seen=set()
    for x in assets:
        k=x.get('url','') or x['name']
        if k in seen:continue
        seen.add(k)
        if x.get('local'):continue
        name=b['topic']['title'] if b['method']=='comic' else x['name']
        lines.extend([name+' · '+x['author']+' · '+x['license'],x['url']])
        if x.get('licenseURL'):lines.append(x['licenseURL'])
    if b['kind']=='threads' and b['topic'].get('link'):lines+=['Gợi ý thảo luận từ '+b['topic']['source'],b['topic']['link']]
    for ref in b.get('references',[]):
        lines+=['','Tư liệu đọc thêm · '+ref['source']+' · '+ref['title'],ref['url']]
        if ref.get('licenseURL'):lines.append(ref['licenseURL'])
    if b.get('shareAlike'):lines+=['','Bản chuyển thể này được chia sẻ theo CC BY-SA 4.0 · '+b['shareAlike']]
    if lines:lines+=['','Đã chọn đoạn, căn lại khung hình, viết và đọc lời bình tiếng Việt, thêm chữ và phối âm.']
    if not lines:lines=['Tư liệu trên máy. Bổ sung tên tác giả, nguồn và quyền sử dụng trước khi đăng.']
    credits='\n'.join(lines).strip()
    write(job/'nguon.txt',credits+'\n')
    tags={'ocean':'#biensau','food':'#amthuc','wild':'#thegioidongvat','film':'#binhphim','anime':'#anime','comic':'#truyentranh','threads':'#gocnhin'}
    intro=script['beats'][0]['text']
    from lessons import category
    if fold(script['title'])==fold(intro):intro=next((z['text'] for z in script['beats'][1:] if not z.get('quoted')),'')
    post='\n\n'.join(x for x in [script['title'],intro,credits,'#Shorts '+tags.get(category(b),'#kechuyen')] if x)
    write(job/'caption.txt',post.strip()+'\n')
    write(job/'loi-ke.txt',script['title']+'\n\n'+'\n'.join(v['text'] for v in script['beats'])+'\n')
    write(job/'handoff.json',dict(status='rendered' if finished else 'script',uploaded=False,engine='Cá Đuối v1',source=b['method'],title=script['title'],model=script.get('model'),guided=bool(script.get('guided')),edited=bool(script.get('edited')),warnings=b['warnings'],review=['Xem lại lời kể, tên riêng, số liệu và nhạc.','Đối chiếu quyền đăng và giữ ghi công cho từng nguồn.','Duyệt phần bình luận riêng và chính sách nền tảng.'],finishedAt=now(),video='video.mp4' if finished else None))
def validate_script(src,changes,bundle,available=None):
    from shortlist import CONTACT
    script=copy.deepcopy(src);old={int(v['id']):v for v in script['beats']}
    if not isinstance(changes,dict):raise Problem('Phần sửa lời chưa hợp lệ.')
    if CONTACT.search(str(changes.get('title') or '')):raise Problem('Vui lòng bỏ thông tin liên hệ khỏi tiêu đề.')
    script['title']=titlefix(changes.get('title') or src['title'],limit=41 if bundle['kind']=='threads' else 51)
    new=[];seen=set();changed_copy=False
    for x in changes.get('beats',[]):
        if not isinstance(x,dict):raise Problem('Dòng sửa chưa đúng định dạng.')
        i=int(x['id'])
        if i not in old or i in seen:raise Problem('Không thể lặp hoặc tạo mã cảnh trong phần sửa lời.')
        limit=420 if bundle['kind']=='threads' else 270
        s=plain(x.get('text'),limit+1)
        if not s:continue
        if len(s)>limit:raise Problem(f'Câu ở cảnh {i} dài hơn {limit} ký tự. Rút gọn để chữ vừa khung.')
        if CONTACT.search(s):raise Problem('Vui lòng bỏ liên kết, email hoặc số điện thoại khỏi lời đọc.')
        updated={**old[i],'text':s}
        alternate=int(x.get('replaceWith') or i)
        if alternate!=i:
            if bundle['kind']=='threads' or not available or alternate not in available:raise Problem('Chỉ thay bằng hình đã được kiểm tra trong dự án này.')
            updated.update(id=alternate,replaced=i)
            updated.pop('noteIndex',None)
            if updated.pop('sourceEvent',None):updated.pop('supportText',None)
        if s!=old[i]['text']:
            changed_copy|=fold(s)!=fold(old[i]['text'])
            if updated.get('quoted'):updated['quoted']=False
            if bundle.get('kind')=='threads' and src.get('decision')=='discussion' and updated.get('kind')!='take':
                updated['paraphrase']=True
            updated.pop('passage',None);updated.pop('passages',None);updated.pop('supportText',None)
            updated.pop('sourceEvent',None)
            updated.pop('readingNote',None)
            updated['origin']='revised'
        new.append(updated);seen.add(i)
    if not new:raise Problem('Cần ít nhất một cảnh có lời đọc.')
    if len({x['id'] for x in new})!=len(new):raise Problem('Một cảnh được dùng hai lần. Hãy chọn hình khác hoặc bỏ một câu.')
    if bundle['kind']=='threads':
        if new[0]['kind']!='open' or new[-1]['kind']!='take' or not any(v['kind']=='main' for v in new):raise Problem('Bản thẻ cần bài mở, ít nhất một ý và lời kết.')
        groups={};current=None
        for v in new:
            if v['kind']=='main':
                current=v['group']
                if current in groups:raise Problem('Không thể lặp một nhóm phản hồi.')
                groups[current]=len(groups)+1
            if v['kind']=='reply' and v['group']!=current:raise Problem('Cần giữ đúng ý kiến cha của câu trả lời.')
            v['group']=groups.get(v['group'],0)
    else:
        for j,v in enumerate(new):v['kind']='open' if not j else 'take' if j==len(new)-1 else 'main'
    script['beats']=new;script['edited']=bool(src.get('edited')) or new!=src['beats'] or script['title']!=src['title']
    if script['edited'] and script.get('noteBased'):
        script['writing']='Bản đã sửa, phát triển từ phiếu tư liệu đối chiếu với bản gốc.'
    duration_edit=script.pop('durationReview',False)
    if script.pop('needsReview',False):
        script.pop('partialAI',None)
        if len(new)==len(src['beats']) and not changed_copy and not duration_edit:
            raise Problem('Cần sửa lời đọc được cảnh báo hoặc bỏ câu đó rồi xuất lại.')
        bundle['warnings']=[w for w in bundle['warnings'] if not w.startswith('Cần duyệt trước khi xuất.')]
        bundle['warnings'].append('Đã sửa bản có cảnh báo. Hãy kiểm tra lại nội dung trước khi đăng.')
    return script
def run(job):
    job=job.absolute()
    b=read(job/'sources.json');o=read(job/'options.json')
    from lessons import effective
    if not b or not o:raise Problem('Thiếu dữ liệu đầu vào của lượt dựng.')
    o=effective(job,o)
    thread=b['kind']=='threads'
    if (job/'edits.json').is_file():
        step(38,'Áp dụng lời đã duyệt vào một bản mới')
        from decision import screened
        from fieldnotes import window
        available={v['id'] for v in screened(job,read(job/'observations.json',[])) if v.get('usable') and window(b,v.get('at',0))}
        script=validate_script(read(job/'base-script.json'),read(job/'edits.json'),b,available)
    else:
        if not thread:
            from primers import bind
            if bind(b):write(job/'sources.json',b)
            from inspect_media import inspect
            if not (job/'shots.json').is_file():inspect(job,b,o)
            from decision import check_titles
            check_titles(job,b)
        if thread and b['method'] not in ('headline','opinion'):
            script=cards_source(job,b,o);write(job/'ai-original.json',script)
        else:
            script=ai(job,b,o)
            if not thread:
                from angles import guide
                if not script.get('guided') and not script.get('longForm'):script=guide(job,b,o,script)
                if script.get('guided'):
                    step(65,'Khớp lời biên tập với đúng phiên bản tác phẩm')
                else:
                    from alignment import match
                    from broll import review
                    script=match(job,b,review(job,b,script))
    if not (job/'edits.json').exists() and script.get('decision')!='discussion':
        from editorial import story_audit
        errors,notes=story_audit(script,b,read(job/'observations.json',[]))
        if script.get('partialAI'):
            errors.append('Lời AI bị ngắt. Chỉ giữ các câu trọn ý có mốc hình. Hãy kiểm tra, sửa lời và viết phần kết trước khi xuất.')
        if b.get('method')=='film':
            from movie_essay import issues
            errors.extend(issues(' '.join(x['text'] for x in script['beats'])+' '+script['title'],b))
            if script.get('decision')=='essay' or script.get('edition')=='Sintel':b['warnings'].append('Lời bình có tiết lộ nội dung phim. Xem lại diễn biến và tên nhân vật trước khi đăng.')
        if read(job/'film-review.json',{}).get('unverified') and not script.get('guided'):
            errors.append('Có chi tiết phim cần kiểm tra lại ở cảnh '+', '.join(map(str,read(job/'film-review.json')['unverified'])))
        # A failed evidence-led pass cannot silently become an automatic export
        # through a second, less constrained writer. Keep its salvage draft editable.
        if not script.get('guided') and not script.get('edited'):
            if b.get('method')=='film' and not script.get('longForm') and (job/'film-attempt.json').is_file() and script.get('decision')!='essay':
                errors.append('Chưa xác nhận được lời bình từ các chi tiết của phim. Hãy duyệt lời kể trước khi xuất.')
            from documentary import sources as ocean_sources
            if b.get('method')=='ocean' and len(ocean_sources(b))>=2 and not __import__('fieldnotes').edition(b) and script.get('evidence')!='passages':
                errors.append('Chưa khớp lời kể với từng đoạn thuyết minh gốc. Hãy kiểm tra và chỉnh lời.')
            if b.get('method')=='local' and b.get('kind')=='story' and o.get('storyMode')!='summary' and script.get('evidence')!='sequence':
                if (job/'sequence.json').exists() or o.get('storyMode')=='sequence':
                    errors.append('Chưa xác nhận được diễn biến qua hình và tiếng. Hãy duyệt từng mốc hoặc chọn Kể tóm tắt.')
        check=read(job/'editorial-check.json',{})
        write(job/'editorial-check.json',{**check,'frameIDs':[q['id'] for q in script['beats']],'guided':bool(script.get('guided')),'passed':not errors,'errors':errors,'notes':notes,'model':script.get('model')})
        b['warnings'].extend(notes)
        if errors:
            write(job/'review-needed.json',script)
            b['warnings'].append('Cần duyệt trước khi xuất. '+' · '.join(errors))
            script['needsReview']=True
    if not (job/'edits.json').exists():
        from word_review import check as language_check
        reason=language_check(script)
        if reason:
            b['warnings'].append(reason);script['needsReview']=True
            audit=read(job/'editorial-check.json',{})
            write(job/'editorial-check.json',{**audit,'passed':False,'errors':list(dict.fromkeys([*audit.get('errors',[]),reason]))})
            write(job/'review-needed.json',script)
    from verify_claims import annotate
    annotate(job,b,script)
    b['warnings']=list(dict.fromkeys(b.get('warnings',[])))
    write(job/'sources.json',b);write(job/'story.json',script)
    handoff(job,b,script,o,False)
    emit('script',title=script['title'],count=len(script['beats']),model=script.get('model'))
    if o.get('planOnly') or (script.get('needsReview') and not (job/'edits.json').exists()):return
    if thread:
        from cards import Cards
        meta=thread_meta(script,b,o);Cards(meta,script['beats']);write(job/'meta.json',meta)
    if not thread and not (job/'camera.json').exists():
        from decision import advise
        advise(job,b,o)
    plan=voice(job,script,o,thread)
    if thread:
        progress=lambda k,n:emit_via(76+int(18*k/n),f'Dựng thẻ và tô lời đang đọc · {round(100*k/n)}%')
        step(76,'Ghép thẻ bình luận với nền chuyển động')
        with contextlib.redirect_stdout(sys.stderr):shorts.render(job,meta,plan,b.get('background'),progress)
        step(96,'Đã kiểm tra hình và tiếng từng khung')
    else:
        from runtime_length import timing,hold,insufficient,check_source
        t=timing(job,script,o,plan)
        reason=insufficient(t) if not t['passed'] else check_source(job,b,plan)
        if reason:
            hold(job,b,script,o,reason,t);handoff(job,b,script,o,False);return
        render_story(job,script,plan,b,o)
    poster(job);handoff(job,b,script,o,True)
def emit_via(v,label):
    sys.__stdout__.write(json.dumps(dict(event='progress',label=label,progress=v),ensure_ascii=False)+'\n');sys.__stdout__.flush()
if __name__=='__main__':
    try:run(Path(sys.argv[1]))
    except BaseException as e:
        traceback.print_exc()
        emit('failure',message=plain(e,370) or 'Không hoàn tất lượt dựng. Xem nhật ký.');sys.exit(1)

