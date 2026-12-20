"""Explicit channel notes, never inferred from a rating or the contents of footage.

A private, reversible input to the next writer, separate from trained weights.
No title, frame, user note or channel name is ever used as a filesystem name.
"""
from core import *
from vendor.study.rule import checked_rule
from vendor.study.media import Error as RuleError

GROUPS={'film':'Phim','anime':'Anime','ocean':'Biển sâu','food':'Ẩm thực','wild':'Động vật','comic':'Truyện tranh',
        'threads':'Threads','local':'Clip trên máy','vn':'Xu hướng Việt Nam','other':'Chủ đề khác'}
def category(b):
    if b.get('kind') in ('threads','comic'):return b['kind']
    if b.get('actionStudy') in ('food','wild'):return b['actionStudy']
    if b.get('kitchen'):return 'food'
    if b.get('method')=='ocean':return 'ocean'
    t=b.get('topic',{});k=t.get('kind')
    if k=='local' or b.get('method')=='local':return 'local'
    if k in GROUPS:return k
    if k=='search':
        from scout import BANK
        from footage import DICTIONARY
        term=fold(t.get('query') or t.get('title'))
        for name,entries in BANK.items():
            if term and any(term in (fold(v),fold(e)) or DICTIONARY.get(term)==fold(e) for v,e in entries):return name
        if any(x.get('license')=='Public domain · NPS' for x in b.get('assets',[])):return 'wild'
    if b.get('method') in GROUPS:return b['method']
    return 'other'
def channel_id(channel):
    return key(plain(channel,32).casefold())
def where(channel,kind):
    if not isinstance(kind,str) or kind not in GROUPS:raise Problem('Chọn nhóm nội dung trong danh sách.')
    root=DATA/'Cach-ke'
    if root.is_symlink():raise Problem('Thư mục cách kể đã đổi vị trí.')
    folder=root/channel_id(channel)
    if folder.is_symlink():raise Problem('Thư mục kênh không hợp lệ.')
    dst=folder/(kind+'.json')
    if dst.is_symlink():raise Problem('Ghi chú phải được lưu trong thư mục của kênh.')
    return dst
def verified(value,channel,kind):
    if not isinstance(value,dict) or not isinstance(value.get('channel'),str) or value.get('category')!=kind or channel_id(channel)!=channel_id(value.get('channel')):return {}
    try:rule=checked_rule(value.get('rule'))
    except (RuleError,ValueError,TypeError):return {}
    if rule['when']!=GROUPS[kind] or not safe(rule['do']) or (rule.get('unless') and not safe(rule['unless'],45)):return {}
    return dict(category=kind,channel=plain(channel,32),text=rule['do'],unless=rule.get('unless',''),at=plain(value.get('at'),38),id=key(value))
def safe(s,cap=122):
    return type(s) is str and 1<=len(s)<=cap and bool(fold(s)) and not re.search(r'https?://|www\.|@|\d{7}|(?:[<>]|\|)|\b(?:Bearer|access_token|system prompt|lệnh hệ thống)\b',s,re.I)
def get(channel,kind):
    return verified(read(where(channel,kind)),channel,kind)
def options(req):
    if not isinstance(req.get('channel',''),str) or len(req.get('channel',''))>32:raise Problem('Tên kênh tối đa 32 ký tự.')
    channel=plain(req.get('channel',''),32);kind=req.get('category')
    if req.get('action')=='saveLesson':
        target=where(channel,kind)
        with (DATA/'cach-ke.lock').open('a+') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            old=get(channel,kind)
            if (req.get('version') or '')!=old.get('id',''):raise Problem('Ghi chú của kênh đã thay đổi. Hãy mở lại để xem bản mới.')
            if req.get('clear') is True:
                if old:target.unlink(missing_ok=True)
            else:
                if not isinstance(req.get('text'),str) or not isinstance(req.get('unless',''),str):
                    raise Problem('Ghi chú và ngoại lệ phải là văn bản.')
                text=plain(req.get('text'),125);exc=plain(req.get('unless'),50)
                if not safe(text) or (exc and not safe(exc,45)):
                    raise Problem('Viết một ghi chú ngắn và bỏ liên kết, số điện thoại hoặc ký tự đặc biệt.')
                rule={'when':GROUPS[kind],'do':text,'because':'Chủ kênh đã chọn ghi nhớ.'}
                if exc:rule['unless']=exc
                write(target,dict(category=kind,channel=channel,rule=checked_rule(rule),at=now()))
    rules={k:v for k in GROUPS if (v:=get(channel,k))}
    return dict(channel=channel,groups=GROUPS,notes=rules)
def attach(job,b,o,action):
    # Apply to new AI narration only. Hand-edited scripts and direct instructions win.
    if action=='revise' or o.get('focus') or not o.get('useLessons',True):return
    if b.get('method') in ('txt','script'):return
    choice=get(o.get('channel',''),category(b))
    if not choice:return
    write(job/'lesson.json',choice)
    step(18,'Dùng cách kể đã lưu · '+GROUPS[choice['category']])
def effective(job,o):
    row=read(job/'lesson.json',{})
    if not isinstance(o,dict) or not isinstance(row,dict) or not row or o.get('focus') or not o.get('useLessons',True) or (job/'edits.json').exists():return o
    if row.get('category') not in GROUPS or channel_id(row.get('channel'))!=channel_id(o.get('channel','')):return o
    text=row.get('text','');exc=row.get('unless','')
    if not safe(text) or exc and not safe(exc,45):return o
    return {**o,'focus':text+(' Ngoại lệ · '+exc if exc else ''),'guides':False}

