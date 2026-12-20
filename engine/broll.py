"""Let the local editor see the final copy before choosing between distinct stock reels."""
from __future__ import annotations
from core import *
PROMPT="""Bạn là người chọn hình cho phim tài liệu. Lời đọc đã chốt. Hãy ghép mỗi câu với đúng một mã hình có thật từ dữ liệu. Xem ý cả câu, không chỉ nhìn từ khóa. Dùng cảnh toàn để mở, cảnh cận lúc có chi tiết và chỉ đổi nguồn khi giúp hiểu điều vừa nói. Nếu lời đổi thời điểm, đặc điểm, tuổi hoặc màu sắc, tìm hình minh họa trạng thái mới trong số các nguồn. Đừng để lộ đáp án sớm. Không dùng đoạn không liên quan chỉ để đa dạng. Không sửa lời. Chọn các mã tăng dần, tránh lặp và tránh hai mốc quá sát nhau. Ghi duy nhất một dòng là dãy số nguyên cách nhau bằng dấu phẩy, ứng với từng câu. Không ghi gì khác."""
def parse(raw,shots,n):
    if not re.fullmatch(r'\s*\[?\s*[0-9]{1,3}(?:\s*[,，]\s*[0-9]{1,3})*\s*\]?[.]?\s*',raw):return []
    ids=[int(v) for v in re.findall(r'\d+',raw)]
    index={s['id']:s for s in shots if s.get('usable') and s.get('seen') and s.get('kind')=='video'}
    if len(ids)!=n or sorted(set(ids))!=ids or not all(q in index for q in ids):return []
    if len({index[x]['asset'] for x in ids})<2:return []
    for x,y in zip(ids,ids[1:]):
        a,b=index[x],index[y]
        if a['asset']==b['asset'] and b['at']-a['at']<.8:return []
    return ids
CLIPS="""Bạn chọn video minh họa cho lời đọc đã chốt. Mỗi chữ cái là một video khác nhau cùng chủ đề. Chọn từng video theo điều người xem cần thấy vào lúc câu đó được đọc. Tìm chỗ lời kể đổi từ trạng thái đầu sang trạng thái sau. Ví dụ, lời kể chuyển từ sáng sang tối thì từ câu đó phải dùng cảnh đêm nếu có, dù cảnh ban ngày đẹp hơn. Dùng mô tả hình làm bằng chứng, không để lộ kết quả sớm. Khi không cần đổi, giữ nguyên clip trước. Chỉ in một chữ cái viết hoa ứng với mỗi câu, trên cùng một dòng, cách nhau bằng dấu cách."""
def choose_reels(raw,bank,n):
    from editorial import default_pick
    groups={}
    for row in bank:groups.setdefault(chr(65+row['asset']),[]).append(row)
    if not re.fullmatch(r'\s*[A-H](?:[\s,]*[A-H])*\s*',raw):return []
    keys=re.findall('[A-H]',raw)
    if len(keys)!=n or not set(keys)<=set(groups) or keys!=sorted(keys) or len(set(keys))<2:return []
    result=[]
    for k,rows in groups.items():
        count=keys.count(k)
        if not count:continue
        if len(rows)<count:return []
        if count==1:
            picks=[max(rows,key=lambda z:z.get('quality',0))]
        else:
            picks=default_pick([dict(z,weight=min(3,z.get('quality',20)/13)) for z in rows],count)
        result.extend(x['id'] for x in picks)
    return parse(','.join(map(str,result)),bank,n)
def align_change(raw,lines,reels):
    """Resolve a single early switch on 'this colour' against a stated later transition.

    Never invent an additional source. Only move the split of an otherwise valid
    two-reel proposal when the narrator explicitly keeps referring to the first
    state and later identifies the change.
    """
    if len(reels)!=2 or not re.fullmatch(r'\s*[A-H](?:[\s,]*[A-H])*\s*',raw):return raw
    keys=re.findall('[A-H]',raw)
    if len(keys)!=len(lines) or keys!=sorted(keys) or set(keys)!=set(reels):return raw
    cut=keys.index(keys[-1])
    for i in range(cut+1,min(cut+4,len(keys))):
        if not re.search(r'\b(?:chuyển (?:dần )?(?:sang|thành|màu)|ngả sang|biến thành|đổi (?:sang|thành)|trở thành|bắt đầu (?:chuyển|đổi|mọc)|lớn lên|đã trưởng thành)\b',lines[i],re.I):continue
        if not all(re.search(r'\b(?:(?:màu|lông|chiếc|vệt|màu sắc|chấm|dấu|giai đoạn|bộ lông|màu lông) này|lúc (?:đầu|mới sinh)|mới (?:nở|sinh)|đầu đời)\b',s,re.I) for s in lines[cut:i]):continue
        return ' '.join([keys[0]]*i+[keys[-1]]*(len(keys)-i))
    return raw
def review(job,b,s):
    if b.get('method')!='commons' or s.get('guided') or s.get('edited') or s.get('needsReview') or s.get('model')!='Qwen3.6-35B-A3B':return s
    beats=s.get('beats',[])
    if not 3<=len(beats)<=18 or not 2<=len(b.get('assets',[]))<=8:return s
    from decision import screened
    from editorial import pool
    from writer import ask
    seen=screened(job,read(job/'observations.json',[]))
    live=[x for x in seen if x.get('usable') and x.get('kind')=='video' and x.get('seen')]
    rows,noted=pool(b,[{k:v for k,v in z.items() if k!='sharpness'} for z in live])
    allowed={r['id'] for r in rows}
    bank=[x for x in live if x['id'] in allowed]
    by_id={x['id']:x for x in bank}
    original=[x['id'] for x in beats]
    if noted or not set(original)<=allowed or len(bank)<len(original)+2:return s
    used={by_id[i]['asset'] for i in original}
    if len(used)!=1 or len({x['asset'] for x in bank})<=1:return s
    from inspect_media import evenly
    reels={}
    for ix in sorted({x['asset'] for x in bank}):
        samples=evenly([x for x in bank if x['asset']==ix],3)
        reels[chr(65+ix)]=[plain(x['seen'],175) for x in samples]
    data={'chủ đề':plain(s['title'],70),'video':reels,'lời bình':[z['text'] for z in beats],
          'đầu ra':f"Đúng {len(beats)} chữ cái, 1 chữ cho mỗi câu, từ các mã "+', '.join(reels)+'.'}
    step(63,'Qwen đối chiếu lời cuối với tất cả các đoạn phim')
    log={'before':original,'examined':len(bank),'model':'Qwen3.6-35B-A3B','changed':False}
    try:
        answer=ask(job,'broll-sources',CLIPS,data,90,.19)
        anchored=align_change(answer,data['lời bình'],reels)
        if anchored!=answer:log['transitionAligned']=True
        ids=choose_reels(anchored,bank,len(beats))
        if not ids:
            data['kho hình [mã, nguồn, giây, nội dung]']=[[x['id'],chr(x['asset']+65),round(x['at'],2),plain(x['seen'],110)] for x in bank]
            data['đầu ra']=str(len(beats))+' mã số của các hình khớp nhất với từng câu. Mã tăng dần.'
            ids=parse(ask(job,'broll',PROMPT,data,170,.19),bank,len(beats))
    except (OSError,Problem,ValueError,sp.TimeoutExpired) as exc:
        log['ignored']=plain(exc,130);ids=[]
    if ids:
        log.update(changed=True,after=ids)
        s={**s,'clipsRevisited':True,'beats':[{**a,'id':q} for a,q in zip(beats,ids)]}
    write(job/'broll.json',log)
    return s
