"""A local shot-by-shot brief for optional post-production in CapCut.
The plan cannot request files, external materials, tools or uploads.
"""
from core import *
from mind import compact
SAMPLE={'chủ đề':'Chiếc khóa nằm ở đâu?', 'cảnh':[[1,'Đố bạn tìm được chìa khóa của mình trong bức hình này?'],[2,'Mình đã lật cả mấy tờ giấy trên bàn.'],[3,'Nhìn bàn tay lúc nãy đi, mình cầm nó từ đầu mất rồi.'],[4,'Lần sau nhớ nhìn tay mình trước khi lục tung cả phòng nhé.']]}
DEMO="""1 | CAN | 1 | Sau câu đố, kéo mắt về chi tiết ở giữa hình.
3 | NHAC | 1 | Khi nhắc lại bàn tay, cho xem hình đầu lần nữa."""
PROMPT="""Bạn nhận bản ráp thô có các cảnh đã đặt đúng lời đọc tiếng Việt. Nhiệm vụ là chọn ít chỗ để nhấn bằng hình. Hai công cụ có sẵn là CAN (xem cận chi tiết đang nói ở cảnh này), NHAC (xem lại một khoảnh khắc ngắn của cảnh trước khi lời có nhắc lại điều đã thấy). Không đổi giọng hoặc viết thêm chữ. Chỉ đề xuất cận nếu có một chủ thể hay chi tiết rõ ràng. Đừng tiết lộ sớm, không dùng cảnh tương lai. Chọn các chỗ khác nhau, tối đa một lần trong mỗi cảnh. Để yên cảnh toàn và cảnh có nhiều người. Không buộc phải dùng NHAC khi câu không gợi lại việc cũ. Giữ lời giải thích cụ thể, ngắn. Mỗi dòng đúng mẫu số cảnh hiện tại | CAN hoặc NHAC | số cảnh nguồn | lý do tiếng Việt."""
def prepare(job):
    s=read(job/'story.json',{});tl=read(job/'timeline.json',[]);cuts=read(job/'edit.json',[])
    if not s.get('beats') or len(tl)!=len(s['beats']) or len(cuts)!=len(tl):raise Problem('Chưa có đủ lời và mốc hình cho CapCut.')
    rows=[]
    for i,(z,c) in enumerate(zip(tl,cuts)):
        if c['id']!=z['id'] or c['id']!=s['beats'][i]['id']:raise Problem('Cần tách lại lớp vì mốc lời đã đổi.')
        rows.append(dict(id=i+1,speech=plain(s['beats'][i]['text'],285),start=round(z['frame_in']*1000/30),end=round(z['frame_out']*1000/30),
             words=[round(float(w[1])*1000) for w in z.get('words',[])[1:] if len(w)>2],wide=bool(c.get('framed') and c.get('camera')!='detail'),camera=c.get('camera','unknown')))
    return {'chủ đề':plain(s['title'],85),'cảnh':[[r['id'],r['speech']] for r in rows],'giới hạn':min(8,math.ceil(len(rows)*.52))},rows
