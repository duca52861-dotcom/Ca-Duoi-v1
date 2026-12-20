"""Narrated stories use speech as their clock. Threads cards have a separate clock."""
from core import *

MINIMUM=60
DEFAULT=75
FPS=30

def target(seconds):
    return min(165,max(MINIMUM,int(seconds)))

def word_target(o):
    # Vietnamese syllables separated by spaces, calibrated against VieNeu's actual mixes.
    return round(max(72,target(o.get('seconds',DEFAULT)))*4.48*o.get('speed',1.04))

def count(script):
    return sum(len(v.get('text','').split()) for v in script.get('beats',[]))

def source_size(bundle):
    """Return a conservative estimate, or None when media still needs probing."""
    seconds=0;seen=set()
    if bundle.get('kind')=='threads':return None
    for asset in bundle.get('assets',[]):
        key=asset.get('sha256') or asset.get('path')
        if key and key in seen:continue
        if key:seen.add(key)
        if Path(asset.get('path','')).suffix.lower() in IEXT:
            # A page may have multiple panels. Only inspect_media knows the count.
            if bundle.get('kind')=='comic':return None
            seconds+=5.0
        elif asset.get('duration'):seconds+=float(asset['duration'])
        else:return None
    return round(seconds,2) if seconds else None

def short_source(bundle):
    seconds=source_size(bundle)
    return seconds is not None and seconds<MINIMUM

def timing(job,script,o,plan):
    frames=plan[-1]['frame_out'] if plan else 0
    seconds=frames/FPS
    # The final few frames of normal audio release do not count as added story.
    last=plan[-1].get('voice_out',seconds) if plan else 0
    n=count(script)
    measured=dict(minimum=MINIMUM,target=target(o['seconds']),frames=int(frames),seconds=round(seconds,3),
                  spokenUntil=round(last,3),words=n,rate=o['speed'],passed=frames>=MINIMUM*FPS and last>=MINIMUM,
                  estimatedMissingWords=max(0,math.ceil((MINIMUM-last)*n/max(1,last))))
    write(job/'duration-check.json',measured)
    return measured

def hold(job,b,script,o,reason,measured=None):
    # Keep the saved script editable. Never mark a short or invalid encode as a finished video.
    script['needsReview']=True
    script['durationReview']=True
    write(job/'review-needed.json',script);write(job/'story.json',script)
    b['warnings']=list(dict.fromkeys([*b.get('warnings',[]),'Cần duyệt trước khi xuất. '+reason]))
    write(job/'sources.json',b)
    audit=read(job/'editorial-check.json',{})
    write(job/'editorial-check.json',{**audit,'passed':False,'errors':list(dict.fromkeys([*audit.get('errors',[]),reason]))})
    if not measured:write(job/'duration-check.json',dict(minimum=MINIMUM,target=target(o['seconds']),words=count(script),passed=False,reason=reason))
    step(74,reason)

def insufficient(t):
    return (f"Lời kể kết thúc ở {t['spokenUntil']:.1f} giây. Cần thêm khoảng {max(1,t['estimatedMissingWords'])} tiếng "
            'để đủ một phút. Viết thêm chi tiết có trong nguồn hoặc chọn Viết góc khác.')

def check_source(job,b,plan):
    # No repeating a segment or stretching an undersized movie to make it last one minute.
    shots={v['id']:v for v in read(job/'shots.json',[])}
    used={};pics=set();mov=False
    for v in plan:
        row=shots.get(v['id'],{})
        if row.get('kind')=='image':
            pics.add(row.get('id'));continue
        if row.get('kind')!='video':continue
        mov=True
        idx=row['asset'];asset=b['assets'][idx]
        name=asset.get('sha256') or idx
        sec=(v['frame_out']-v['frame_in'])/FPS
        cell=used.setdefault(name,dict(duration=row['duration'],need=0.0))
        cell['need']+=sec
    if not mov:return ''
    if not pics and sum(x['duration'] for x in used.values())<MINIMUM:
        return 'Tổng cảnh động đã chọn chưa đủ một phút. Hãy bổ sung cảnh cùng chủ đề hoặc chọn nguồn dài hơn.'
    if any(x['need']>x['duration']*1.09 for x in used.values()):
        return 'Một đoạn phim quá ngắn so với lời kể. Hãy chọn thêm cảnh từ một tệp khác hoặc rút gọn phần lời ứng với đoạn đó.'
    return ''

def proof_ok(proof):
    return bool(proof.get('ok') and proof.get('frames',0)>=MINIMUM*FPS and
                proof.get('video_s',0)>=MINIMUM and proof.get('audio_s',0)>=MINIMUM)