def parse(reply,rows):
    events=[];used=set();echoes=0
    for ln in reply.splitlines():
        m=re.fullmatch(r'\s*[*\-]?\s*(\d{1,2})\s*\|\s*(CAN|NHAC)\s*\|\s*(\d{1,2})\s*\|\s*([^|\n]{4,195})\s*',ln.upper().replace('CẬN','CAN').replace('NHẮC','NHAC'))
        if not m:continue
        here,kind,source,reason=m.groups();i=int(here)-1;j=int(source)-1
        # A punch-in is bound to the active image. Its optional second index
        # can never change what is shown, even if the model counts cues instead.
        if kind=='CAN':j=i
        if not (0<=j<=i<len(rows)) or i in used or (j==i)!=(kind=='CAN'):continue
        dst=rows[i];src=rows[j]
        if src.get('wide') or src.get('camera') in ('wide','skip'):continue
        if kind=='NHAC':
            if echoes or i-j<2 or not re.search(r'\b(?:ban nãy|ban đầu|ban đầu tiên|thấy lại|lúc nãy|lúc đầu|khi nãy|hồi nãy|nhớ lại|nhớ lúc|nhớ chỗ|nhớ cái|lúc trước|khi trước|từ đầu|xem lại|khi xưa|ngày trước|ngày xưa|lần đầu|ban đầu|trước đó|so với|cũ|đã từng)\b',dst['speech'],re.I):continue
        a=dst['start'];b=dst['end'];length=b-a
        if length<1720:continue
        ideal=a+int(length*(.45 if kind=='CAN' else .27))
        legal=[v for v in dst.get('words',[]) if a+600<=v<=b-890]
        begin=min(legal,key=lambda v:abs(v-ideal)) if legal else ideal
        # Keep the end of a shot clear after a cutaway. Punch-ins can last up to the cut.
        duration=min(1960 if kind=='CAN' else 1360,b-begin-(0 if kind=='CAN' else 470),src['end']-src['start']-100)
        if kind=='CAN' and 0<b-(begin+duration)<480:duration=b-begin
        if duration<820:continue
        if any(abs(begin-q['startMs'])<2350 for q in events):continue
        source_ms=begin if kind=='CAN' else src['start']+int((src['end']-src['start']-duration)*.38)
        words=plain(ln.split('|')[-1],165)
        if not words or re.search(r'https?:|[<>{}]|www\.|[\\/@]',words,re.I):continue
        if kind=='NHAC':echoes+=1
        events.append(dict(shot=i+1,fromShot=j+1,kind=kind,startMs=begin,durationMs=duration,sourceMs=source_ms,scale=1.18 if kind=='CAN' else 1.0,reason=words))
        used.add(i)
        if len(events)>=min(8,math.ceil(len(rows)*.52)):break
    return sorted(events,key=lambda v:v['startMs'])
def direct(job,folder):
    from writer import available,ask
    d=read(folder/'dung.json',{})
    if not d or d.get('embeddedCards'):raise Problem('Tạo gói hình sạch của một phim hoặc một clip trước.')
    if d.get('job')!=job.name or d.get('originalHash')!=file_sha(job/'video.mp4'):raise Problem('Gói này không còn khớp video.')
    if not available():raise Problem('Cần Qwen 35B trên SSD để đề xuất các đoạn nhấn.')
    data,rows=prepare(job)
    step(47,'Qwen 35B đang chọn lúc nên cắt cận và nhắc lại hình')
    raw=ask(job,'capcut-direction',PROMPT,data,min(730,181+len(rows)*33),.29,examples=[(compact(SAMPLE),DEMO)])
    events=parse(raw,rows)
    out=dict(version=1,model='Qwen3.6-35B-A3B',cleanHash=d['cleanHash'],job=job.name,events=events,at=now(),uploaded=False)
    write(folder/'chi-dao.json',out)
    return out
def propose(job):
    """Run only the local model through the same shared lock and network denial."""
    from resources import shared_machine
    folder=job/'CapCut'
    if not folder.is_dir() or folder.is_symlink():raise Problem('Hãy tạo gói CapCut trước.')
    with runlock(),shared_machine(job) as fd:
        args=OFFLINE+[str(R/'.venv/bin/python'),'-B','-s','-u',str(HERE/'cap_plan.py'),str(job)]
        with (job/'cap-direction.log').open('wb') as log:
            proc=sp.Popen(args,stdout=sp.PIPE,stderr=log,cwd=HERE,pass_fds=(fd,),env={**os.environ,'CADUOI_ML_LOCK':str(fd)})
            reason=''
            for row in proc.stdout:
                try:v=json.loads(row)
                except ValueError:log.write(row);continue
                if v.get('event')=='progress':print(row.decode().strip(),flush=True)
                if v.get('event')=='failure':reason=v.get('message')
            if proc.wait():raise Problem(reason or 'Chưa lập được phương án phối hợp với CapCut.')
    report=read(folder/'chi-dao.json',{})
    if not report.get('events'):raise Problem('Qwen chưa chọn được chỗ nhấn đạt yêu cầu. Bạn vẫn có thể so kiểu chữ CapCut.')
    step(100,'Đã lưu gợi ý hậu kỳ trên máy')
    return dict(id=job.name,events=report['events'])
if __name__=='__main__':
    try:
        p=validated_job(Path(sys.argv[1]).name)
        direct(p,p/'CapCut')
    except (OSError,Problem,sp.TimeoutExpired,ValueError,KeyError) as exc:
        emit('failure',message=plain(exc,190));sys.exit(1)
